# Contracts for Kishore Agent OS - Phase 1

Status: **proposal**, not implementation. Nothing in this document exists as code yet. It is written
against the Phase 0 audit (`../audit/`) and the analysed product (`../../knowledge-library/ai-agent-os-video/`).

Design constraints inherited from the audit, in priority order:

1. `dotfiles` stays the single source of truth for agent, skill and MCP definitions
   (`dotfiles/docs/agent-os/README.md:8-20`). This service stores **runtime state only**.
2. Provider credentials are unreliable: 4 of 9 configured providers failed on 2026-11-29
   (`../audit/integration-gaps.md` section 2). Capability, auth state and model fallback are part of
   the model, not an afterthought.
3. No new infrastructure without a reason: Postgres + one binary + one web app. No Kafka, no
   Kubernetes, no Temporal, no mandatory Redis (`../audit/architecture-gaps.md` section 3).
4. Every irreversible action is an approval object with the exact payload (`security-audit.md` S-02).

## 1. Runtime adapter contract

A runtime is an installed CLI that can execute an agent non-interactively. Verified entry points
(`../audit/runtime-inventory.md` section 1): `pi -p`, `claude --print`, `codex exec`,
`opencode run`, `commandcode -p`, `cursor agent -p`, `gemini -p`.

```go
// AgentRuntime is implemented once per installed CLI. Adapters never own task state.
type AgentRuntime interface {
    ID() string                        // "pi", "claude-code", "codex", ...
    Meta() RuntimeMeta                 // version, binary path, config path, capabilities
    Health(ctx context.Context) Health // cheap probe: binary present, config readable, provider usable
    Launch(ctx context.Context, in RunInput) (RunHandle, error)
    Stream(ctx context.Context, h RunHandle, out chan<- Event) error
    Cancel(ctx context.Context, h RunHandle) error
}

type Health struct {
    State        HealthState // ready | missing | unauthenticated | rate_limited | broken
    CheckedAt    time.Time
    Detail       string      // exact stderr line, trimmed
    Providers    []ProviderHealth
}

type ProviderHealth struct {
    Provider  string   // "anthropic", "commandcode", ...
    State     string   // ready | expired | invalid_key | not_in_plan | unknown
    Models    []string // ids usable right now, as far as the probe proves
    CheckedAt time.Time
    Evidence  string   // the command that proved it and its first failing line
}

type RunInput struct {
    RunID        string
    AgentID      string
    Objective    string            // rendered task text
    SystemPrompt string            // persona, from the registry
    Cwd          string            // isolated worktree path
    Model        ModelPreference   // ordered fallbacks, resolved by the router
    ToolPolicy   ToolPolicy        // allow/deny, approval-required set
    Env          map[string]string // scoped secrets for this run only
    Limits       Limits            // wall clock, tokens, cost ceiling
}

type RunHandle struct{ Runtime, NativeID, Cwd string }
```

Non-negotiable adapter rules:

- `Launch` must fail fast with a typed error when `Health` is not `ready`; no silent hang (this
  machine produced a 403 `MODEL_NOT_IN_PLAN` and an expired OAuth mid-audit).
- The adapter reports events; it does not decide task state. The control plane owns transitions.
- Secrets are passed as env for the child process only, never written to the run row or logs.
- `Cwd` is always an isolated worktree (`treehouse` pool, `home/.config/treehouse/config.toml`), never
  the user's checkout.

## 2. Agent registry record

Ingested from `dotfiles/agents/*.md`, `~/.pi/agent/subagent-manager/agents/*.yml` and
`portable-pstack/core/roles.yaml`; the control plane never edits them.

```json
{
  "id": "researcher",
  "display_name": "Researcher",
  "source": {"kind": "dotfiles", "path": "home/.pi/agent/subagent-manager/agents/researcher.yml", "commit": "12ad741"},
  "role": "research",
  "runtime": "pi",
  "engine": "commandcode",
  "model_preference": ["commandcode/deepseek/deepseek-v4.1-flash", "commandcode/deepseek/deepseek-v4.1-flash-fast"],
  "thinking": "medium",
  "capabilities": ["repo-research", "web-research", "evidence-synthesis"],
  "tools": {"allow": ["read", "bash:git*", "bash:rg*"], "ask": ["bash:curl*"], "deny": ["edit", "write"]},
  "skills": ["project-execution-handoff", "video-knowledge"],
  "mcp": ["graft"],
  "execution_mode": "subagent",
  "approval_required": ["publish", "spend", "infra-change"],
  "limits": {"wall_clock_s": 1800, "max_cost_usd": 2.0},
  "status": "active",
  "version": "1",
  "last_health": {"state": "ready", "checked_at": "2026-11-29T08:15:00Z", "detail": "deepseek ok, gpt-6.1-terra 403"}
}
```

