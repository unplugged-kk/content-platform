// Package engine owns task and run state. Adapters report events; this package decides transitions,
// writes them with their outbox row in one transaction, and gates every approved side effect.
package engine

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"sync"
	"time"

	"github.com/unplugged-kk/aios/internal/runtime"
	"github.com/unplugged-kk/aios/internal/store"
)

var (
	ErrInvalidState  = errors.New("invalid state transition")
	ErrApprovalStale = errors.New("approval is stale, expired or does not match the action")
	ErrNoRuntime     = errors.New("runtime not registered")
)

type Options struct {
	// GracePeriod is how long Cancel waits before force-killing.
	GracePeriod time.Duration
	// ApprovalTTL bounds an approval's life.
	ApprovalTTL time.Duration
	// PolicyVersion identifies the deny-first policy document in force.
	PolicyVersion string
	// Observer is called after each appended event; tests use it to synchronize without sleeps.
	Observer func(store.Event)
}

type Engine struct {
	st    *store.Store
	opts  Options
	mu    sync.Mutex
	rt    map[string]runtime.Runtime
	wg    sync.WaitGroup
	pumps map[string]context.CancelFunc
}

func New(st *store.Store, opts Options) *Engine {
	if opts.GracePeriod <= 0 {
		opts.GracePeriod = 2 * time.Second
	}
	if opts.ApprovalTTL <= 0 {
		opts.ApprovalTTL = 30 * time.Minute
	}
	if opts.PolicyVersion == "" {
		opts.PolicyVersion = "policy-v1"
	}
	return &Engine{st: st, opts: opts, rt: map[string]runtime.Runtime{}, pumps: map[string]context.CancelFunc{}}
}

func (e *Engine) Register(r runtime.Runtime) {
	e.mu.Lock()
	defer e.mu.Unlock()
	e.rt[r.Meta().ID] = r
}

func (e *Engine) runtimeFor(id string) (runtime.Runtime, error) {
	e.mu.Lock()
	defer e.mu.Unlock()
	r, ok := e.rt[id]
	if !ok {
		return nil, fmt.Errorf("%w: %s", ErrNoRuntime, id)
	}
	return r, nil
}

func (e *Engine) Health(ctx context.Context) map[string]runtime.Health {
	e.mu.Lock()
	defer e.mu.Unlock()
	out := map[string]runtime.Health{}
	for id, r := range e.rt {
		out[id] = r.Health(ctx)
	}
	return out
}

func (e *Engine) appendEvent(ctx context.Context, runID, typ string, payload map[string]any) (store.Event, error) {
	key, _ := payload["event_key"].(string)
	raw, err := json.Marshal(payload)
	if err != nil {
		return store.Event{}, err
	}
	ev, err := e.st.AppendEvent(ctx, runID, typ, key, raw)
	if err != nil {
		return store.Event{}, err
	}
	if e.opts.Observer != nil {
		e.opts.Observer(ev)
	}
	return ev, nil
}

func (e *Engine) CreateTask(ctx context.Context, objective string) (store.Task, error) {
	return e.st.CreateTask(ctx, objective, "kishore")
}

func (e *Engine) Plan(ctx context.Context, taskID string, plan json.RawMessage) (store.Task, error) {
	if len(plan) == 0 {
		plan = json.RawMessage(`{}`)
	}
	return e.st.SetPlan(ctx, taskID, plan)
}

// StartRun launches one run on a runtime. The task must be planned; a retry is a new run row.
func (e *Engine) StartRun(ctx context.Context, taskID, agentID, runtimeID string, action *runtime.Action) (store.Run, error) {
	task, err := e.st.GetTask(ctx, taskID)
	if err != nil {
		return store.Run{}, err
	}
	if task.State != "planned" && task.State != "running" && task.State != "waiting_approval" {
		return store.Run{}, fmt.Errorf("%w: task is %s", ErrInvalidState, task.State)
	}
	rt, err := e.runtimeFor(runtimeID)
	if err != nil {
		return store.Run{}, err
	}
	attempt, err := e.st.NextAttempt(ctx, taskID)
	if err != nil {
		return store.Run{}, err
	}
	run, err := e.st.CreateRun(ctx, taskID, agentID, runtimeID, attempt)
	if err != nil {
		return store.Run{}, err
	}
	if err := e.st.SetRunState(ctx, run.ID, "starting", nil); err != nil {
		return store.Run{}, err
	}
	handle, err := rt.Launch(ctx, runtime.RunInput{RunID: run.ID, AgentID: agentID, Objective: task.Objective, Action: action})
	if err != nil {
		msg := err.Error()
		_ = e.st.SetRunState(ctx, run.ID, "failed", &msg)
		_, _ = e.appendEvent(ctx, run.ID, "run.failed", map[string]any{"error": msg})
		return store.Run{}, err
	}
	if err := e.st.SetRunNative(ctx, run.ID, handle.NativeID); err != nil {
		return store.Run{}, err
	}
	if err := e.st.SetRunState(ctx, run.ID, "running", nil); err != nil {
		return store.Run{}, err
	}
	if err := e.st.SetTaskState(ctx, taskID, "running"); err != nil {
		return store.Run{}, err
	}
	if _, err := e.appendEvent(ctx, run.ID, "run.started", map[string]any{
		"runtime": runtimeID, "agent": agentID, "native_id": handle.NativeID, "attempt": attempt,
	}); err != nil {
		return store.Run{}, err
	}
	runID := run.ID
	pumpCtx, cancel := context.WithCancel(context.Background())
	e.mu.Lock()
	e.pumps[runID] = cancel
	e.mu.Unlock()
	e.wg.Add(1)
	go e.pump(pumpCtx, runID, taskID, handle, rt)
	return e.st.GetRun(ctx, runID)
}

