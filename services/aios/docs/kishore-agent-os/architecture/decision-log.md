# Decision log

Format: context, decision, alternatives rejected, consequence, revisit trigger. Append-only.

## D-001 - Build a new project, keep `dotfiles` authoritative

**Context.** `dotfiles` already owns agent, skill, MCP and pstack definitions, and its own docs say it
is "not a scheduler, a task store, or a worker supervisor" (`dotfiles/docs/agent-os/README.md:40-42`).

**Decision.** The control plane lives in `/Users/kishore/git/aios` and reads `dotfiles` as a source of
truth. It stores runtime state only; definition changes go through the dotfiles scripts.

**Rejected.** (a) Add services inside `dotfiles` - would break its hermetic `make check` and its stated
boundary. (b) Fork the definitions into a new database - two sources of truth for the same agents.

**Consequence.** Registry ingestion needs a commit pin so a run can name the definition revision it used.

**Revisit.** If a definition genuinely needs runtime fields (cost, health), add them as a separate
control-plane table keyed by agent id, still never editing the repo.

## D-002 - Go for the control plane, Next.js for the UI

**Context.** Go 1.26.10 and Node 24 are installed. No existing service in this ecosystem needs reusing;
the only running agent-adjacent daemons are `herdr` and `no-mistakes`, both single-purpose.

**Decision.** Go HTTP service + Postgres, Next.js/TypeScript UI, REST + SSE between them.

**Rejected.** (a) A single Next.js app with route handlers - cheapest, but the brief asks for a runtime-
independent control plane and the process supervision, event fan-out and cancellation logic would sit
inside a framework's request lifecycle. (b) Python - the installed interpreters are 3.11/3.12/3.13/3.14
with no project scaffold, and no advantage over Go here.

**Consequence.** Two deployables, one compose file, one migration tool.

## D-003 - Postgres with a transactional outbox; no Kafka, no Temporal, no Redis first

**Context.** Zero event volume today; no workflow history to migrate; Redis is installed but unused by
anything in the agent layer (`audit/automation-inventory.md`).

**Decision.** Postgres for state and events, outbox publisher for delivery, SSE for the UI.

**Rejected.** Kafka (no stream), Temporal (no existing workflows; would add a server), Redis (nothing to
cache that Postgres cannot serve for one user).

**Consequence.** Event delivery is at-least-once; consumers must be idempotent on `(run_id, seq)`.

**Revisit.** If scheduled jobs exceed what one Postgres-backed worker can do, or if event replay needs
independent retention, revisit Redis/Temporal with measured numbers.

## D-004 - Provider health is data, and model choice has fallbacks

**Context.** On 2026-11-29, anthropic OAuth was expired, google's API key returned 401, opencode keys
were expired, openai/xai were past expiry, and commandcode refused `gpt-6.1-terra` with
`403 MODEL_NOT_IN_PLAN` while accepting deepseek models (`audit/integration-gaps.md` section 2).

**Decision.** Each runtime reports `provider -> state + usable models` from a real request; agents
declare ordered model preferences; the router records why it chose.

**Rejected.** A static provider config validated only by presence of a key file - exactly what failed.

**Consequence.** Health checks cost money if they are real generations; they must use the cheapest
valid call (a one-token prompt) and be cached with a TTL.

## D-005 - Approvals carry the payload and its hash

**Context.** Unattended shell is the default posture in every runtime here, `~/git` is trusted
repo-wide, and there is no approval record anywhere (`audit/security-audit.md` S-01, S-02, S-05).

**Decision.** An approval stores the exact outbound payload (or diff) plus `payload_hash`; the executor
verifies the hash before acting.

**Rejected.** Approving an intent ("send the email") - the payload can change between approval and send.

**Consequence.** Payloads must be materialised as artifacts, which also gives the audit trail for free.

## D-006 - Reuse `treehouse` for isolation, do not build a worktree manager

**Context.** `treehouse` 3.1.8 is installed with a pool of 16 pre-warmed worktrees
(`dotfiles/home/.config/treehouse/config.toml`).

**Decision.** A run's `Cwd` is always a treehouse worktree; the control plane records which tree.

**Rejected.** `git worktree add` inside the control plane - duplicates a working tool.

## D-007 - Extend `skills/video-knowledge`; do not adopt the upstream video skill

**Context.** The local implementation has a schema contract, hierarchical extraction, resumability,
PDF output and 36 passing tests; the upstream `bradautomates/claude-video` was assessed on
2026-11-29 (`audit/video-ingestion-assessment.md`).

