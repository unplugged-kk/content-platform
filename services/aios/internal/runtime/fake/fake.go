// Package fake is a deterministic, credential-free runtime for tests. It is not a mock that always
// succeeds: it scripts an event stream, gates every emission on test permits, stalls on approvals,
// can fail at a chosen step, can duplicate a delivery, and persists its own state to disk so a
// restarted control plane can reattach or discover that it is gone.
package fake

import (
	"context"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"sync"

	"github.com/unplugged-kk/aios/internal/runtime"
)

type StepKind string

const (
	StepLog      StepKind = "log"
	StepApproval StepKind = "approval"
	StepFail     StepKind = "fail"
	StepDone     StepKind = "done"
)

type Step struct {
	Kind      StepKind       `json:"kind"`
	Name      string         `json:"name"`
	Payload   map[string]any `json:"payload,omitempty"`
	Duplicate bool           `json:"duplicate,omitempty"`
}

type Script struct {
	Steps        []Step          `json:"steps"`
	Action       *runtime.Action `json:"action,omitempty"`
	IgnoreCancel bool            `json:"ignore_cancel,omitempty"`
	FailExitCode int             `json:"fail_exit_code,omitempty"`
}

type state struct {
	NativeID        string `json:"native_id"`
	Index           int    `json:"index"`
	Emitted         int64  `json:"emitted"`
	Exited          bool   `json:"exited"`
	ExitCode        int    `json:"exit_code"`
	CancelAsked     bool   `json:"cancel_asked"`
	Killed          bool   `json:"killed"`
	WaitingApproval string `json:"waiting_approval,omitempty"`
}

type run struct {
	script   Script
	permits  chan struct{}
	resume   chan bool
	cancelCh chan struct{}
	doneCh   chan struct{}
	mu       sync.Mutex
	state    state
	dir      string
}

func stepKey(idx int) string { return fmt.Sprintf("step-%d", idx) }

type Fake struct {
	root        string
	mu          sync.Mutex
	runs        map[string]*run
	launchCalls int
	// Auto fills the permit buffer at Launch so a daemon or demo needs no test driver.
	Auto bool
	// Default is the script used when a run was not explicitly configured.
	Default Script
}

func New(root string) (*Fake, error) {
	if err := os.MkdirAll(root, 0o755); err != nil {
		return nil, err
	}
	return &Fake{root: root, runs: map[string]*run{}}, nil
}

func (f *Fake) Meta() runtime.Meta {
	return runtime.Meta{ID: "fake", Name: "Deterministic fake runtime", Version: "1", Binary: "in-process",
		Capabilities: []string{"scripted-events", "barriers", "fail-at-step", "duplicate-delivery", "reattach"}}
}

func (f *Fake) Health(ctx context.Context) runtime.Health {
	return runtime.Health{State: runtime.StateReady, Detail: "in-process fake; no credentials required"}
}

// Configure installs the script for a run before Launch.
func (f *Fake) Configure(runID string, s Script) {
	f.mu.Lock()
	defer f.mu.Unlock()
	if existing, ok := f.runs[runID]; ok {
		existing.script = s
		return
	}
	f.runs[runID] = &run{script: s, permits: make(chan struct{}, 1024), resume: make(chan bool, 8),
		cancelCh: make(chan struct{}), doneCh: make(chan struct{})}
}

