-- Phase 2 first slice (D-010, D-014). No knowledge tables, no scheduler, no cost ledger.
create extension if not exists pgcrypto with schema public;

create table tasks (
  id uuid primary key default gen_random_uuid(),
  objective text not null,
  created_by text not null default 'kishore',
  state text not null default 'draft',
  plan jsonb,
  parent_task_id uuid references tasks(id),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint tasks_state_chk check (state in
    ('draft','planned','running','waiting_approval','waiting_input','done','failed','cancelled'))
);

create table runs (
  id uuid primary key default gen_random_uuid(),
  task_id uuid not null references tasks(id),
  agent_id text not null,
  runtime text not null,
  engine text,
  model text,
  routing_reason text,
  worktree text,
  attempt int not null default 1,
  state text not null default 'queued',
  native_id text,
  cursor_seq bigint not null default 0,
  demo boolean not null default false,
  cost_usd numeric(12,4),              -- unknown cost stays NULL; no zero default
  started_at timestamptz,
  ended_at timestamptz,
  error text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint runs_state_chk check (state in
    ('queued','starting','running','paused_for_approval','succeeded','failed','cancelled'))
);
create index runs_task_idx on runs (task_id, attempt);
create unique index runs_one_active_per_task on runs (task_id) where state in ('queued','starting','running','paused_for_approval');

create table run_steps (
  id bigserial primary key,
  run_id uuid not null references runs(id),
  seq int not null,
  name text not null,
  kind text not null default 'step',
  status text not null default 'running',
  attempts int not null default 1,
  detail text,
  started_at timestamptz not null default now(),
  ended_at timestamptz,
  unique (run_id, seq)
);

create table events (
  id bigserial primary key,
  run_id uuid not null references runs(id),
  task_id uuid references tasks(id),
  seq bigint not null,
  type text not null,
  event_key text,                       -- producer-side identity; duplicate deliveries collide here
  payload jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  unique (run_id, seq)
);
create unique index events_run_key_uniq on events (run_id, event_key) where event_key is not null;
create index events_run_seq_idx on events (run_id, seq);

create table artifacts (
  id uuid primary key default gen_random_uuid(),
  run_id uuid references runs(id),
  kind text not null,
  path text,
  sha256 text not null,
  bytes bigint not null,
  content bytea,
  created_at timestamptz not null default now()
);

create table approvals (
  id uuid primary key default gen_random_uuid(),
  run_id uuid not null references runs(id),
  task_id uuid not null references tasks(id),
  kind text not null,
  action_class text not null,
  payload jsonb not null,               -- canonical: what the human saw
  payload_artifact_id uuid references artifacts(id),
  payload_hash text not null,
  action_envelope jsonb not null,       -- canonical: what would run
  action_hash text not null,
  canonicalization_version text not null default 'v1',
  policy_version text not null,
  rule_id text not null,
  decision_reason text,
  external_correlation jsonb,           -- e.g. a T3 command_hash; never an authority (D-012)
  requested_at timestamptz not null default now(),
  expires_at timestamptz not null,      -- required: an approval that can authorise a side effect
  decided_at timestamptz,
  decision text,
  decided_by text,
  note text,
  constraint approvals_decision_chk check (decision is null or decision in
    ('approved','rejected','expired','invalidated')),
  constraint approvals_expiry_after_request_chk check (expires_at > requested_at)
);
create index approvals_pending_idx on approvals (decision, expires_at);

create table outbox (
  id bigserial primary key,
  event_id bigint not null unique references events(id),
  status text not null default 'pending',
  attempt_count int not null default 0,
  available_at timestamptz not null default now(),
  lease_owner text,
  lease_expires_at timestamptz,
  last_error text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint outbox_status_chk check (status in ('pending','leased','done','dead'))
);
create index outbox_ready_idx on outbox (status, available_at);

-- Approval integrity: the approved thing may never be edited after the request is created.
create or replace function approvals_guard() returns trigger language plpgsql as $$
begin
  if new.run_id <> old.run_id or new.task_id <> old.task_id
     or new.kind <> old.kind or new.action_class <> old.action_class
     or new.payload is distinct from old.payload
     or new.payload_hash <> old.payload_hash
     or new.action_envelope is distinct from old.action_envelope
     or new.action_hash <> old.action_hash
     or new.canonicalization_version <> old.canonicalization_version
     or new.policy_version <> old.policy_version
     or new.rule_id <> old.rule_id
     or new.expires_at <> old.expires_at
     or new.requested_at <> old.requested_at then
    raise exception 'approval % is immutable after request', old.id using errcode = 'P0001';
  end if;

  if old.decision is not null and old.decision <> 'expired'
     and (new.decision is distinct from old.decision or new.decided_at is distinct from old.decided_at) then
    raise exception 'approval % already decided as %', old.id, old.decision using errcode = 'P0001';
  end if;

  if new.decision = 'approved' and clock_timestamp() >= old.expires_at then
    raise exception 'approval % expired at %; refusing to approve', old.id, old.expires_at using errcode = 'P0002';
  end if;
  return new;
end $$;
create trigger approvals_immutable before update on approvals
  for each row execute function approvals_guard();

-- Events are append-only.
create or replace function events_append_only() returns trigger language plpgsql as $$
begin
  raise exception 'events are append-only' using errcode = 'P0001';
end $$;
create trigger events_no_update before update or delete on events
  for each row execute function events_append_only();