**Decision.** Added to the local skill: explicit `fps` sampling (`sample_video_at_fps`), a
`frame-manifest.json` with ffmpeg `showinfo` PTS plus nearest source-frame PTS mapping, contact sheets
with a sheet manifest, `--fps`/`--contact-sheets` CLI flags, and 3 regression tests. The upstream skill
is not installed; only its scene-detection idea is worth porting.

**Rejected.** Installing a second video pipeline; replacing the existing one (it would lose the
existing tests and contract).

**Consequence.** The legacy budget sampler still defaults to a 12-frame budget with a 5 s floor, so
existing users see no change. Its `is_key_change=True` is hard-coded and its "perceptual
deduplication" docstring overstates what it does - documented, not silently fixed, because changing
it would change existing output.

## D-008 - Do not build a 3D office view

**Context.** The analysed product has a 3D "Bot City" (`agents-discovered.md` section 4). It looks
great and hides state.

**Decision.** Mission Control ships tables, queues and a "waiting on you" counter first. A 3D view, if
ever built, reads the same run events.

**Rejected.** Copying the delight surface before the operating surface exists.

## D-009 - Evaluate T3 Code as the durable workflow engine before writing a Go control plane

**Context.** Post-audit finding: `t3` v0.1.13 is installed (`~/.local/bin/t3`, plus the T3 Code (Beta)
desktop app) and **running right now** on `127.0.0.1:3773`, with a 999 MB data directory and a state
store at `~/.t3/userdata/statev2.sqlite` (27 MB). Its own CLI exposes:

- `t3 workflow start|list|show|resume|cancel|signal|withdraw|questions|hooks|store` - "durable workflow
  runs", pause/wait for a human answer, resume a failed step, cancel, webhook entry points, persistent
  store between runs;
- `t3 thread start|send|show|list` - conversational sessions over provider CLIs;
- `t3 project add|remove|rename`, `t3 pair`, `t3 auth`, `t3 environment`, `t3 browser`, `t3 up`
  (remote access via Tailscale), `t3 serve`.

Its schema already contains `orchestration_v2_events`, `orchestration_v2_effect_outbox`,
`orchestration_command_receipts`, `layout_command_approvals`, `auth_sessions`, and an FTS message
search - i.e. events + transactional outbox + idempotency receipts + approvals, which is the same
shape proposed in `contracts.md` sections 4-5. Settings carry `providerModelPreferences`,
`defaultModelSelection` and `fallbackModelSelection`.

Workflows are currently **off** (`t3 workflow list` -> "Workflows are off on this server", a Labs
flag: `workflowsEnabled` in `userdata/settings.json`). The dotfiles repo already declares the intent:
`scripts/install-t3.sh:4-7` calls T3 "the control plane for the agent CLIs this repo already installs".

**Decision (provisional).** Do not start the Go service until a timeboxed T3 spike answers the
questions below. If the spike passes, the plan changes to: T3 owns durable runs, questions and
events; Kishore Agent OS becomes (a) a registry + knowledge/UI layer over `dotfiles` and this
project's stores, and (b) a thin adapter that submits runs to T3's API. If the spike fails on
durability, provider coverage or data ownership, Phase 2 proceeds as written.

**Spike questions (each answerable without mutating user data):**

1. Does `workflowsEnabled: true` provide durable runs that survive a server restart, with step-level
   history and a queryable event stream? (Read the schema and run one throwaway workflow.)
2. Can it launch this machine's real providers - `pi`, `claude --print`, `codex exec` - or only its
   own provider set? Which of the audit's 7 runtimes does it actually drive here?
3. Are questions/approvals a first-class record with the payload attached, or only a UI pause?
4. Is there a documented HTTP/WebSocket API with an auth model we can call from a web app, or is the
   CLI the only surface? (`t3 pair`, `t3 auth`, the 127.0.0.1:3773 server suggest yes.)
5. Where does run history live and can we read it without a T3 license/deployment constraint? Is
   999 MB of `~/.t3` acceptable, and what is the retention policy?
6. Does it read agent definitions from our paths, or would it need the dotfiles registry duplicated?

**Rejected for now.** (a) Assuming T3 is good enough without the spike - it is a Beta app whose
workflow feature is behind a Labs flag. (b) Ignoring it - the brief explicitly allows an existing
foundation to replace the proposed Go/Next stack, and this is the only candidate that exists.

**Consequence.** `MASTER-PLAN.md` Phase 2 is gated on this spike. Nothing else in Phase 2 changes:
the domain model (task/run/step/approval/usage), the permission model and the evidence rules stay
valid either way, and they are the parts this project actually adds.