func (f *Fake) Launch(ctx context.Context, in runtime.RunInput) (runtime.Handle, error) {
	f.mu.Lock()
	r, ok := f.runs[in.RunID]
	if !ok {
		def := f.Default
		if len(def.Steps) == 0 {
			def = Script{Steps: []Step{{Kind: StepLog, Name: "default"}}}
		}
		r = &run{script: def, permits: make(chan struct{}, 1024),
			resume: make(chan bool, 8), cancelCh: make(chan struct{}), doneCh: make(chan struct{})}
		f.runs[in.RunID] = r
	}
	if f.Auto {
		for i := 0; i < cap(r.permits); i++ {
			r.permits <- struct{}{}
		}
	}
	f.launchCalls++
	nativeID := fmt.Sprintf("fake-%d", f.launchCalls)
	r.dir = filepath.Join(f.root, in.RunID)
	f.mu.Unlock()

	if err := os.MkdirAll(r.dir, 0o755); err != nil {
		return runtime.Handle{}, err
	}
	r.mu.Lock()
	r.state = state{NativeID: nativeID}
	r.mu.Unlock()
	if err := r.save(); err != nil {
		return runtime.Handle{}, err
	}
	return runtime.Handle{Runtime: "fake", NativeID: nativeID, RunDir: r.dir}, nil
}

func (r *run) save() error {
	b, err := json.Marshal(r.state)
	if err != nil {
		return err
	}
	return os.WriteFile(filepath.Join(r.dir, "state.json"), b, 0o644)
}

func (f *Fake) byHandle(h runtime.Handle) (*run, error) {
	f.mu.Lock()
	defer f.mu.Unlock()
	for _, r := range f.runs {
		r.mu.Lock()
		native := r.state.NativeID
		r.mu.Unlock()
		if native == h.NativeID {
			return r, nil
		}
	}
	return nil, runtime.ErrGone
}

// Permit releases n event emissions for a run. Tests call this instead of sleeping.
func (f *Fake) Permit(nativeID string, n int) {
	f.mu.Lock()
	var target *run
	for _, r := range f.runs {
		r.mu.Lock()
		if r.state.NativeID == nativeID {
			target = r
		}
		r.mu.Unlock()
	}
	f.mu.Unlock()
	if target == nil {
		return
	}
	for i := 0; i < n; i++ {
		target.permits <- struct{}{}
	}
}

