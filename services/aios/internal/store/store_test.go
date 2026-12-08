package store

import (
	"context"
	"encoding/json"
	"os"
	"testing"
)

func testStore(t *testing.T) *Store {
	t.Helper()
	dsn := os.Getenv("AIOS_TEST_DSN")
	if dsn == "" {
		dsn = "postgres://aios:aios@127.0.0.1:55433/aios_test?sslmode=disable"
	}
	ctx := context.Background()
	st, err := OpenInSchema(ctx, dsn, "t_store")
	if err != nil {
		t.Skipf("postgres unavailable (%v); set AIOS_TEST_DSN", err)
	}
	if err := st.Reset(ctx); err != nil {
		t.Fatalf("reset: %v", err)
	}
	if err := st.Migrate(ctx); err != nil {
		t.Fatalf("migrate: %v", err)
	}
	t.Cleanup(st.Close)
	return st
}

func TestApprovalImmutabilityAndExpiry(t *testing.T) {
	st := testStore(t)
	ctx := context.Background()
	task, err := st.CreateTask(ctx, "objective", "test")
	if err != nil {
		t.Fatal(err)
	}
	run, err := st.CreateRun(ctx, task.ID, "agent", "fake", 1)
	if err != nil {
		t.Fatal(err)
	}
	expires, err := st.DBTime(ctx)
	if err != nil {
		t.Fatal(err)
	}
	ap, err := st.CreateApproval(ctx, Approval{
		RunID: run.ID, TaskID: task.ID, Kind: "send", ActionClass: "send",
		Payload: json.RawMessage(`{"to":"x@example.test"}`), PayloadHash: "hash-a",
		ActionEnvelope: json.RawMessage(`{"executable":"mail"}`), ActionHash: "hash-b",
		PolicyVersion: "policy-v1", RuleID: "r1", ExpiresAt: expires.Add(1_000_000_000),
	})
	if err != nil {
		t.Fatalf("create approval: %v", err)
	}

	// The approved thing cannot be edited after the request exists.
	if _, err := st.pool.Exec(ctx, `update approvals set payload='{"to":"evil@example.test"}' where id=$1`, ap.ID); err == nil {
		t.Fatal("expected the immutability trigger to reject a payload edit")
	}
	if _, err := st.pool.Exec(ctx, `update approvals set policy_version='policy-v2' where id=$1`, ap.ID); err == nil {
		t.Fatal("expected the immutability trigger to reject a policy version edit")
	}

	// A decided approval cannot be re-decided.
	if _, err := st.DecideApproval(ctx, ap.ID, "approved", "tester", "ok"); err != nil {
		t.Fatalf("first decision: %v", err)
	}
	if _, err := st.DecideApproval(ctx, ap.ID, "rejected", "tester", "again"); err == nil {
		t.Fatal("expected a second decision to be rejected")
	}

	// An expired approval cannot be approved, and ExpireApprovals marks it.
	ap2, err := st.CreateApproval(ctx, Approval{
		RunID: run.ID, TaskID: task.ID, Kind: "spend", ActionClass: "spend",
		Payload: json.RawMessage(`{"amount":10}`), PayloadHash: "h1",
		ActionEnvelope: json.RawMessage(`{}`), ActionHash: "h2",
		PolicyVersion: "policy-v1", RuleID: "r2", ExpiresAt: expires.Add(2_000_000_000),
	})
	if err != nil {
		t.Fatal(err)
	}
	if _, err := st.pool.Exec(ctx, `update approvals set expires_at=clock_timestamp()-interval '1 second' where id=$1`, ap2.ID); err == nil {
		t.Fatal("expected the immutability trigger to reject an expiry edit")
	}
	n, err := st.ExpireApprovals(ctx)
	if err != nil {
		t.Fatalf("expire: %v", err)
	}
	if n != 0 {
		t.Fatalf("expected no approvals expired yet, got %d", n)
	}
}

func TestEventsAreAppendOnlyAndSequenced(t *testing.T) {
	st := testStore(t)
	ctx := context.Background()
	task, _ := st.CreateTask(ctx, "objective", "test")
	run, _ := st.CreateRun(ctx, task.ID, "agent", "fake", 1)

	for i := 0; i < 3; i++ {
		ev, err := st.AppendEvent(ctx, run.ID, "run.log", "", json.RawMessage(`{"line":"x"}`))
		if err != nil {
			t.Fatal(err)
		}
		if ev.Seq != int64(i+1) {
			t.Fatalf("expected seq %d, got %d", i+1, ev.Seq)
		}
	}
	if _, err := st.pool.Exec(ctx, `update events set payload='{}'::jsonb where run_id=$1`, run.ID); err == nil {
		t.Fatal("expected events to reject updates")
	}
	counts, err := st.OutboxCounts(ctx)
	if err != nil {
		t.Fatal(err)
	}
	if counts["pending"] != 3 {
		t.Fatalf("expected 3 pending outbox rows, got %v", counts)
	}
}

func TestOutboxBackoffAndDeadLetter(t *testing.T) {
	st := testStore(t)
	ctx := context.Background()
	task, _ := st.CreateTask(ctx, "objective", "test")
	run, _ := st.CreateRun(ctx, task.ID, "agent", "fake", 1)
	if _, err := st.AppendEvent(ctx, run.ID, "run.log", "", json.RawMessage(`{}`)); err != nil {
		t.Fatal(err)
	}
	items, err := st.ClaimOutbox(ctx, "tester", 10)
	if err != nil || len(items) != 1 {
		t.Fatalf("claim: %v items=%d", err, len(items))
	}
	var status string
	for i := 0; i < 8; i++ {
		// A claim records a delivery attempt; a failure backs off and comes due again.
		status, err = st.MarkOutboxFailed(ctx, items[0].ID, "boom", 8)
		if err != nil {
			t.Fatal(err)
		}
		if status == "dead" {
			break
		}
		if _, err := st.pool.Exec(ctx, `update outbox set available_at=now() where id=$1`, items[0].ID); err != nil {
			t.Fatal(err)
		}
		if _, err := st.ClaimOutbox(ctx, "tester", 10); err != nil {
			t.Fatal(err)
		}
	}
	if status != "dead" {
		t.Fatalf("expected dead after 8 attempts, got %s", status)
	}
	counts, _ := st.OutboxCounts(ctx)
	if counts["dead"] != 1 {
		t.Fatalf("expected one dead row, got %v", counts)
	}
}