**Revisit trigger.** Spike outcome. If T3 passes, this project's own service shrinks to a registry +
knowledge API; if it fails, Phase 2 stands as written.

## D-009 sync round 001 - protocol accepted, read-only evidence recorded, verdict still open

**Accepted from ChatGPT:** proposal 001 (the evidence-gated spike protocol), including its decision rule
that a partial pass is not a pass and its prohibition on toggling Labs in the live `~/.t3` profile.

**Run this session (read-only):** `t3 --version`, `t3 --help`, `t3 workflow --help`,
`t3 workflow start --help`, `t3 workflow list`, `t3 serve --help`, `t3 policy --help`,
`lsof -nP -iTCP:3773`, `du -sh ~/.t3`, and `PRAGMA table_info` / `index_list` / `foreign_key_list` on
`orchestration_v2_events`, `orchestration_v2_effect_outbox`, `orchestration_command_receipts` and
`layout_command_approvals`. Full transcript and answers:
[`t3-spike-evidence.md`](t3-spike-evidence.md).

**What the read-only pass settled**

| Question | Answer |
|---|---|
| Q1 durability structure | yes in shape: per-run monotonic `sequence`, `run_id`, `node_id`, `payload_json`, `occurred_at`, `run_sequence` index; restart behaviour not demonstrated |
| Q1 isolation | yes: `--base-dir` / `T3CODE_HOME` runs against a throwaway profile, so the test never touches live data |
| Q2 provider coverage | not demonstrated |
| Q3 questions/approvals | yes in shape (`questions`, `signal`, `withdraw`, timeout), and approvals are `command_hash`-bound; the table stores no payload and has no FK to a run |
| Q4 API and auth | yes: HTTP + WebSocket server, pairing tokens, "local auth control plane for headless deployments"; no versioned published API reference found |
| Q5 storage/retention/licence | partial: 999 MB single SQLite store, no export or retention command found, licence not read |
| Q6 definitions from dotfiles | not demonstrated; `--base-dir` suggests a T3-owned copy |

**Consequence for the contracts.** T3 can hold the durable run, the ordered event log with entries we
can subscribe to, the outbox, the idempotency receipts and a hash-bound approval. It cannot hold the
approval *payload*. So even on a pass, Kishore Agent OS keeps: the approval payload artefact and its own
approval row (cross-checked against `command_hash`), the registry read-through, the knowledge index, the
cost ledger and the UI.

**Still open, needs owner approval:** one isolated-profile run under `--base-dir /tmp/t3-spike`, which
would close Q1 (restart), Q2 (provider coverage), Q3 (payload tamper) and Q6 (definition loading).
Nothing was enabled or started in the live profile.

## D-010 - Phase 2 slice uses a fake runtime for lifecycle and `pi` as the first real adapter

**Context.** Round 001 proposal 002; the audit's finding that 4 of 9 providers failed inside one session
(D-004); `pi -p` is the one adapter verified working.

**Decision.** If D-009 fails, Phase 2 is built exactly as proposal 002 states: tables `tasks`, `runs`,
`run_steps`, `events`, `approvals`, `artifacts`, `outbox`; `pi` is the single production adapter; every
lifecycle path is tested against a deterministic fake runtime; a real `pi -p` smoke test runs only when
the provider health probe reports ready. API, migrations, task creation, plan persistence and event
replay must work with **no** provider credentials present.

**Rejected.** (a) Making the service start depend on a provider probe - the audit proves that fails.
(b) Two adapters in the first slice - doubles the contract surface before the state machine is proven.
(c) Copying credentials into Postgres - rejected in proposal 002 and by `security-audit.md`.

**Consequence.** `contracts.md` section 6 gains an explicit `outbox` table; approvals gain a
`canonicalization_version` column.

**Revisit trigger.** D-009 passes with an acceptable API and payload story.

## D-011 - Approvals are deny-first, policy-versioned, and bound to a canonical action envelope

**Context.** Round 001 proposal 003; `security-audit.md` S-02 shows the current machine's only guard is
literal prefix matching, which `rm -fr` walks past.

**Decision.** Adopt proposal 003's evaluation order: hard deny, then require-approval, then allow, then
default deny. Rules are declarative and versioned with the run, carry `id`, `version`, `action_class`,
`effect`, resolved executable identity, structured argument constraints (never a string prefix),
working-directory and write scope, network destination constraints, resource ceilings, required approval
kind and rationale. Shell interpreters are denied outright in the first slice unless the command is
converted into a structured action. Approvals bind a canonical action envelope
`{policy_version, executable_identity, argv, cwd, write_scope, network_scope, env_key_names,
payload_artifact_sha256, resource_limits}`, hashed with a pinned canonicalisation version and re-checked
immediately before execution.