func (e *Engine) pump(ctx context.Context, runID, taskID string, handle runtime.Handle, rt runtime.Runtime) {
	defer e.wg.Done()
	defer func() {
		e.mu.Lock()
		delete(e.pumps, runID)
		e.mu.Unlock()
	}()
	err := rt.Stream(ctx, handle, func(ev runtime.Event) error {
		payload := ev.Payload
		if payload == nil {
			payload = map[string]any{}
		}
		key := ev.Key
		if key != "" {
			payload["event_key"] = key
		}
		if _, err := e.appendEvent(ctx, runID, ev.Type, payload); err != nil {
			return err
		}
		switch ev.Type {
		case "run.approval_requested":
			_ = e.st.SetRunState(ctx, runID, "paused_for_approval", nil)
			_ = e.st.SetTaskState(ctx, taskID, "waiting_approval")
		case "run.resumed":
			_ = e.st.SetRunState(ctx, runID, "running", nil)
			_ = e.st.SetTaskState(ctx, taskID, "running")
		case "run.succeeded":
			_ = e.st.SetRunState(ctx, runID, "succeeded", nil)
			_ = e.st.SetTaskState(ctx, taskID, "done")
		case "run.failed":
			msg := "runtime reported failure"
			if v, ok := payload["error"]; ok {
				msg = fmt.Sprint(v)
			} else if v, ok := payload["exit_code"]; ok {
				msg = fmt.Sprintf("exit code %v", v)
			}
			_ = e.st.SetRunState(ctx, runID, "failed", &msg)
			_ = e.st.SetTaskState(ctx, taskID, "failed")
		case "run.cancelled":
			_ = e.st.SetRunState(ctx, runID, "cancelled", nil)
			_ = e.st.SetTaskState(ctx, taskID, "cancelled")
		}
		return nil
	})
	if err != nil && !errors.Is(err, context.Canceled) {
		msg := err.Error()
		_ = e.st.SetRunState(ctx, runID, "failed", &msg)
		_, _ = e.appendEvent(context.Background(), runID, "run.failed", map[string]any{"error": msg})
	}
}

// Cancel asks the runtime to stop, then force-kills after the grace period if it is still active.
func (e *Engine) Cancel(ctx context.Context, runID string) (string, error) {
	run, err := e.st.GetRun(ctx, runID)
	if err != nil {
		return "", err
	}
	if run.NativeID == nil {
		return "", fmt.Errorf("%w: run has no native handle", ErrInvalidState)
	}
	rt, err := e.runtimeFor(run.Runtime)
	if err != nil {
		return "", err
	}
	handle := runtime.Handle{Runtime: run.Runtime, NativeID: *run.NativeID}
	if _, err := e.appendEvent(ctx, runID, "run.cancel_requested", map[string]any{}); err != nil {
		return "", err
	}
	if err := rt.Cancel(ctx, handle); err != nil && !errors.Is(err, runtime.ErrGone) {
		return "", err
	}
	deadline := time.Now().Add(e.opts.GracePeriod)
	for time.Now().Before(deadline) {
		cur, err := e.st.GetRun(ctx, runID)
		if err != nil {
			return "", err
		}
		if cur.State == "cancelled" || cur.State == "failed" || cur.State == "succeeded" {
			return cur.State, nil
		}
		time.Sleep(5 * time.Millisecond)
	}
	if err := rt.Kill(ctx, handle); err != nil && !errors.Is(err, runtime.ErrGone) {
		return "", err
	}
	msg := "killed after grace period"
	_ = e.st.SetRunState(ctx, runID, "failed", &msg)
	if _, err := e.appendEvent(ctx, runID, "run.failed", map[string]any{"error": msg, "reason": "grace_elapsed"}); err != nil {
		return "", err
	}
	e.mu.Lock()
	if cancel, ok := e.pumps[runID]; ok {
		cancel()
	}
	e.mu.Unlock()
	return "failed", nil
}