func (f *Fake) Stream(ctx context.Context, h runtime.Handle, emit func(runtime.Event) error) error {
	r, err := f.byHandle(h)
	if err != nil {
		return err
	}
	for {
		r.mu.Lock()
		idx := r.state.Index
		cancelAsked := r.state.CancelAsked
		exited := r.state.Exited
		waiting := r.state.WaitingApproval
		r.mu.Unlock()

		if exited {
			return nil
		}
		if cancelAsked && !r.script.IgnoreCancel {
			if err := emit(runtime.Event{Type: "run.cancelled", Key: "cancelled", Payload: map[string]any{"seq_hint": r.state.Emitted}}); err != nil {
				return err
			}
			r.mu.Lock()
			r.state.Exited = true
			r.mu.Unlock()
			return r.save()
		}
		if waiting != "" {
			select {
			case approved := <-r.resume:
				r.mu.Lock()
				r.state.WaitingApproval = ""
				r.mu.Unlock()
				decision := "rejected"
				if approved {
					decision = "approved"
				}
				if err := emit(runtime.Event{Type: "run.resumed", Key: "resumed:" + waiting, Payload: map[string]any{"decision": decision}}); err != nil {
					return err
				}
				continue
			case <-ctx.Done():
				return ctx.Err()
			}
		}
		if idx >= len(r.script.Steps) {
			if r.script.IgnoreCancel {
				select {
				case <-r.doneCh:
					return nil
				case <-ctx.Done():
					return ctx.Err()
				}
			}
			if err := emit(runtime.Event{Type: "run.succeeded", Key: "succeeded"}); err != nil {
				return err
			}
			r.mu.Lock()
			r.state.Exited = true
			r.mu.Unlock()
			return r.save()
		}

		select {
		case <-r.permits:
		case <-r.cancelCh:
			if r.script.IgnoreCancel {
				continue // a process that ignores cancellation keeps running until killed
			}
		case <-r.doneCh:
			return nil // killed
		case <-ctx.Done():
			return ctx.Err()
		}
		r.mu.Lock()
		idx = r.state.Index
		r.mu.Unlock()
		if idx >= len(r.script.Steps) {
			continue
		}
		step := r.script.Steps[idx]

		switch step.Kind {
		case StepApproval:
			r.mu.Lock()
			r.state.WaitingApproval = step.Name
			r.state.Index = idx + 1
			r.mu.Unlock()
			if err := r.save(); err != nil {
				return err
			}
			payload := map[string]any{"name": step.Name}
			if r.script.Action != nil {
				payload["action"] = r.script.Action
			}
			if err := emit(runtime.Event{Type: "run.approval_requested", Key: stepKey(idx), Payload: payload}); err != nil {
				return err
			}
			continue
		case StepFail:
			code := r.script.FailExitCode
			if code == 0 {
				code = 1
			}
			if err := emit(runtime.Event{Type: "run.failed", Key: stepKey(idx), Payload: map[string]any{"exit_code": code, "step": step.Name}}); err != nil {
				return err
			}
			r.mu.Lock()
			r.state.Exited = true
			r.state.ExitCode = code
			r.state.Index = idx + 1
			r.mu.Unlock()
			return r.save()
		case StepDone:
			if err := emit(runtime.Event{Type: "step.done", Key: stepKey(idx), Payload: map[string]any{"name": step.Name}}); err != nil {
				return err
			}
			if step.Duplicate {
				if err := emit(runtime.Event{Type: "step.done", Key: stepKey(idx), Payload: map[string]any{"name": step.Name}}); err != nil {
					return err
				}
			}
			r.mu.Lock()
			r.state.Index = idx + 1
			r.state.Emitted++
			r.mu.Unlock()
			if err := r.save(); err != nil {
				return err
			}
		default:
			if err := emit(runtime.Event{Type: "run.log", Key: stepKey(idx), Payload: map[string]any{"line": step.Name}}); err != nil {
				return err
			}
			if step.Duplicate {
				if err := emit(runtime.Event{Type: "run.log", Key: stepKey(idx), Payload: map[string]any{"line": step.Name}}); err != nil {
					return err
				}
			}
			r.mu.Lock()
			r.state.Index = idx + 1
			r.state.Emitted++
			r.mu.Unlock()
			if err := r.save(); err != nil {
				return err
			}
		}
	}
}

func (f *Fake) Cancel(ctx context.Context, h runtime.Handle) error {
	r, err := f.byHandle(h)
	if err != nil {
		return err
	}
	r.mu.Lock()
	already := r.state.CancelAsked
	r.state.CancelAsked = true
	r.mu.Unlock()
	if !already {
		close(r.cancelCh)
	}
	return r.save()
}

func (f *Fake) Resume(ctx context.Context, h runtime.Handle, approvalID string, approved bool) error {
	r, err := f.byHandle(h)
	if err != nil {
		return err
	}
	select {
	case r.resume <- approved:
		return nil
	default:
		return fmt.Errorf("fake: resume channel full")
	}
}

func (f *Fake) Reattach(ctx context.Context, h runtime.Handle) error {
	r, err := f.byHandle(h)
	if err != nil {
		return err
	}
	return r.save()
}

func (f *Fake) Kill(ctx context.Context, h runtime.Handle) error {
	r, err := f.byHandle(h)
	if err != nil {
		return err
	}
	r.mu.Lock()
	already := r.state.Killed
	r.state.Killed = true
	r.state.Exited = true
	r.mu.Unlock()
	if !already {
		close(r.doneCh)
	}
	return r.save()
}

// SimulateCrash makes the runtime disappear without emitting anything, as if the child process
// died while the control plane was down. Reattach then reports ErrGone.
func (f *Fake) SimulateCrash(nativeID string) {
	f.mu.Lock()
	defer f.mu.Unlock()
	for id, r := range f.runs {
		r.mu.Lock()
		if r.state.NativeID == nativeID {
			delete(f.runs, id)
		}
		r.mu.Unlock()
	}
}