**Rejected.** Making a general-purpose shell parser the security boundary.

**Consequence.** `contracts.md` section 5 is replaced by this model; the policy decision and approval
are appended to the audit log with run id, rule id, policy version, reason and artefact hash. T3's own
`t3 policy` surface is noted as a possible source of enforcement later, not as the record of truth.

**Revisit trigger.** A shell-free execution model lands, or T3's policy surface proves strictly stronger.

## D-012 - T3 is never the approval authority; the executor gate is ours

**Context.** Round 002 proposal 001, answering the payload gap opened in sync 1: `layout_command_approvals`
stores only `project_id | kind | command_hash | approved_at`, with no payload column and no FK to a run.

**Decision.** Kishore Agent OS owns the immutable payload artefact, its own approval row, the canonical
action envelope and the pre-execution gate. A T3 `command_hash` is a secondary correlation check, never
the record of what the human saw, and a T3 "approved" state alone must never authorise an irreversible
side effect. Before acting, the executor reloads the payload artefact, recomputes `payload_hash` and
`action_hash`, verifies `policy_version`, `canonicalization_version` and the target scopes, cross-checks
the T3 correlation if present, and fails closed on any mismatch, missing correlation or expired approval.
If T3 can execute an irreversible action without passing that gate, the action class is disabled in T3 or
T3 is disqualified for it.

**Rejected.** Treating T3 as the approval system of record; treating `command_hash` as equivalent to a
payload hash; letting an approval outlive its run or policy version (`expires_at` exists for this).

**Consequence.** `contracts.md` section 5 carries `payload_hash` and `action_hash` separately, plus
`policy_version`, `rule_id`, `decision_reason`, `external_correlation` and `expires_at`; section 5's class
table now allows nothing by default, and shell interpreters are hard-denied in the first slice.

**Revisit trigger.** T3 gains a tested, documented contract that immutably references the exact
human-visible payload, binds it to run and action identity, and enforces it immediately before execution.

## D-013 - A dotfiles-to-T3 definition projection is acceptable only as a disposable, commit-pinned build artefact

**Context.** Round 002 proposal 002, answering Q6 of the T3 spike: `--base-dir` implies T3 reads
definitions from its own data directory, which would be a second copy of what `dotfiles` owns (D-001).

**Decision.** A generated projection is not a second source of truth **if and only if** all of these hold:
generated from a specific `dotfiles` commit SHA; every projected record keeps source path, commit SHA and
content digest; one-way only (T3 edits never flow back, T3-side edits are discarded); regenerated
atomically so a failed generation leaves the previous complete projection intact; no hand-maintained or
T3-only definitions for managed agents, skills, MCP or prompts; every run records the projection revision
it used; and a test shows T3 consumes it without mutating it and that regeneration is deterministic.

**Rejected.** Editing definitions in T3; a projection without a commit pin; treating "T3 reads from its
own directory" as automatic proof of failure.

**Consequence.** The registry becomes a generated artefact with provenance fields, not a database of
records the agent maintains. If T3 requires hand-maintained definitions or mutates the only authoritative
copy, Q6 fails and the projection path is abandoned.

**Revisit trigger.** The projection test fails, or T3 accepts external definition paths directly.

## D-009 closed - verdict: NO-GO for the control-plane role

**Run.** The owner approved an isolated spike with a 7-call provider budget. A separate server was
started on `127.0.0.1:3799` with `--base-dir /tmp/t3-spike`; Labs workflows were enabled **in that
profile only**; the live profile was fingerprinted before and after and is byte-identical (27,630 files,
same database size and mtime, same settings hash, Labs still off). Full record:
[`t3-spike-run.md`](t3-spike-run.md).

**What passed.** Q4 (API and auth): HTTP + WebSocket server, the web UI served from the same origin,
pairing tokens, bearer sessions, device approval. Q3 for workflow questions: `workflow_waits` keeps
`request_json`, `schema_json` and a `deadline`, so a human wait does hold its payload and its answer
schema. Q1 structure: `workflow_runs` carries `idempotency_key`, `status`, `pauses`, `result_json`;
`workflow_steps` carries `attempts`, `kind`, `thread_id`.

**What failed, decisively.**

1. **Q2, fleet coverage.** `t3 thread start --provider/--model` binds to provider instances T3 itself
   manages and signs into; the only providers named in the help are Codex and Claude. There is no
   surface for `pi`, `opencode`, `cursor`, `commandcode` or `gemini`. Wrapping this machine's seven
   headless CLIs is the reason the project exists.
