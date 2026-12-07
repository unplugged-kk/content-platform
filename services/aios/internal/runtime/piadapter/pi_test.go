package piadapter

import (
	"context"
	"encoding/json"
	"os"
	"path/filepath"
	"testing"
	"time"

	"github.com/unplugged-kk/aios/internal/runtime"
)

func writeAuth(t *testing.T, doc map[string]any) string {
	t.Helper()
	raw, err := json.Marshal(doc)
	if err != nil {
		t.Fatal(err)
	}
	path := filepath.Join(t.TempDir(), "auth.json")
	if err := os.WriteFile(path, raw, 0o600); err != nil {
		t.Fatal(err)
	}
	return path
}

func TestHealthReportsProviderStateFromFileOnly(t *testing.T) {
	now := time.Now()
	auth := writeAuth(t, map[string]any{
		"anthropic": map[string]any{"expires": float64(now.Add(2 * time.Hour).UnixMilli())},
		"openai":    map[string]any{"expires": float64(now.Add(-2 * time.Hour).UnixMilli())},
		"deepseek":  map[string]any{"apiKey": "present"},
	})
	a := &Adapter{Binary: "/bin/sh", AuthPath: auth}
	h := a.Health(context.Background())
	if h.State != runtime.StateReady {
		t.Fatalf("expected ready, got %s (%s)", h.State, h.Detail)
	}
	states := map[string]string{}
	for _, p := range h.Providers {
		states[p.Provider] = p.State
	}
	if states["anthropic"] != runtime.StateReady {
		t.Fatalf("anthropic should be ready, got %v", states)
	}
	if states["openai"] != runtime.StateUnauth {
		t.Fatalf("expired openai should be unauthenticated, got %v", states)
	}
	if states["deepseek"] != runtime.StateReady {
		t.Fatalf("api-key provider should be ready, got %v", states)
	}
}

func TestHealthReportsMissingBinaryAndUnreadableAuth(t *testing.T) {
	a := &Adapter{Binary: "", AuthPath: "/nonexistent"}
	if h := a.Health(context.Background()); h.State != runtime.StateMissing {
		t.Fatalf("expected missing, got %s", h.State)
	}
	a = &Adapter{Binary: "/bin/sh", AuthPath: "/nonexistent"}
	if h := a.Health(context.Background()); h.State != runtime.StateUnauth {
		t.Fatalf("expected unauthenticated for unreadable auth, got %s", h.State)
	}
	// Launch must fail clearly when the binary is absent, not panic or hang.
	absent := &Adapter{Binary: ""}
	if _, err := absent.Launch(context.Background(), runtime.RunInput{RunID: "r"}); err == nil {
		t.Fatal("expected Launch to fail without a binary")
	}
}

// TestPiSmoke runs a real headless pi call. Off by default because it spends a provider call.
func TestPiSmoke(t *testing.T) {
	if os.Getenv("AIOS_PI_SMOKE") != "1" {
		t.Skip("set AIOS_PI_SMOKE=1 to spend one provider call on a real pi run")
	}
	a := New()
	h := a.Health(context.Background())
	if h.State != runtime.StateReady {
		t.Skipf("pi not ready: %s %s", h.State, h.Detail)
	}
	handle, err := a.Launch(context.Background(), runtime.RunInput{RunID: "smoke", Objective: "Reply with exactly: READY"})
	if err != nil {
		t.Fatal(err)
	}
	var lines int
	err = a.Stream(context.Background(), handle, func(ev runtime.Event) error {
		lines++
		return nil
	})
	if err != nil {
		t.Fatalf("stream: %v", err)
	}
	if lines == 0 {
		t.Fatal("expected at least one streamed line")
	}
}
