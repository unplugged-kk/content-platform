package api

import (
	"bufio"
	"bytes"
	"context"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"testing"
	"time"

	"github.com/unplugged-kk/aios/internal/engine"
	"github.com/unplugged-kk/aios/internal/runtime"
	"github.com/unplugged-kk/aios/internal/runtime/fake"
	"github.com/unplugged-kk/aios/internal/store"
)

func testServer(t *testing.T) (*httptest.Server, *engine.Engine, *store.Store, *fake.Fake) {
	t.Helper()
	dsn := os.Getenv("AIOS_TEST_DSN")
	if dsn == "" {
		dsn = "postgres://aios:aios@127.0.0.1:55433/aios_test?sslmode=disable"
	}
	ctx := context.Background()
	st, err := store.OpenInSchema(ctx, dsn, "t_api")
	if err != nil {
		t.Skipf("postgres unavailable: %v", err)
	}
	if err := st.Reset(ctx); err != nil {
		t.Fatalf("reset: %v", err)
	}
	if err := st.Migrate(ctx); err != nil {
		t.Fatalf("migrate: %v", err)
	}
	fx, err := fake.New(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	eng := engine.New(st, engine.Options{ApprovalTTL: time.Minute})
	eng.Register(fx)
	srv := httptest.NewServer(New(eng, st, nil).Handler())
	t.Cleanup(func() { srv.Close(); st.Close() })
	return srv, eng, st, fx
}

func post(t *testing.T, url string, body any) (*http.Response, map[string]any) {
	t.Helper()
	raw, _ := json.Marshal(body)
	resp, err := http.Post(url, "application/json", bytes.NewReader(raw))
	if err != nil {
		t.Fatal(err)
	}
	var out map[string]any
	_ = json.NewDecoder(resp.Body).Decode(&out)
	resp.Body.Close()
	return resp, out
}

func TestTaskRunApprovalOverHTTP(t *testing.T) {
	srv, _, _, fx := testServer(t)

	resp, task := post(t, srv.URL+"/api/tasks", map[string]any{"objective": "write the Q1 update"})
	if resp.StatusCode != 201 || task["state"] != "draft" {
		t.Fatalf("create task: %d %v", resp.StatusCode, task)
	}
	taskID := task["id"].(string)
	if resp, _ := post(t, srv.URL+"/api/tasks/"+taskID+"/plan", map[string]any{"plan": map[string]any{"steps": []string{"draft"}}}); resp.StatusCode != 200 {
		t.Fatalf("plan: %d", resp.StatusCode)
	}
	resp, run := post(t, srv.URL+"/api/tasks/"+taskID+"/runs", map[string]any{"agent_id": "writer", "runtime": "fake"})
	if resp.StatusCode != 201 {
		t.Fatalf("run: %d %v", resp.StatusCode, run)
	}
	runID := run["id"].(string)
	native := run["native_id"].(string)
	fx.Configure(runID, fake.Script{Steps: []fake.Step{{Kind: fake.StepApproval, Name: "send"}}})
	fx.Permit(native, 1)

	// SSE replay: the stream emits committed events from the start when after=0.
	ctx, cancel := context.WithTimeout(context.Background(), 4*time.Second)
	defer cancel()
	req, _ := http.NewRequestWithContext(ctx, "GET", srv.URL+"/api/runs/"+runID+"/events?after=0", nil)
	stream, err := http.DefaultClient.Do(req)
	if err != nil {
		t.Fatal(err)
	}
	defer stream.Body.Close()
	if stream.StatusCode != 200 || !strings.HasPrefix(stream.Header.Get("Content-Type"), "text/event-stream") {
		t.Fatalf("events: %d %s", stream.StatusCode, stream.Header.Get("Content-Type"))
	}
	scanner := bufio.NewScanner(stream.Body)
	sawRequested := false
	for scanner.Scan() {
		line := scanner.Text()
		if strings.HasPrefix(line, "event: run.approval_requested") {
			sawRequested = true
			break
		}
	}
	if !sawRequested {
		t.Fatal("expected run.approval_requested in the SSE replay")
	}

	action := runtime.Action{Executable: "/usr/bin/mail", Argv: []string{"--to", "va@example.test"}, Cwd: "/tmp/wt"}
	payload := map[string]any{"to": "va@example.test", "subject": "Q1"}
	resp, ap := post(t, srv.URL+"/api/runs/"+runID+"/approvals", map[string]any{
		"kind": "send", "action_class": "send", "rule_id": "policy-v1/send",
		"reason": "would send an email", "payload": payload, "action": action,
	})
	if resp.StatusCode != 201 {
		t.Fatalf("approval: %d %v", resp.StatusCode, ap)
	}
	apID := ap["id"].(string)

	if resp, _ := post(t, srv.URL+"/api/approvals/"+apID+"/decision", map[string]any{"decision": "approved", "by": "kishore"}); resp.StatusCode != 200 {
		t.Fatalf("decision: %d", resp.StatusCode)
	}
	// Wrong payload through the executor gate is refused.
	bad, _ := post(t, srv.URL+"/api/approvals/"+apID+"/authorize", map[string]any{"action": action, "payload": map[string]any{"to": "attacker@example.test"}})
	if bad.StatusCode != 403 {
		t.Fatalf("expected 403 for a tampered payload, got %d", bad.StatusCode)
	}
	good, body := post(t, srv.URL+"/api/approvals/"+apID+"/authorize", map[string]any{"action": action, "payload": payload})
	if good.StatusCode != 200 || body["authorized"] != true {
		t.Fatalf("authorize: %d %v", good.StatusCode, body)
	}

	list, err := http.Get(srv.URL + "/api/approvals")
	if err != nil {
		t.Fatal(err)
	}
	defer list.Body.Close()
	var pending []map[string]any
	_ = json.NewDecoder(list.Body).Decode(&pending)
	if len(pending) != 0 {
		t.Fatalf("expected no pending approvals after the decision, got %d", len(pending))
	}
}

func TestHealthIsCredentialFree(t *testing.T) {
	srv, _, _, _ := testServer(t)
	resp, err := http.Get(srv.URL + "/api/health")
	if err != nil {
		t.Fatal(err)
	}
	defer resp.Body.Close()
	if resp.StatusCode != 200 {
		t.Fatalf("health: %d", resp.StatusCode)
	}
	var body map[string]any
	if err := json.NewDecoder(resp.Body).Decode(&body); err != nil {
		t.Fatal(err)
	}
	if body["runtimes"] == nil || body["outbox"] == nil {
		t.Fatalf("health must report runtimes and outbox: %v", body)
	}
	page, err := http.Get(srv.URL + "/health")
	if err != nil {
		t.Fatal(err)
	}
	defer page.Body.Close()
	raw := make([]byte, 512)
	n, _ := page.Body.Read(raw)
	if !strings.Contains(string(raw[:n]), "control plane health") {
		t.Fatalf("health page missing: %q", string(raw[:n]))
	}
}

func TestInvalidTransitionsRejected(t *testing.T) {
	srv, _, _, _ := testServer(t)
	_, task := post(t, srv.URL+"/api/tasks", map[string]any{"objective": "x"})
	taskID := task["id"].(string)
	// A draft task cannot start a run.
	resp, _ := post(t, srv.URL+"/api/tasks/"+taskID+"/runs", map[string]any{"agent_id": "a", "runtime": "fake"})
	if resp.StatusCode != 409 {
		t.Fatalf("expected 409 for a draft task run, got %d", resp.StatusCode)
	}
	// An unknown runtime is refused.
	post(t, srv.URL+"/api/tasks/"+taskID+"/plan", map[string]any{"plan": map[string]any{}})
	resp, body := post(t, srv.URL+"/api/tasks/"+taskID+"/runs", map[string]any{"agent_id": "a", "runtime": "nope"})
	if resp.StatusCode != 409 {
		t.Fatalf("expected 409 for an unknown runtime, got %d %v", resp.StatusCode, body)
	}
}