Two-level indirection is deliberate: **agent -> engine -> model**, with the router choosing the model
inside the engine (observed in the analysed product, `agents-discovered.md` section 1).

## 3. Task and run state machine

```
task:  draft -> planned -> running -> (waiting_approval | waiting_input) -> running
                 \-> done | failed | cancelled            ^                      |
                                                          +----------------------+
run:   queued -> starting -> running -> (paused_for_approval) -> running -> succeeded
                     \-> failed           \-> cancelled                \-> failed
```

Rules:

- A task may have many runs; a run belongs to exactly one agent and one worktree.
- `waiting_approval` is a first-class run state, not an error. The approval row holds the payload.
- Retries create a **new run** with `attempt = n`, never a mutated run.
- Cancellation is cooperative: signal, then a hard kill after a grace period; both are recorded.
- Every transition writes an event in the same transaction as the state change (outbox pattern).

## 4. Event model

```sql
create table events (
  id           bigserial primary key,
  run_id       uuid references runs(id),
  task_id      uuid references tasks(id),
  seq          bigint not null,                -- monotonic per run
  type         text not null,                  -- run.started, run.token, tool.call, approval.requested, ...
  payload      jsonb not null,
  created_at   timestamptz not null default now(),
  published_at timestamptz                     -- null until the outbox publisher ships it
);
create index on events (run_id, seq);
create unique index on events (run_id, seq, type);
```

- UI stream: SSE from the API, replayable from `seq` (no websocket needed for one user).
- The event row and its outbox row are inserted in **one transaction** with the state change, so there
  is no window in which a state change exists unpublished or an outbox row exists without its event.
- Claiming work: `update outbox set status='leased', lease_owner=$1, lease_expires_at=now()+interval '60 seconds'
  where id in (select id from outbox where status='pending' and available_at<=now() order by id for update skip locked limit $2)`.
- Failure is retried with exponential backoff by raising `attempt_count` and `available_at`. After
  `max_attempts` (default 8) the row becomes `dead`, which is terminal and surfaces in
  `GET /api/health`; `dead` is not silently retried and not deleted.
- Consumers must be idempotent on `(run_id, seq)`, because delivery is at-least-once.
- Event vocabulary is closed; adapters map their native output onto it. Unknown native output becomes
  `run.log` with the raw line preserved.

## 5. Permission and approval model

No class is allowed by default. Every row below requires an explicit allow-list entry that names the
executable identity and its structured argument constraints; anything unmatched falls through to
`approval required`, and anything unclassifiable is hard-denied (D-011, corrected per round 002).

| Class | Examples | Rule |
|---|---|---|
| read | file read, search, git log | allow only for classified read-only operations whose executable identity and argument constraints are allow-listed |
| write-in-worktree | edit, commit | default deny; allow only for allow-listed executables acting inside the run's own worktree; any write outside it requires approval |
| network-read | web fetch, API GET | default deny; allow only when destination and executable are both allow-listed; any unlisted egress requires approval |
| send/post/publish | email, social post, PR, deploy | **approval required**, exact payload artefact attached |
| spend | paid API call above ceiling, purchase | **approval required**, amount attached |
| infra | terraform apply, kubectl apply, migrations against a non-disposable database | **approval required**, plan diff attached |
| secret access | reading a stored credential | **hard deny in the first slice**; only a separately designed scoped-secret broker path may grant access, and never as an implicit per-run bypass |

Policy model (D-011): a declarative policy document, versioned with the run, evaluated in this order -
**hard deny** (credential reads, privilege escalation, destructive operations outside the run worktree,
policy or config tampering, unclassifiable command), **require approval** (writes outside the worktree,
unlisted network egress, git push or PR creation, send/post/publish, spend above ceiling, infrastructure
apply, migration against a non-disposable database), **allow** (only allow-listed executables with
structured argument constraints inside the worktree and within limits), **default deny**. Rules carry
`id`, `version`, `action_class`, `effect`, resolved executable identity, structured argument constraints
(never a string prefix), cwd and write scope, network destinations, resource ceilings, required approval
kind and rationale.

**Shell interpreters are hard-denied in the first slice.** Not require-approval, not approvable: an
arbitrary shell string is not a reviewable action, so the only path is to convert it into a structured
action that the policy can classify. D-011 is the stricter of the two earlier wordings and wins.
An approval binds a canonical action envelope
`{policy_version, executable_identity, argv, cwd, write_scope, network_scope, env_key_names,
payload_artifact_sha256, resource_limits}`, hashed with a pinned canonicalisation version and re-checked
immediately before execution.

Approval record:

```sql
create table approvals (
  id uuid primary key,
  run_id uuid not null references runs(id),
  task_id uuid not null references tasks(id),
  kind text not null,                        -- send | post | publish | deploy | spend | infra
  action_class text not null,                -- matches policy action_class
  payload jsonb not null,                    -- the exact outbound content or diff as shown to the human
  payload_artifact_id uuid references artifacts(id),  -- immutable copy of the same bytes
  payload_hash text not null,                -- proves the payload is what the human approved
  action_envelope jsonb not null,            -- executable identity, argv, cwd, scopes, env key names, limits
  action_hash text not null,                 -- proves the action; separate from payload_hash on purpose
  canonicalization_version text not null default 'v1',
  policy_version text not null,              -- distinct from the canonicalisation version
  rule_id text not null,                     -- the policy rule that produced this decision
  decision_reason text,                      -- why the policy asked, in words the UI can show
  external_correlation jsonb,                -- e.g. T3 command_hash, never an authority
  requested_at timestamptz not null default now(),
  expires_at timestamptz,                    -- an approval may not outlive its run or policy
  decided_at timestamptz,
  decision text,                             -- approved | rejected | expired | invalidated
  decided_by text,
  note text
);
```

Two hashes, on purpose: `payload_hash` proves the bytes the human saw, `action_hash` proves the
executable identity, argv, cwd, scopes, environment key names and resource limits. An approval is valid
only while both match, the `policy_version` still holds, and `expires_at` has not passed. Before acting,
the executor reloads the payload artifact, recomputes both hashes, revalidates the scopes and versions,
and fails closed on any mismatch or missing correlation (D-012).

## 6. Persistence schema (first cut)

```sql
create table tasks (
  id uuid primary key,
  objective text not null,
  created_by text not null,
  state text not null,
  plan jsonb,
  parent_task_id uuid references tasks(id),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table runs (
  id uuid primary key,
  task_id uuid not null references tasks(id),
  agent_id text not null,
  runtime text not null,
  engine text not null,
  model text,
  routing_reason text,
  worktree text,
  attempt int not null default 1,
  state text not null,
  started_at timestamptz,
  ended_at timestamptz,
  credits numeric(12,4) default 0,
  cost_usd numeric(12,4) default 0,
  demo boolean not null default false,
  error text
);

create table run_steps (
  id bigserial primary key,
  run_id uuid not null references runs(id),
  seq int not null,
  name text not null,              -- "Load persona", "Write draft", "Run tests"
  state text not null,
  detail text,
  started_at timestamptz not null default now(),
  ended_at timestamptz
);

create table outbox (
  id bigserial primary key,
  event_id bigint not null unique references events(id),  -- one delivery row per event, enforced
  status text not null default 'pending',   -- pending | leased | done | dead
  attempt_count int not null default 0,
  available_at timestamptz not null default now(),
  lease_owner text,
  lease_expires_at timestamptz,
  last_error text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index on outbox (status, available_at);

create table artifacts (
  id uuid primary key,
  run_id uuid not null references runs(id),
  kind text not null,              -- markdown | json | image | patch | log
  path text not null,
  sha256 text not null,
  bytes bigint not null,
  created_at timestamptz not null default now()
);

create table knowledge_sources (   -- read-through index over existing stores
  id uuid primary key,
  kind text not null,              -- claude-mem | session | video-library | repo-doc | prompt
  locator text not null,           -- file path, db row, or library slug
  title text,
  indexed_at timestamptz,
  commit_sha text,
  metadata jsonb
);

create table conversation_index (  -- searchable pointer, not a copy
  id bigserial primary key,
  source_id uuid references knowledge_sources(id),
  ts timestamptz,
  text text not null,
  tsv tsvector generated always as (to_tsvector('english', text)) stored
);
```

Deliberately absent: a second copy of session transcripts, a vector store, a workflow engine
definition language. Those are Phase 3 questions and each needs evidence before it earns a table.

## 7. API surface (first slice)

```
POST   /api/tasks                 {objective}                      -> task + plan draft
GET    /api/tasks/:id                                              -> task, runs, events
POST   /api/tasks/:id/approve-plan                                 -> starts the plan
POST   /api/runs                   {task_id, agent_id, runtime}    -> run
GET    /api/runs/:id/events?after=seq   (SSE)                       -> event stream
POST   /api/runs/:id/cancel
GET    /api/approvals?state=pending
POST   /api/approvals/:id          {decision, note}
GET    /api/agents                                                 -> registry (read-through)
GET    /api/health/runtimes                                        -> per-runtime, per-provider health
```

No endpoint mutates a definition in `dotfiles`; changes go through that repo's own scripts.

## 8. Explicit non-goals for Phase 1

- No workflow DSL, no visual builder.
- No multi-user tenancy.
- No mobile client.
- No provider-level token accounting beyond what a runtime reports; unknown cost is stored as
  `null`, never invented.
- No re-implementation of worktrees, skills, memory or MCP: those are reused as installed.