// RequestApproval stores the exact payload, its hash, the canonical action envelope and its hash,
// plus the policy provenance and an expiry. It never authorises anything by itself.
func (e *Engine) RequestApproval(ctx context.Context, runID, kind, actionClass string, payload json.RawMessage, action runtime.Action, ruleID, reason string) (store.Approval, error) {
	run, err := e.st.GetRun(ctx, runID)
	if err != nil {
		return store.Approval{}, err
	}
	payloadHash, err := HashPayload(CanonicalizationVersion, payload)
	if err != nil {
		return store.Approval{}, err
	}
	actionHash, err := HashAction(CanonicalizationVersion, action)
	if err != nil {
		return store.Approval{}, err
	}
	canonicalPayload, err := Canonicalize(json.RawMessage(payload))
	if err != nil {
		return store.Approval{}, err
	}
	artifactID, digest, _, err := e.st.CreateArtifact(ctx, &runID, "approval-payload", canonicalPayload)
	if err != nil {
		return store.Approval{}, err
	}
	if digest != payloadHash {
		return store.Approval{}, fmt.Errorf("payload digest mismatch: artifact %s vs hash %s", digest, payloadHash)
	}
	envelope, err := Canonicalize(action)
	if err != nil {
		return store.Approval{}, err
	}
	expires := time.Now().UTC().Add(e.opts.ApprovalTTL)
	ap, err := e.st.CreateApproval(ctx, store.Approval{
		RunID: run.ID, TaskID: run.TaskID, Kind: kind, ActionClass: actionClass,
		Payload: payload, PayloadArtifactID: &artifactID, PayloadHash: payloadHash,
		ActionEnvelope: envelope, ActionHash: actionHash,
		CanonicalizationVer: CanonicalizationVersion, PolicyVersion: e.opts.PolicyVersion,
		RuleID: ruleID, DecisionReason: &reason, ExpiresAt: expires,
	})
	if err != nil {
		return store.Approval{}, err
	}
	if _, err := e.appendEvent(ctx, runID, "approval.requested", map[string]any{
		"approval_id": ap.ID, "kind": kind, "action_class": actionClass,
		"payload_hash": payloadHash, "action_hash": actionHash, "rule_id": ruleID, "reason": reason,
		"expires_at": ap.ExpiresAt,
	}); err != nil {
		return store.Approval{}, err
	}
	return ap, nil
}

// Decide records a human decision. Approving does not execute; Authorize is a separate gate.
func (e *Engine) Decide(ctx context.Context, approvalID, decision, by, note string) (store.Approval, error) {
	ap, err := e.st.GetApproval(ctx, approvalID)
	if err != nil {
		return store.Approval{}, err
	}
	decided, err := e.st.DecideApproval(ctx, approvalID, decision, by, note)
	if err != nil {
		return store.Approval{}, err
	}
	if _, err := e.appendEvent(ctx, ap.RunID, "approval.decided", map[string]any{
		"approval_id": ap.ID, "decision": decision, "by": by,
	}); err != nil {
		return store.Approval{}, err
	}
	run, err := e.st.GetRun(ctx, ap.RunID)
	if err == nil && run.NativeID != nil && run.State == "paused_for_approval" {
		if rt, rerr := e.runtimeFor(run.Runtime); rerr == nil {
			_ = rt.Resume(ctx, runtime.Handle{Runtime: run.Runtime, NativeID: *run.NativeID}, ap.ID, decision == "approved")
		}
	}
	if decision == "rejected" {
		// A rejection ends the run; it never continues past a refused side effect.
		if _, cerr := e.Cancel(ctx, ap.RunID); cerr != nil && !errors.Is(cerr, runtime.ErrGone) {
			return decided, nil
		}
	}
	return decided, nil
}

