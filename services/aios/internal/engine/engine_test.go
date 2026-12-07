package engine

import (
	"context"
	"encoding/json"
	"errors"
	"os"
	"testing"
	"time"

	"github.com/unplugged-kk/aios/internal/runtime"
	"github.com/unplugged-kk/aios/internal/runtime/fake"
	"github.com/unplugged-kk/aios/internal/store"
)

type harness struct {
	eng    *Engine
	st     *store.Store
	fx     *fake.Fake
	events chan store.Event
	ctx    context.Context
}

func testDSN() string {
	if v := os.Getenv("AIOS_TEST_DSN"); v != "" {
		return v
	}
	return "postgres://aios:aios@127.0.0.1:55433/aios_test?sslmode=disable"
}

func newHarness(t *testing.T, opts Options) *harness {
	t.Helper()
	ctx := context.Background()
	st, err := store.OpenInSchema(ctx, testDSN(), "t_engine")
	if err != nil {
		t.Skipf("postgres unavailable (%v)", err)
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
	events := make(chan store.Event, 4096)
	if opts.Observer == nil {
		opts.Observer = func(ev store.Event) { events <- ev }
	}
	if opts.ApprovalTTL == 0 {
		opts.ApprovalTTL = time.Minute
	}
	e := New(st, opts)
	e.Register(fx)
	t.Cleanup(func() {
		st.Close()
	})
	return &harness{eng: e, st: st, fx: fx, events: events, ctx: ctx}
}

// newEngine returns a second control plane over the same store and runtime, as after a restart.
func (h *harness) newEngine(t *testing.T, opts Options) *Engine {
	t.Helper()
	events := make(chan store.Event, 4096)
	opts.Observer = func(ev store.Event) { events <- ev }
	e := New(h.st, opts)
	e.Register(h.fx)
	h.events = events
	return e
}

func (h *harness) waitType(t *testing.T, typ string, timeout time.Duration) store.Event {
	t.Helper()
	deadline := time.After(timeout)
	var seen []string
	for {
		select {
		case ev := <-h.events:
			if ev.Type == typ {
				return ev
			}
			seen = append(seen, ev.Type)
		case <-deadline:
			t.Fatalf("timed out waiting for %q; saw %v", typ, seen)
		}
	}
}

func (h *harness) waitState(t *testing.T, runID, want string, timeout time.Duration) store.Run {
	t.Helper()
	deadline := time.Now().Add(timeout)
	for {
		run, err := h.st.GetRun(h.ctx, runID)
		if err == nil && run.State == want {
			return run
		}
		if time.Now().After(deadline) {
			state := "?"
			if err == nil {
				state = run.State
			}
			t.Fatalf("run did not reach %q (state %q)", want, state)
		}
		time.Sleep(5 * time.Millisecond)
	}
}

func (h *harness) plannedTask(t *testing.T, objective string) store.Task {
	t.Helper()
	task, err := h.eng.CreateTask(h.ctx, objective)
	if err != nil {
		t.Fatal(err)
	}
	if _, err := h.eng.Plan(h.ctx, task.ID, json.RawMessage(`{"steps":["research","write"]}`)); err != nil {
		t.Fatal(err)
	}
	return task
}

func TestLifecycleHappyPath(t *testing.T) {
	h := newHarness(t, Options{})
	task := h.plannedTask(t, "summarise the audit")
	h.fx.Configure("unused", fake.Script{})

	run, err := h.eng.StartRun(h.ctx, task.ID, "researcher", "fake", nil)
	if err != nil {
		t.Fatal(err)
	}
	h.fx.Configure(run.ID, fake.Script{Steps: []fake.Step{
		{Kind: fake.StepLog, Name: "step one"},
		{Kind: fake.StepLog, Name: "step two"},
	}})
	h.fx.Permit(*run.NativeID, 3)

	started := h.waitType(t, "run.started", 2*time.Second)
	if started.Seq != 1 {
		t.Fatalf("run.started should be seq 1, got %d", started.Seq)
	}
	h.waitType(t, "run.succeeded", 3*time.Second)
	final := h.waitState(t, run.ID, "succeeded", 2*time.Second)
	if final.EndedAt == nil {
		t.Fatal("succeeded run must have ended_at")
	}
	events, err := h.st.EventsAfter(h.ctx, run.ID, 0, 100)
	if err != nil {
		t.Fatal(err)
	}
	for i, ev := range events {
		if ev.Seq != int64(i+1) {
			t.Fatalf("event sequence gap: index %d has seq %d", i, ev.Seq)
		}
	}
	taskAfter, _ := h.st.GetTask(h.ctx, task.ID)
	if taskAfter.State != "done" {
		t.Fatalf("task should be done, got %s", taskAfter.State)
	}
}

func TestDuplicateDeliveryIsIdempotent(t *testing.T) {
	h := newHarness(t, Options{})
	task := h.plannedTask(t, "dupes")
	run, err := h.eng.StartRun(h.ctx, task.ID, "coder", "fake", nil)
	if err != nil {
		t.Fatal(err)
	}
	h.fx.Configure(run.ID, fake.Script{Steps: []fake.Step{{Kind: fake.StepLog, Name: "one", Duplicate: true}}})
	h.fx.Permit(*run.NativeID, 4)
	h.waitType(t, "run.succeeded", 3*time.Second)

	events, err := h.st.EventsAfter(h.ctx, run.ID, 0, 100)
	if err != nil {
		t.Fatal(err)
	}
	logs := 0
	seen := map[int64]bool{}
	for _, ev := range events {
		if seen[ev.Seq] {
			t.Fatalf("duplicate seq %d persisted", ev.Seq)
		}
		seen[ev.Seq] = true
		if ev.Type == "run.log" {
			logs++
		}
	}
	if logs != 1 {
		t.Fatalf("expected exactly one persisted run.log after duplicate delivery, got %d", logs)
	}
	counts, _ := h.st.OutboxCounts(h.ctx)
	if counts["pending"]+counts["leased"]+counts["done"] != int64(len(events)) {
		t.Fatalf("outbox rows (%v) must equal events (%d)", counts, len(events))
	}
}

func sampleAction() runtime.Action {
	return runtime.Action{Executable: "/usr/bin/mail", Argv: []string{"--to", "va@example.test"},
		Cwd: "/tmp/worktree", WriteScope: []string{"/tmp/worktree"}, NetworkScope: []string{"smtp:example.test"},
		EnvKeyNames: []string{"SMTP_TOKEN"}, ResourceLimits: map[string]any{"cpu_s": 30}}
}

func TestApprovalApproveResumeAndAuthorize(t *testing.T) {
	h := newHarness(t, Options{})
	task := h.plannedTask(t, "send the invoice note")
	run, err := h.eng.StartRun(h.ctx, task.ID, "writer", "fake", nil)
	if err != nil {
		t.Fatal(err)
	}
	h.fx.Configure(run.ID, fake.Script{
		Steps:  []fake.Step{{Kind: fake.StepApproval, Name: "send email"}, {Kind: fake.StepLog, Name: "after"}},
		Action: &runtime.Action{Executable: "/usr/bin/mail"},
	})
	h.fx.Permit(*run.NativeID, 1)
	h.waitType(t, "run.approval_requested", 2*time.Second)
	h.waitState(t, run.ID, "paused_for_approval", 2*time.Second)

	payload := json.RawMessage(`{"to":"va@example.test","subject":"invoice","body":"paid"}`)
	ap, err := h.eng.RequestApproval(h.ctx, run.ID, "send", "send", payload, sampleAction(), "policy-v1/send", "would send an email")
	if err != nil {
		t.Fatal(err)
	}
	if ap.ExpiresAt.IsZero() || ap.PayloadHash == "" || ap.ActionHash == "" || ap.PayloadArtifactID == nil {
		t.Fatalf("approval must carry expiry, both hashes and the payload artifact: %+v", ap)
	}

	decided, err := h.eng.Decide(h.ctx, ap.ID, "approved", "kishore", "fine")
	if err != nil {
		t.Fatal(err)
	}
	if decided.Decision == nil || *decided.Decision != "approved" {
		t.Fatal("decision not recorded")
	}
	h.fx.Permit(*run.NativeID, 3)
	h.waitType(t, "run.succeeded", 3*time.Second)

	if _, err := h.eng.Authorize(h.ctx, ap.ID, sampleAction(), payload); err != nil {
		t.Fatalf("authorize with the approved action should pass: %v", err)
	}
}

func TestAuthorizeFailsClosedOnTamper(t *testing.T) {
	h := newHarness(t, Options{})
	task := h.plannedTask(t, "tamper")
	run, _ := h.eng.StartRun(h.ctx, task.ID, "writer", "fake", nil)
	payload := json.RawMessage(`{"to":"va@example.test"}`)
	ap, err := h.eng.RequestApproval(h.ctx, run.ID, "send", "send", payload, sampleAction(), "policy-v1/send", "send")
	if err != nil {
		t.Fatal(err)
	}
	if _, err := h.eng.Decide(h.ctx, ap.ID, "approved", "kishore", "ok"); err != nil {
		t.Fatal(err)
	}

	if _, err := h.eng.Authorize(h.ctx, ap.ID, sampleAction(), json.RawMessage(`{"to":"attacker@example.test"}`)); !errors.Is(err, ErrApprovalStale) {
		t.Fatalf("changed payload must fail closed, got %v", err)
	}
	tampered := sampleAction()
	tampered.Argv = []string{"--to", "attacker@example.test"}
	if _, err := h.eng.Authorize(h.ctx, ap.ID, tampered, payload); !errors.Is(err, ErrApprovalStale) {
		t.Fatalf("changed action must fail closed, got %v", err)
	}
	widened := sampleAction()
	widened.WriteScope = []string{"/"}
	if _, err := h.eng.Authorize(h.ctx, ap.ID, widened, payload); !errors.Is(err, ErrApprovalStale) {
		t.Fatalf("widened write scope must fail closed, got %v", err)
	}
}

func TestAuthorizeFailsAfterExpiryAndExpiredCannotBeApproved(t *testing.T) {
	h := newHarness(t, Options{ApprovalTTL: 400 * time.Millisecond})
	task := h.plannedTask(t, "expiry")
	run, _ := h.eng.StartRun(h.ctx, task.ID, "writer", "fake", nil)
	payload := json.RawMessage(`{"amount":10}`)
	ap, err := h.eng.RequestApproval(h.ctx, run.ID, "spend", "spend", payload, sampleAction(), "policy-v1/spend", "spend $10")
	if err != nil {
		t.Fatal(err)
	}
	if _, err := h.eng.Decide(h.ctx, ap.ID, "approved", "kishore", "ok"); err != nil {
		t.Fatal(err)
	}
	deadline := time.Now().Add(3 * time.Second)
	for time.Now().Before(deadline) {
		now, _ := h.st.DBTime(h.ctx)
		if now.After(ap.ExpiresAt) {
			break
		}
		time.Sleep(10 * time.Millisecond)
	}
	if _, err := h.eng.Authorize(h.ctx, ap.ID, sampleAction(), payload); !errors.Is(err, ErrApprovalStale) {
		t.Fatalf("expired approval must fail closed, got %v", err)
	}

	ap2, err := h.eng.RequestApproval(h.ctx, run.ID, "spend", "spend", payload, sampleAction(), "policy-v1/spend", "spend $10")
	if err != nil {
		t.Fatal(err)
	}
	deadline = time.Now().Add(3 * time.Second)
	for time.Now().Before(deadline) {
		now, _ := h.st.DBTime(h.ctx)
		if now.After(ap2.ExpiresAt) {
			break
		}
		time.Sleep(10 * time.Millisecond)
	}
	if _, err := h.eng.Decide(h.ctx, ap2.ID, "approved", "kishore", "late"); err == nil {
		t.Fatal("approving an expired approval must be refused")
	}
}

func TestRejectionEndsTheRun(t *testing.T) {
	h := newHarness(t, Options{})
	task := h.plannedTask(t, "reject")
	run, _ := h.eng.StartRun(h.ctx, task.ID, "writer", "fake", nil)
	h.fx.Configure(run.ID, fake.Script{Steps: []fake.Step{{Kind: fake.StepApproval, Name: "publish"}}})
	h.fx.Permit(*run.NativeID, 1)
	h.waitType(t, "run.approval_requested", 2*time.Second)
	ap, err := h.eng.RequestApproval(h.ctx, run.ID, "publish", "publish", json.RawMessage(`{"post":"hi"}`), sampleAction(), "policy-v1/publish", "would publish")
	if err != nil {
		t.Fatal(err)
	}
	if _, err := h.eng.Decide(h.ctx, ap.ID, "rejected", "kishore", "no"); err != nil {
		t.Fatal(err)
	}
	h.waitState(t, run.ID, "cancelled", 3*time.Second)
	if _, err := h.eng.Authorize(h.ctx, ap.ID, sampleAction(), json.RawMessage(`{"post":"hi"}`)); !errors.Is(err, ErrApprovalStale) {
		t.Fatalf("a rejected approval must not authorize anything, got %v", err)
	}
}

func TestCancelCooperative(t *testing.T) {
	h := newHarness(t, Options{GracePeriod: 500 * time.Millisecond})
	task := h.plannedTask(t, "cancel")
	run, _ := h.eng.StartRun(h.ctx, task.ID, "coder", "fake", nil)
	h.fx.Configure(run.ID, fake.Script{Steps: []fake.Step{{Kind: fake.StepLog, Name: "slow"}, {Kind: fake.StepLog, Name: "slower"}}})
	h.fx.Permit(*run.NativeID, 1)
	h.waitType(t, "run.log", 2*time.Second)
	state, err := h.eng.Cancel(h.ctx, run.ID)
	if err != nil {
		t.Fatal(err)
	}
	if state != "cancelled" {
		t.Fatalf("expected cancelled, got %s", state)
	}
}

func TestCancelKillsAfterGrace(t *testing.T) {
	h := newHarness(t, Options{GracePeriod: 150 * time.Millisecond})
	task := h.plannedTask(t, "cancel-hard")
	run, _ := h.eng.StartRun(h.ctx, task.ID, "coder", "fake", nil)
	h.fx.Configure(run.ID, fake.Script{Steps: []fake.Step{{Kind: fake.StepLog, Name: "ignores cancel"}}, IgnoreCancel: true})
	h.fx.Permit(*run.NativeID, 1)
	h.waitType(t, "run.log", 2*time.Second)
	state, err := h.eng.Cancel(h.ctx, run.ID)
	if err != nil {
		t.Fatal(err)
	}
	if state != "failed" {
		t.Fatalf("expected failed after grace kill, got %s", state)
	}
	ev := h.waitType(t, "run.failed", 3*time.Second)
	var payload map[string]any
	_ = json.Unmarshal(ev.Payload, &payload)
	if payload["reason"] != "grace_elapsed" {
		t.Fatalf("expected grace_elapsed reason, got %v", payload)
	}
}

func TestRestartReattachContinuesFromCursor(t *testing.T) {
	h := newHarness(t, Options{})
	task := h.plannedTask(t, "restart")
	run, _ := h.eng.StartRun(h.ctx, task.ID, "researcher", "fake", nil)
	h.fx.Configure(run.ID, fake.Script{Steps: []fake.Step{
		{Kind: fake.StepLog, Name: "a"}, {Kind: fake.StepLog, Name: "b"}, {Kind: fake.StepLog, Name: "c"},
	}})
	h.fx.Permit(*run.NativeID, 2)
	h.waitType(t, "run.log", 2*time.Second)
	h.waitType(t, "run.log", 2*time.Second)

	// The control plane process exits; the runtime keeps running.
	h.eng.Stop()
	restarted := h.newEngine(t, Options{})
	reattached, lost, _, err := restarted.Reconcile(h.ctx)
	if err != nil {
		t.Fatal(err)
	}
	if reattached != 1 || lost != 0 {
		t.Fatalf("expected 1 reattached / 0 lost, got %d / %d", reattached, lost)
	}
	h.fx.Permit(*run.NativeID, 3)
	h.waitType(t, "run.succeeded", 3*time.Second)

	events, _ := h.st.EventsAfter(h.ctx, run.ID, 0, 100)
	last := int64(0)
	for _, ev := range events {
		if ev.Seq != last+1 {
			t.Fatalf("sequence gap across restart: %d then %d", last, ev.Seq)
		}
		last = ev.Seq
	}
}

func TestRestartRuntimeGoneMarksFailedAndRetryUsesNewAttempt(t *testing.T) {
	h := newHarness(t, Options{})
	task := h.plannedTask(t, "crash")
	run, _ := h.eng.StartRun(h.ctx, task.ID, "coder", "fake", nil)
	h.fx.Configure(run.ID, fake.Script{Steps: []fake.Step{{Kind: fake.StepLog, Name: "a"}, {Kind: fake.StepLog, Name: "b"}}})
	h.fx.Permit(*run.NativeID, 1)
	h.waitType(t, "run.log", 2*time.Second)
	before, _ := h.st.LastSeq(h.ctx, run.ID)

	h.fx.SimulateCrash(*run.NativeID)
	h.eng.Stop()
	restarted := h.newEngine(t, Options{})
	reattached, lost, _, err := restarted.Reconcile(h.ctx)
	if err != nil {
		t.Fatal(err)
	}
	if reattached != 0 || lost != 1 {
		t.Fatalf("expected 0 reattached / 1 lost, got %d / %d", reattached, lost)
	}
	failed := h.waitState(t, run.ID, "failed", 2*time.Second)
	if failed.Error == nil {
		t.Fatal("lost run must record an error")
	}
	after, _ := h.st.LastSeq(h.ctx, run.ID)
	if after < before {
		t.Fatalf("committed sequence must not shrink: %d -> %d", before, after)
	}

	retry, err := restarted.StartRun(h.ctx, task.ID, "coder", "fake", nil)
	if err != nil {
		t.Fatal(err)
	}
	if retry.Attempt != 2 || retry.ID == run.ID {
		t.Fatalf("retry must be a new run with attempt 2, got attempt %d id %s", retry.Attempt, retry.ID)
	}
	h.fx.Configure(retry.ID, fake.Script{Steps: []fake.Step{{Kind: fake.StepLog, Name: "again"}}})
	h.fx.Permit(*retry.NativeID, 2)
	h.waitType(t, "run.succeeded", 3*time.Second)

	// History of the failed run is untouched.
	oldEvents, _ := h.st.EventsAfter(h.ctx, run.ID, 0, 100)
	for _, ev := range oldEvents {
		if ev.Type == "run.succeeded" {
			t.Fatal("retry must not rewrite the failed run's history")
		}
	}
}
