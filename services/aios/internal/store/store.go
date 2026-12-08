// Package store is the Postgres persistence layer for the Phase 2 slice.
// Every state transition that produces an event writes the event and its outbox row in one
// transaction, so there is no window where a transition exists unpublished.
package store

import (
	"context"
	"crypto/sha256"
	"embed"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"sort"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

//go:embed migrations/*.sql
var migrationFS embed.FS

type Store struct {
	pool   *pgxpool.Pool
	schema string
}

func Open(ctx context.Context, dsn string) (*Store, error) {
	pool, err := pgxpool.New(ctx, dsn)
	if err != nil {
		return nil, err
	}
	if err := pool.Ping(ctx); err != nil {
		pool.Close()
		return nil, err
	}
	return &Store{pool: pool}, nil
}

// OpenInSchema isolates a test package in its own Postgres schema, so packages can run in parallel
// against one database without dropping each other's tables.
func OpenInSchema(ctx context.Context, dsn, schema string) (*Store, error) {
	cfg, err := pgxpool.ParseConfig(dsn)
	if err != nil {
		return nil, err
	}
	cfg.ConnConfig.RuntimeParams["search_path"] = schema
	pool, err := pgxpool.NewWithConfig(ctx, cfg)
	if err != nil {
		return nil, err
	}
	if _, err := pool.Exec(ctx, `create schema if not exists `+schema); err != nil {
		pool.Close()
		return nil, err
	}
	if err := pool.Ping(ctx); err != nil {
		pool.Close()
		return nil, err
	}
	return &Store{pool: pool, schema: schema}, nil
}

func (s *Store) Close() { s.pool.Close() }

func (s *Store) Migrate(ctx context.Context) error {
	_, err := s.pool.Exec(ctx, `create table if not exists schema_migrations (name text primary key, applied_at timestamptz not null default now())`)
	if err != nil {
		return err
	}
	entries, err := migrationFS.ReadDir("migrations")
	if err != nil {
		return err
	}
	names := make([]string, 0, len(entries))
	for _, e := range entries {
		names = append(names, e.Name())
	}
	sort.Strings(names)
	for _, name := range names {
		var exists bool
		if err := s.pool.QueryRow(ctx, `select exists(select 1 from schema_migrations where name=$1)`, name).Scan(&exists); err != nil {
			return err
		}
		if exists {
			continue
		}
		body, err := migrationFS.ReadFile("migrations/" + name)
		if err != nil {
			return err
		}
		tx, err := s.pool.Begin(ctx)
		if err != nil {
			return err
		}
		if _, err := tx.Exec(ctx, `select pg_advisory_xact_lock(7461696073)`); err != nil {
			_ = tx.Rollback(ctx)
			return err
		}
		if _, err := tx.Exec(ctx, string(body)); err != nil {
			_ = tx.Rollback(ctx)
			return fmt.Errorf("migration %s: %w", name, err)
		}
		if _, err := tx.Exec(ctx, `insert into schema_migrations(name) values ($1)`, name); err != nil {
			_ = tx.Rollback(ctx)
			return err
		}
		if err := tx.Commit(ctx); err != nil {
			return err
		}
	}
	return nil
}

// Reset drops and recreates the store's schema; tests only.
func (s *Store) Reset(ctx context.Context) error {
	if s.schema != "" {
		if _, err := s.pool.Exec(ctx, `drop schema if exists `+s.schema+` cascade`); err != nil {
			return err
		}
		_, err := s.pool.Exec(ctx, `create schema `+s.schema)
		return err
	}
	if _, err := s.pool.Exec(ctx, `drop schema public cascade`); err != nil {
		return err
	}
	_, err := s.pool.Exec(ctx, `create schema public`)
	return err
}

type Task struct {
	ID           string          `json:"id"`
	Objective    string          `json:"objective"`
	CreatedBy    string          `json:"created_by"`
	State        string          `json:"state"`
	Plan         json.RawMessage `json:"plan,omitempty"`
	ParentTaskID *string         `json:"parent_task_id,omitempty"`
	CreatedAt    time.Time       `json:"created_at"`
	UpdatedAt    time.Time       `json:"updated_at"`
}

type Run struct {
	ID            string     `json:"id"`
	TaskID        string     `json:"task_id"`
	AgentID       string     `json:"agent_id"`
	Runtime       string     `json:"runtime"`
	Engine        *string    `json:"engine,omitempty"`
	Model         *string    `json:"model,omitempty"`
	RoutingReason *string    `json:"routing_reason,omitempty"`
	Worktree      *string    `json:"worktree,omitempty"`
	Attempt       int        `json:"attempt"`
	State         string     `json:"state"`
	NativeID      *string    `json:"native_id,omitempty"`
	CursorSeq     int64      `json:"cursor_seq"`
	Demo          bool       `json:"demo"`
	CostUSD       *float64   `json:"cost_usd"`
	StartedAt     *time.Time `json:"started_at,omitempty"`
	EndedAt       *time.Time `json:"ended_at,omitempty"`
	Error         *string    `json:"error,omitempty"`
	CreatedAt     time.Time  `json:"created_at"`
	UpdatedAt     time.Time  `json:"updated_at"`
}

type Event struct {
	ID        int64           `json:"id"`
	RunID     string          `json:"run_id"`
	TaskID    *string         `json:"task_id,omitempty"`
	Seq       int64           `json:"seq"`
	Type      string          `json:"type"`
	Payload   json.RawMessage `json:"payload"`
	CreatedAt time.Time       `json:"created_at"`
}

type Approval struct {
	ID                  string          `json:"id"`
	RunID               string          `json:"run_id"`
	TaskID              string          `json:"task_id"`
	Kind                string          `json:"kind"`
	ActionClass         string          `json:"action_class"`
	Payload             json.RawMessage `json:"payload"`
	PayloadArtifactID   *string         `json:"payload_artifact_id,omitempty"`
	PayloadHash         string          `json:"payload_hash"`
	ActionEnvelope      json.RawMessage `json:"action_envelope"`
	ActionHash          string          `json:"action_hash"`
	CanonicalizationVer string          `json:"canonicalization_version"`
	PolicyVersion       string          `json:"policy_version"`
	RuleID              string          `json:"rule_id"`
	DecisionReason      *string         `json:"decision_reason,omitempty"`
	ExternalCorrelation json.RawMessage `json:"external_correlation,omitempty"`
	RequestedAt         time.Time       `json:"requested_at"`
	ExpiresAt           time.Time       `json:"expires_at"`
	DecidedAt           *time.Time      `json:"decided_at,omitempty"`
	Decision            *string         `json:"decision"`
	DecidedBy           *string         `json:"decided_by,omitempty"`
	Note                *string         `json:"note,omitempty"`
}

const taskCols = `id::text, objective, created_by, state, coalesce(plan,'null'::jsonb), parent_task_id::text, created_at, updated_at`

func scanTask(row pgx.Row) (Task, error) {
	var t Task
	err := row.Scan(&t.ID, &t.Objective, &t.CreatedBy, &t.State, &t.Plan, &t.ParentTaskID, &t.CreatedAt, &t.UpdatedAt)
	return t, err
}

func (s *Store) CreateTask(ctx context.Context, objective, createdBy string) (Task, error) {
	if createdBy == "" {
		createdBy = "kishore"
	}
	return scanTask(s.pool.QueryRow(ctx,
		`insert into tasks(objective, created_by) values ($1,$2) returning `+taskCols, objective, createdBy))
}

func (s *Store) GetTask(ctx context.Context, id string) (Task, error) {
	return scanTask(s.pool.QueryRow(ctx, `select `+taskCols+` from tasks where id=$1`, id))
}

func (s *Store) SetPlan(ctx context.Context, taskID string, plan json.RawMessage) (Task, error) {
	return scanTask(s.pool.QueryRow(ctx,
		`update tasks set plan=$2, state='planned', updated_at=now() where id=$1 and state in ('draft','planned') returning `+taskCols,
		taskID, plan))
}

func (s *Store) SetTaskState(ctx context.Context, taskID, state string) error {
	_, err := s.pool.Exec(ctx, `update tasks set state=$2, updated_at=now() where id=$1`, taskID, state)
	return err
}

const runCols = `id::text, task_id::text, agent_id, runtime, engine, model, routing_reason, worktree, attempt,
 state, native_id, cursor_seq, demo, cost_usd, started_at, ended_at, error, created_at, updated_at`

func scanRun(row pgx.Row) (Run, error) {
	var r Run
	err := row.Scan(&r.ID, &r.TaskID, &r.AgentID, &r.Runtime, &r.Engine, &r.Model, &r.RoutingReason, &r.Worktree,
		&r.Attempt, &r.State, &r.NativeID, &r.CursorSeq, &r.Demo, &r.CostUSD, &r.StartedAt, &r.EndedAt, &r.Error,
		&r.CreatedAt, &r.UpdatedAt)
	return r, err
}

func (s *Store) NextAttempt(ctx context.Context, taskID string) (int, error) {
	var n int
	err := s.pool.QueryRow(ctx, `select coalesce(max(attempt),0)+1 from runs where task_id=$1`, taskID).Scan(&n)
	return n, err
}

func (s *Store) CreateRun(ctx context.Context, taskID, agentID, runtimeID string, attempt int) (Run, error) {
	return scanRun(s.pool.QueryRow(ctx,
		`insert into runs(task_id, agent_id, runtime, attempt) values ($1,$2,$3,$4) returning `+runCols,
		taskID, agentID, runtimeID, attempt))
}

func (s *Store) GetRun(ctx context.Context, id string) (Run, error) {
	return scanRun(s.pool.QueryRow(ctx, `select `+runCols+` from runs where id=$1`, id))
}

func (s *Store) SetRunState(ctx context.Context, runID, state string, errMsg *string) error {
	_, err := s.pool.Exec(ctx, `update runs set state=$2, error=$3, updated_at=now(),
		started_at = case when $2='running' and started_at is null then now() else started_at end,
		ended_at = case when $2 in ('succeeded','failed','cancelled') then now() else ended_at end
		where id=$1`, runID, state, errMsg)
	return err
}

func (s *Store) SetRunNative(ctx context.Context, runID, nativeID string) error {
	_, err := s.pool.Exec(ctx, `update runs set native_id=$2, updated_at=now() where id=$1`, runID, nativeID)
	return err
}

func (s *Store) ActiveRuns(ctx context.Context) ([]Run, error) {
	rows, err := s.pool.Query(ctx, `select `+runCols+` from runs where state in ('queued','starting','running','paused_for_approval') order by created_at`)
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	var out []Run
	for rows.Next() {
		r, err := scanRun(rows)
		if err != nil {
			return nil, err
		}
		out = append(out, r)
	}
	return out, rows.Err()
}

// AppendEvent assigns the next per-run sequence, stores the event and the outbox row atomically.
// Duplicate deliveries are idempotent on (run_id, seq): the existing event is returned.
// AppendEvent assigns the next per-run sequence, stores the event and the outbox row atomically.
// A non-empty key makes duplicate deliveries idempotent: a repeat returns the stored event.
func (s *Store) AppendEvent(ctx context.Context, runID, typ, key string, payload json.RawMessage) (Event, error) {
	if len(payload) == 0 {
		payload = json.RawMessage(`{}`)
	}
	tx, err := s.pool.Begin(ctx)
	if err != nil {
		return Event{}, err
	}
	defer func() { _ = tx.Rollback(ctx) }()

	// A duplicate delivery must not consume a sequence number.
	if key != "" {
		var existing Event
		serr := tx.QueryRow(ctx, `select id, run_id::text, task_id::text, seq, type, payload, created_at
			from events where run_id=$1 and event_key=$2`, runID, key).
			Scan(&existing.ID, &existing.RunID, &existing.TaskID, &existing.Seq, &existing.Type, &existing.Payload, &existing.CreatedAt)
		if serr == nil {
			if err := tx.Commit(ctx); err != nil {
				return Event{}, err
			}
			return existing, nil
		}
		if !errors.Is(serr, pgx.ErrNoRows) {
			return Event{}, serr
		}
	}

	var taskID *string
	if err := tx.QueryRow(ctx, `update runs set cursor_seq = cursor_seq + 1, updated_at = now()
		where id=$1 returning task_id::text`, runID).Scan(&taskID); err != nil {
		return Event{}, fmt.Errorf("advance cursor: %w", err)
	}
	var seq int64
	if err := tx.QueryRow(ctx, `select cursor_seq from runs where id=$1`, runID).Scan(&seq); err != nil {
		return Event{}, err
	}

	var ev Event
	insertErr := tx.QueryRow(ctx, `insert into events(run_id, task_id, seq, type, event_key, payload)
		values ($1,$2,$3,$4,nullif($5,''),$6) on conflict (run_id, seq) do nothing
		returning id, run_id::text, task_id::text, seq, type, payload, created_at`,
		runID, taskID, seq, typ, key, payload).
		Scan(&ev.ID, &ev.RunID, &ev.TaskID, &ev.Seq, &ev.Type, &ev.Payload, &ev.CreatedAt)
	if errors.Is(insertErr, pgx.ErrNoRows) {
		if err := tx.QueryRow(ctx, `select id, run_id::text, task_id::text, seq, type, payload, created_at
			from events where run_id=$1 and seq=$2`, runID, seq).
			Scan(&ev.ID, &ev.RunID, &ev.TaskID, &ev.Seq, &ev.Type, &ev.Payload, &ev.CreatedAt); err != nil {
			return Event{}, err
		}
		if _, err := tx.Exec(ctx, `insert into outbox(event_id) values ($1) on conflict (event_id) do nothing`, ev.ID); err != nil {
			return Event{}, err
		}
		if err := tx.Commit(ctx); err != nil {
			return Event{}, err
		}
		return ev, nil
	}
	if insertErr != nil {
		return Event{}, insertErr
	}
	if _, err := tx.Exec(ctx, `insert into outbox(event_id) values ($1) on conflict (event_id) do nothing`, ev.ID); err != nil {
		return Event{}, err
	}
	if err := tx.Commit(ctx); err != nil {
		return Event{}, err
	}
	return ev, nil
}

func (s *Store) EventsAfter(ctx context.Context, runID string, after int64, limit int) ([]Event, error) {
	if limit <= 0 || limit > 1000 {
		limit = 1000
	}
	rows, err := s.pool.Query(ctx, `select id, run_id::text, task_id::text, seq, type, payload, created_at
		from events where run_id=$1 and seq>$2 order by seq limit $3`, runID, after, limit)
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	var out []Event
	for rows.Next() {
		var e Event
		if err := rows.Scan(&e.ID, &e.RunID, &e.TaskID, &e.Seq, &e.Type, &e.Payload, &e.CreatedAt); err != nil {
			return nil, err
		}
		out = append(out, e)
	}
	return out, rows.Err()
}

func (s *Store) LastSeq(ctx context.Context, runID string) (int64, error) {
	var seq int64
	err := s.pool.QueryRow(ctx, `select cursor_seq from runs where id=$1`, runID).Scan(&seq)
	return seq, err
}

// CreateArtifact stores content, returning its id, sha256 and size. Small payloads are kept inline
// so the executor can re-verify the approved bytes.
func (s *Store) CreateArtifact(ctx context.Context, runID *string, kind string, content []byte) (id, digest string, size int64, err error) {
	sum := sha256.Sum256(content)
	digest = hex.EncodeToString(sum[:])
	err = s.pool.QueryRow(ctx, `insert into artifacts(run_id, kind, sha256, bytes, content)
		values ($1,$2,$3,$4,$5) returning id::text`, runID, kind, digest, len(content), content).Scan(&id)
	return id, digest, int64(len(content)), err
}

func (s *Store) ArtifactContent(ctx context.Context, id string) ([]byte, string, error) {
	var content []byte
	var digest string
	err := s.pool.QueryRow(ctx, `select content, sha256 from artifacts where id=$1`, id).Scan(&content, &digest)
	return content, digest, err
}

const approvalCols = `id::text, run_id::text, task_id::text, kind, action_class, payload, payload_artifact_id::text,
 payload_hash, action_envelope, action_hash, canonicalization_version, policy_version, rule_id, decision_reason,
 external_correlation, requested_at, expires_at, decided_at, decision, decided_by, note`

func scanApproval(row pgx.Row) (Approval, error) {
	var a Approval
	err := row.Scan(&a.ID, &a.RunID, &a.TaskID, &a.Kind, &a.ActionClass, &a.Payload, &a.PayloadArtifactID,
		&a.PayloadHash, &a.ActionEnvelope, &a.ActionHash, &a.CanonicalizationVer, &a.PolicyVersion, &a.RuleID,
		&a.DecisionReason, &a.ExternalCorrelation, &a.RequestedAt, &a.ExpiresAt, &a.DecidedAt, &a.Decision,
		&a.DecidedBy, &a.Note)
	return a, err
}

func (s *Store) CreateApproval(ctx context.Context, a Approval) (Approval, error) {
	if len(a.ExternalCorrelation) == 0 {
		a.ExternalCorrelation = nil
	}
	return scanApproval(s.pool.QueryRow(ctx, `insert into approvals(run_id, task_id, kind, action_class, payload,
		payload_artifact_id, payload_hash, action_envelope, action_hash, canonicalization_version, policy_version,
		rule_id, decision_reason, external_correlation, expires_at)
		values ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15) returning `+approvalCols,
		a.RunID, a.TaskID, a.Kind, a.ActionClass, a.Payload, a.PayloadArtifactID, a.PayloadHash, a.ActionEnvelope,
		a.ActionHash, a.CanonicalizationVer, a.PolicyVersion, a.RuleID, a.DecisionReason, a.ExternalCorrelation, a.ExpiresAt))
}

func (s *Store) GetApproval(ctx context.Context, id string) (Approval, error) {
	return scanApproval(s.pool.QueryRow(ctx, `select `+approvalCols+` from approvals where id=$1`, id))
}

func (s *Store) PendingApprovals(ctx context.Context) ([]Approval, error) {
	rows, err := s.pool.Query(ctx, `select `+approvalCols+` from approvals
		where decision is null order by requested_at`)
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	var out []Approval
	for rows.Next() {
		a, err := scanApproval(rows)
		if err != nil {
			return nil, err
		}
		out = append(out, a)
	}
	return out, rows.Err()
}

// DecideApproval applies the decision through the guarded transition path.
func (s *Store) DecideApproval(ctx context.Context, id, decision, by, note string) (Approval, error) {
	if decision != "approved" && decision != "rejected" {
		return Approval{}, fmt.Errorf("invalid decision %q", decision)
	}
	return scanApproval(s.pool.QueryRow(ctx, `update approvals
		set decision=$2, decided_at=clock_timestamp(), decided_by=$3, note=$4
		where id=$1 and decision is null and clock_timestamp() < expires_at
		returning `+approvalCols, id, decision, by, note))
}

// ExpireApprovals marks pending approvals past expiry. Called by the API/engine tick and by tests.
func (s *Store) ExpireApprovals(ctx context.Context) (int64, error) {
	tag, err := s.pool.Exec(ctx, `update approvals set decision='expired', decided_at=clock_timestamp()
		where decision is null and clock_timestamp() >= expires_at`)
	return tag.RowsAffected(), err
}

type OutboxItem struct {
	ID      int64
	EventID int64
	RunID   string
	Seq     int64
	Type    string
	Payload json.RawMessage
	Attempt int
}

func (s *Store) ClaimOutbox(ctx context.Context, owner string, n int) ([]OutboxItem, error) {
	rows, err := s.pool.Query(ctx, `
		with ready as (
			select o.id from outbox o
			where (o.status='pending' and o.available_at<=now())
			   or (o.status='leased' and o.lease_expires_at<=now())
			order by o.id for update skip locked limit $2
		), claimed as (
			update outbox o set status='leased', lease_owner=$1,
				lease_expires_at=now()+interval '60 seconds', attempt_count=o.attempt_count+1, updated_at=now()
			from ready where o.id=ready.id
			returning o.id, o.event_id, o.attempt_count
		)
		select c.id, c.event_id, e.run_id::text, e.seq, e.type, e.payload, c.attempt_count
		from claimed c join events e on e.id=c.event_id order by c.id`, owner, n)
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	var out []OutboxItem
	for rows.Next() {
		var it OutboxItem
		if err := rows.Scan(&it.ID, &it.EventID, &it.RunID, &it.Seq, &it.Type, &it.Payload, &it.Attempt); err != nil {
			return nil, err
		}
		out = append(out, it)
	}
	return out, rows.Err()
}

func (s *Store) MarkOutboxDone(ctx context.Context, id int64) error {
	_, err := s.pool.Exec(ctx, `update outbox set status='done', lease_owner=null, lease_expires_at=null, updated_at=now() where id=$1`, id)
	return err
}

// MarkOutboxFailed backs off exponentially and marks the row dead after maxAttempts.
func (s *Store) MarkOutboxFailed(ctx context.Context, id int64, cause string, maxAttempts int) (string, error) {
	if maxAttempts <= 0 {
		maxAttempts = 8
	}
	var status string
	err := s.pool.QueryRow(ctx, `update outbox set
		attempt_count = attempt_count,
		status = case when attempt_count >= $3 then 'dead' else 'pending' end,
		available_at = case when attempt_count >= $3 then available_at
			else now() + (interval '1 second' * power(2, least(attempt_count, 10))) end,
		lease_owner=null, lease_expires_at=null, last_error=$2, updated_at=now()
		where id=$1 returning status`, id, cause, maxAttempts).Scan(&status)
	return status, err
}

func (s *Store) OutboxCounts(ctx context.Context) (map[string]int64, error) {
	rows, err := s.pool.Query(ctx, `select status, count(*) from outbox group by status`)
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	out := map[string]int64{}
	for rows.Next() {
		var st string
		var n int64
		if err := rows.Scan(&st, &n); err != nil {
			return nil, err
		}
		out[st] = n
	}
	return out, rows.Err()
}

func (s *Store) DBTime(ctx context.Context) (time.Time, error) {
	var t time.Time
	err := s.pool.QueryRow(ctx, `select clock_timestamp()`).Scan(&t)
	return t, err
}