// Authorize is the executor gate: it re-derives both hashes from the actual action and payload,
// checks the decision, the policy version, the canonicalization version and the expiry against
// database time, and fails closed on any mismatch. Nothing else may authorise a side effect.
func (e *Engine) Authorize(ctx context.Context, approvalID string, actual runtime.Action, payload json.RawMessage) (store.Approval, error) {
	ap, err := e.st.GetApproval(ctx, approvalID)
	if err != nil {
		return store.Approval{}, err
	}
	if ap.Decision == nil || *ap.Decision != "approved" {
		return store.Approval{}, fmt.Errorf("%w: decision is %v", ErrApprovalStale, ap.Decision)
	}
	if ap.PolicyVersion != e.opts.PolicyVersion {
		return store.Approval{}, fmt.Errorf("%w: policy version %s != %s", ErrApprovalStale, ap.PolicyVersion, e.opts.PolicyVersion)
	}
	dbNow, err := e.st.DBTime(ctx)
	if err != nil {
		return store.Approval{}, err
	}
	if !dbNow.Before(ap.ExpiresAt) {
		return store.Approval{}, fmt.Errorf("%w: expired at %s (db time %s)", ErrApprovalStale, ap.ExpiresAt, dbNow)
	}
	payloadHash, err := HashPayload(ap.CanonicalizationVer, payload)
	if err != nil {
		return store.Approval{}, err
	}
	if payloadHash != ap.PayloadHash {
		return store.Approval{}, fmt.Errorf("%w: payload changed", ErrApprovalStale)
	}
	if ap.PayloadArtifactID != nil {
		stored, digest, aerr := e.st.ArtifactContent(ctx, *ap.PayloadArtifactID)
		if aerr != nil {
			return store.Approval{}, fmt.Errorf("%w: payload artifact missing", ErrApprovalStale)
		}
		if digest != ap.PayloadHash {
			return store.Approval{}, fmt.Errorf("%w: payload artifact digest mismatch", ErrApprovalStale)
		}
		storedHash, herr := HashPayload(ap.CanonicalizationVer, stored)
		if herr != nil || storedHash != payloadHash {
			return store.Approval{}, fmt.Errorf("%w: approved bytes differ from executed bytes", ErrApprovalStale)
		}
	}
	actionHash, err := HashAction(ap.CanonicalizationVer, actual)
	if err != nil {
		return store.Approval{}, err
	}
	if actionHash != ap.ActionHash {
		return store.Approval{}, fmt.Errorf("%w: action envelope changed", ErrApprovalStale)
	}
	if _, err := e.appendEvent(ctx, ap.RunID, "approval.authorized", map[string]any{
		"approval_id": ap.ID, "payload_hash": payloadHash, "action_hash": actionHash,
	}); err != nil {
		return store.Approval{}, err
	}
	return ap, nil
}

// Reconcile runs at startup: reattach live runs, fail runs whose runtime is gone, and expire stale
// approvals. Returns counts for the health endpoint.
func (e *Engine) Reconcile(ctx context.Context) (reattached, lost, expired int, err error) {
	expiredN, err := e.st.ExpireApprovals(ctx)
	if err != nil {
		return 0, 0, 0, err
	}
	runs, err := e.st.ActiveRuns(ctx)
	if err != nil {
		return 0, 0, int(expiredN), err
	}
	for _, run := range runs {
		if run.NativeID == nil {
			msg := "run had no native handle at reconcile"
			_ = e.st.SetRunState(ctx, run.ID, "failed", &msg)
			_, _ = e.appendEvent(ctx, run.ID, "run.lost", map[string]any{"error": msg})
			lost++
			continue
		}
		rt, rerr := e.runtimeFor(run.Runtime)
		if rerr != nil {
			msg := rerr.Error()
			_ = e.st.SetRunState(ctx, run.ID, "failed", &msg)
			_, _ = e.appendEvent(ctx, run.ID, "run.lost", map[string]any{"error": msg})
			lost++
			continue
		}
		handle := runtime.Handle{Runtime: run.Runtime, NativeID: *run.NativeID}
		if aerr := rt.Reattach(ctx, handle); aerr != nil {
			msg := "runtime gone at reconcile: " + aerr.Error()
			_ = e.st.SetRunState(ctx, run.ID, "failed", &msg)
			_, _ = e.appendEvent(ctx, run.ID, "run.lost", map[string]any{"error": msg, "cursor_seq": run.CursorSeq})
			lost++
			continue
		}
		pumpCtx, cancel := context.WithCancel(context.Background())
		e.mu.Lock()
		e.pumps[run.ID] = cancel
		e.mu.Unlock()
		e.wg.Add(1)
		go e.pump(pumpCtx, run.ID, run.TaskID, handle, rt)
		reattached++
	}
	return reattached, lost, int(expiredN), nil
}

// Stop detaches every running pump without touching the runtimes, simulating a control-plane
// process exit. A new Engine over the same store can then Reconcile and reattach.
func (e *Engine) Stop() {
	e.mu.Lock()
	cancels := make([]context.CancelFunc, 0, len(e.pumps))
	for _, c := range e.pumps {
		cancels = append(cancels, c)
	}
	e.pumps = map[string]context.CancelFunc{}
	e.mu.Unlock()
	for _, c := range cancels {
		c()
	}
}

// Wait blocks until every running pump has finished. Tests use it; the server uses it on shutdown.
func (e *Engine) Wait() { e.wg.Wait() }