2. **Q6, definitions.** A running server states: "Add a file to the workflows folder of its T3 home."
   Definitions are T3-owned files in T3's own undocumented format; a naive `workflows/noop.workflow.js`
   is silently ignored. A projection could only emit T3-format files into T3's private home, and that
   format is unobtainable from the CLI.

Q1's restart test and Q3's tamper test could not be run, because both require a workflow definition in
that undocumented format. Per round 001's rule, an unanswered decisive question is not a pass.

**Decision.** T3 is not the foundation, not the run engine and not the approval authority (D-012). Phase
2 proceeds as D-010: Go service, Postgres schema from `contracts.md` section 6, `pi` as the first real
adapter, a deterministic fake runtime for every lifecycle path, zero provider credentials in the startup
path.

**What T3 remains for.** An optional session/run-history surface for Claude and Codex only, at Phase 5
at the earliest, never owning approvals and never the record of what a human approved.

**Cost.** 0 of 7 approved provider calls used (Q2 was answerable from the CLI surface without signing a
profile into providers). 6.8 MB of isolated disk, removed. No live configuration changed.

**Revisit trigger.** T3 publishes the workflow file format and a documented provider-plugin surface that
can wrap an arbitrary CLI. Until then, this is closed.

## D-014 - The control plane owns the run engine; provider coverage is a first-class requirement

**Context.** D-009's verdict (Q2 above): no existing tool on this machine can drive all seven runtimes,
and the one that has durable runs drives only two.

**Decision.** The Go control plane implements runs, steps, waits, events and approvals itself
(`contracts.md` sections 3-6) and treats runtime coverage as a product requirement with a health probe per
runtime and provider (`contracts.md` section 1). No component may be adopted later unless it covers at
least the runtimes the adapter layer already covers, or replaces it outright.

**Rejected.** Re-testing T3 as a foundation; adding a second durable-run engine beside ours.

**Consequence.** Phase 2 has no dependency on any Beta product's storage or format. The adapter surface
is ours, which is what makes "7 runtimes, one contract" possible at all.

**Revisit trigger.** A durable-run product appears that exposes a documented provider-plugin interface
and a versioned API.

## D-015 - Any future replacement run engine must pass seven gates, and migration must be rehearsed

**Context.** Round 003 accepted D-009's NO-GO and observed that schema shape plus a working HTTP server
provably do not demonstrate restart durability, approval enforcement or definition ownership
(`t3-spike-run.md`). A future product may publish a provider-plugin surface; that alone is not evidence.

**Decision.** An external durable-run engine is treated as a replaceable implementation dependency,
never as the owner of agent definitions or of approval authority. Adoption is a go/no-go review against
all seven gates, each with a test report:

1. **Fleet parity** - a documented adapter contract that can launch, stream, cancel and report health for
   every runtime the registry requires, proven by one harmless structured-output integration test per
   runtime. Help text and a provider-name list do not count.
2. **Stable control API** - versioned contract for task/run lifecycle, event replay, cancellation, waits,
   auth and errors, with a documented compatibility policy and an authenticated client path.
3. **Durability and semantics** - tested restart recovery of active and waiting runs, monotonic replay,
   idempotent submission, cancellation and retry behaviour, with guaranteed versus best-effort stated.
4. **Approval interposition** - a pre-side-effect gate that cannot be bypassed for publish, spend,
   deploy or infrastructure; Kishore Agent OS keeps the payload artefact, payload hash, canonical action
   envelope and hash, policy version and the final executor decision (D-005, D-012). A provider UI or a
   hash-only row is not sufficient.
5. **Definition ownership** - a documented read-only interface or a deterministic projection from the
   pinned `dotfiles` commit; no hand-maintained second registry and no writeback (D-013).
6. **Migration and rollback** - export/import of tasks, run metadata, events, artifacts and pending
   approvals; a defined drain, resume or explicit fail for in-flight runs; preserved idempotency keys and
   event identity; and a rollback rehearsal with no duplicated side effects.
7. **Operational and legal fit** - retention, backup/restore, export, licensing, local deployment,
   resource footprint and a supported upgrade path.

**Rejected.** Adopting on API availability alone; migrating only new runs while stranding in-flight ones;
treating a provider-plugin list as proof of operation; delegating approval or definition authority.

**Consequence.** D-014 stays the default. A candidate may still be integrated as an optional UI or
provider-specific session tool without replacing the run engine - which is exactly T3's remaining role.

**Revisit trigger.** A candidate publishes a versioned API and provider contract, demonstrates every
required runtime, passes restart/approval/definition tests, and completes an in-flight migration plus
rollback with no lost or duplicated side effects.
