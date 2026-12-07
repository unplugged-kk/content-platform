// Package piadapter drives the installed `pi` CLI headlessly. It reads provider auth state from the
// auth file (no provider call, so health is free and credential-free for tests) and streams stdout
// lines as run.log events.
package piadapter

import (
	"bufio"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"sync"
	"syscall"
	"time"

	"github.com/unplugged-kk/aios/internal/runtime"
)

type Adapter struct {
	Binary   string
	AuthPath string
	Provider string
	Model    string
	mu       sync.Mutex
	procs    map[string]*os.Process
}

func New() *Adapter {
	bin, _ := exec.LookPath("pi")
	home, _ := os.UserHomeDir()
	return &Adapter{
		Binary:   bin,
		AuthPath: filepath.Join(home, ".pi", "agent", "auth.json"),
		Provider: "deepseek",
		Model:    "deepseek/deepseek-flash",
		procs:    map[string]*os.Process{},
	}
}

func (a *Adapter) Meta() runtime.Meta {
	v := "unknown"
	if a.Binary != "" {
		if out, err := exec.Command(a.Binary, "--version").Output(); err == nil {
			v = strings.TrimSpace(string(out))
		}
	}
	return runtime.Meta{ID: "pi", Name: "pi (headless -p)", Version: v, Binary: a.Binary, ConfigPath: a.AuthPath,
		Capabilities: []string{"headless", "stream-lines", "cancel", "provider-health"}}
}

// Health reports the binary and each configured provider's auth state from the auth file only.
func (a *Adapter) Health(ctx context.Context) runtime.Health {
	h := runtime.Health{CheckedAt: time.Now().UTC()}
	if a.Binary == "" {
		h.State = runtime.StateMissing
		h.Detail = "pi not found on PATH"
		return h
	}
	raw, err := os.ReadFile(a.AuthPath)
	if err != nil {
		h.State = runtime.StateUnauth
		h.Detail = fmt.Sprintf("auth file unreadable: %v", err)
		return h
	}
	var doc map[string]any
	if err := json.Unmarshal(raw, &doc); err != nil {
		h.State = runtime.StateBroken
		h.Detail = "auth file is not valid JSON"
		return h
	}
	h.State = runtime.StateReady
	for name, v := range doc {
		entry, ok := v.(map[string]any)
		if !ok {
			continue
		}
		ph := runtime.ProviderHealth{Provider: name, CheckedAt: h.CheckedAt, State: runtime.StateReady}
		if exp, ok := entry["expires"].(float64); ok {
			if time.UnixMilli(int64(exp)).Before(time.Now()) {
				ph.State = runtime.StateUnauth
				ph.Detail = "token expired at " + time.UnixMilli(int64(exp)).UTC().Format(time.RFC3339)
			} else {
				ph.Detail = "valid until " + time.UnixMilli(int64(exp)).UTC().Format(time.RFC3339)
			}
		} else if _, ok := entry["apiKey"]; ok {
			ph.Detail = "api key present (validity not tested; no provider call in health)"
		}
		h.Providers = append(h.Providers, ph)
	}
	return h
}

func (a *Adapter) ensure() {
	if a.procs == nil {
		a.procs = map[string]*os.Process{}
	}
}

func (a *Adapter) Launch(ctx context.Context, in runtime.RunInput) (runtime.Handle, error) {
	a.mu.Lock()
	a.ensure()
	a.mu.Unlock()
	if a.Binary == "" {
		return runtime.Handle{}, fmt.Errorf("pi binary not found: %w", runtime.ErrUnsupported)
	}
	args := []string{"-p", "--no-session"}
	provider, model := a.Provider, a.Model
	if len(in.Models) > 0 && strings.Contains(in.Models[0], "/") {
		parts := strings.SplitN(in.Models[0], "/", 2)
		provider, model = parts[0], parts[1]
	}
	args = append(args, "--provider", provider, "--model", provider+"/"+model, in.Objective)

	cmd := exec.Command(a.Binary, args...)
	if in.Cwd != "" {
		cmd.Dir = in.Cwd
	}
	cmd.SysProcAttr = &syscall.SysProcAttr{Setpgid: true}
	stdout, err := cmd.StdoutPipe()
	if err != nil {
		return runtime.Handle{}, err
	}
	cmd.Stderr = cmd.Stdout
	if err := cmd.Start(); err != nil {
		return runtime.Handle{}, err
	}
	nativeID := fmt.Sprintf("pid-%d", cmd.Process.Pid)
	a.mu.Lock()
	a.procs[nativeID] = cmd.Process
	a.mu.Unlock()

	go func() {
		_ = cmd.Wait()
		a.mu.Lock()
		delete(a.procs, nativeID)
		a.mu.Unlock()
	}()

	h := runtime.Handle{Runtime: "pi", NativeID: nativeID}
	a.mu.Lock()
	a.procs[nativeID] = cmd.Process
	a.mu.Unlock()
	// stdout is consumed by Stream; stash it on a side channel keyed by native id.
	streams.Store(nativeID, stdout)
	return h, nil
}

var streams sync.Map // nativeID -> io.ReadCloser

func (a *Adapter) Stream(ctx context.Context, h runtime.Handle, emit func(runtime.Event) error) error {
	v, ok := streams.LoadAndDelete(h.NativeID)
	if !ok {
		return runtime.ErrGone
	}
	rc := v.(interface {
		Read([]byte) (int, error)
		Close() error
	})
	defer rc.Close()
	sc := bufio.NewScanner(rc)
	sc.Buffer(make([]byte, 0, 64*1024), 1024*1024)
	for sc.Scan() {
		line := sc.Text()
		if err := emit(runtime.Event{Type: "run.log", Payload: map[string]any{"line": line}}); err != nil {
			return err
		}
		if err := ctx.Err(); err != nil {
			return err
		}
	}
	return sc.Err()
}

func (a *Adapter) Cancel(ctx context.Context, h runtime.Handle) error {
	a.mu.Lock()
	p, ok := a.procs[h.NativeID]
	a.mu.Unlock()
	if !ok {
		return runtime.ErrGone
	}
	return p.Signal(syscall.SIGTERM)
}

func (a *Adapter) Kill(ctx context.Context, h runtime.Handle) error {
	a.mu.Lock()
	p, ok := a.procs[h.NativeID]
	a.mu.Unlock()
	if !ok {
		return runtime.ErrGone
	}
	if err := syscall.Kill(-p.Pid, syscall.SIGKILL); err != nil {
		return p.Kill()
	}
	return nil
}

// Resume is unsupported: pi runs unattended, so approvals are enforced by the engine's executor
// gate before any side effect is attempted, not by pausing the child.
func (a *Adapter) Resume(ctx context.Context, h runtime.Handle, approvalID string, approved bool) error {
	return errors.Join(runtime.ErrUnsupported, errors.New("pi adapter has no approval channel; the engine gate enforces approvals"))
}

// Reattach cannot reattach to a pi process across a control-plane restart: the pipe is gone.
func (a *Adapter) Reattach(ctx context.Context, h runtime.Handle) error {
	a.mu.Lock()
	defer a.mu.Unlock()
	if _, ok := a.procs[h.NativeID]; ok {
		return nil
	}
	return runtime.ErrGone
}
