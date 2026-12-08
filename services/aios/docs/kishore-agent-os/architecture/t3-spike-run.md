# T3 Code isolated spike - the run, and the verdict

Executed 2026-11-29 with the owner's explicit approval ("run the isolated spike, budget 7 calls").
This document is the second half of [`t3-spike-evidence.md`](t3-spike-evidence.md): that file holds the
read-only inspection, this one holds what happened when a real isolated server was started.

## Isolation, and proof that nothing live was touched

```bash
mkdir -p /tmp/t3-spike
t3 serve --base-dir /tmp/t3-spike --host 127.0.0.1 --port 3799     # separate profile, separate port
printf '{"workflowsEnabled": true}' > /tmp/t3-spike/userdata/settings.json
```

Live profile fingerprint, before and after:

| Measure | Before | After |
|---|---|---|
| files under `~/.t3` | 27,630 | 27,630 |
| `userdata/statev2.sqlite` size / mtime | 28,499,968 B, Nov 29 19:40 | identical |
| `userdata/settings.json` sha256 (first 16) | `f77f8d8c43c519cb` | identical |
| `t3 workflow list` (live profile) | "Workflows are off on this server" | identical |

The isolated server ran as PID 11323 on `127.0.0.1:3799`, with its own tree at `/tmp/t3-spike`
(`userdata/statev2.sqlite`, `secrets/`, `logs/`, `worktrees/`, `usage-host-id` - 6.8 MB). It was
stopped, the port confirmed free, and the directory removed. The live app (PID 28239 on `127.0.0.1:3773`)
was never restarted, never reconfigured, and its Labs flag is still off.

## What the fresh isolated profile proved (Q1 structure, Q3, Q4)

New tables appeared the moment workflows were enabled, read with `PRAGMA table_info`:

```sql
workflow_runs      run_id | workflow | version | engine_tag | idempotency_key | title | status
                   detail | result_json | pauses | started_at | updated_at | ended_at | input_json
workflow_steps     run_id | name | kind | status | attempts | detail | thread_id | started_at
workflow_waits     run_id | name | workflow | token | key | schema_json | request_json | deadline
workflow_signals   signal_id | kept_until
workflow_hooks | workflow_triggers | workflow_store | workflow_marks | workflow_mail
workflow_pool_places | workflow_run_references | orchestration_v2_thread_launch_workflows
```

Three findings that change the earlier read-only picture:

1. **A run is exactly our shape**: workflow name + version + engine tag + `idempotency_key` + status +
   `result_json` + a `pauses` counter + timestamps + `input_json`. Steps carry `attempts`, `kind`,
   `thread_id` and `detail`.
2. **A human wait keeps its payload**: `workflow_waits` stores `request_json`, `schema_json`, `token`
   and `deadline`. My sync-1 note said T3 keeps no payload - that was true for
   `layout_command_approvals` (hash only) but **false for workflow questions**, which do keep the
   request and validate the answer against a schema. Corrected.
3. **Auth is bearer sessions over HTTP/WebSocket**: `t3 auth` exposes `pairing` (one-time client pairing
   tokens), `session` (bearer sessions) and `connect-device`. The server served the web UI at
   `http://127.0.0.1:3799/` -> HTTP 200, so the UI is a client of the same API, not a separate app.

## What could not be run, and why (Q1 restart, Q3 tamper)

`t3 workflow start spike-noop --key spike-1 --input '{}'` on the isolated server returned:

```
This server defines no workflows yet. Add a file to the workflows folder of its T3 home.
```

So workflows are **files** inside the T3 home, not rows created by the CLI. A naive
`workflows/noop.workflow.js` containing `export default {};` was silently ignored - no error, no
registration - and the same message returned. The file format is not documented in `t3 --help`, the
`workflow` subcommand help, or the served web bundle.

Consequence: **an actual run, and therefore the restart test and the payload-tamper test, requires a
workflow file in T3's format**, which only the desktop app (or its unpublished docs) can author. The
spike stopped there rather than reverse-engineering a Beta format by trial and error inside an isolated
profile - that would have produced evidence about my guesses, not about T3.

## Q2 - provider coverage: this is the decisive finding

`t3 thread start --help` is the only surface that selects a model:

```
t3 thread start <project> <message>
  --provider string   Provider instance id. Pass with --model.
  --model string      Model slug. Defaults to the project's default model.
  --option string     Model option as id=value (Codex: reasoningEffort=high; Claude: effort=high).
```

There is no `pi`, `opencode`, `cursor`, `commandcode`, `gemini`, `aider` or arbitrary-CLI surface: a
provider is a **provider instance T3 itself manages and signs into**, and the only two named in the
help are Codex and Claude. Probes would have required signing the isolated profile into providers - a
credentials decision of its own - so **0 of the 7 approved provider calls were used**. The budget
remains unspent; Q2 was answerable from the CLI surface alone.

## Q6 - definitions: T3 owns them, in its own format, in its own home

Direct quote, twice, from a running server: "Add a file to the workflows folder of its T3 home." There
is no flag to point T3 at an external definitions directory and no documented file format. A projection
from `dotfiles` would therefore have to emit T3-format files into T3's own home. D-013's conditions
(commit pin, provenance, one-way, atomic regeneration, determinism test) can still be satisfied, but the
mechanism is "generate files in T3's private format", and that format is currently unobtainable from the
CLI. Q6 is therefore **not satisfied as designed**.

## Verdict: NO-GO for the control-plane role (D-009 closed)

Applying round 001's rule - a partial pass is not a pass, and the decisive question must be answered
without guessing:

| Question | Result |
|---|---|
| Q1 durability | structure confirmed on a live server; restart behaviour **not demonstrated**, blocked on the undocumented workflow format |
| Q2 fleet coverage | **fails**: T3 drives its own Claude/Codex provider instances, not this machine's 7 headless CLIs |
| Q3 questions/approvals | passes for workflow questions (request_json + schema_json + deadline); layout approvals carry only `command_hash` (D-012 stands) |
| Q4 API and auth | **passes**: HTTP + WebSocket server, web UI served from it, pairing tokens, bearer sessions, device approval |
| Q5 storage/retention/licence | partial: SQLite in the T3 home, 999 MB live / 6.8 MB fresh, no export or retention command found, licence not read |
| Q6 definitions | **fails** as designed: definitions are T3-owned files in T3's own format inside its own home |

Two of six fail in ways that cannot be repaired from outside the product. Wrapping the fleet is the
whole reason this project exists, so **T3 cannot be the foundation**. Phase 2 proceeds exactly as D-010
says: Go service, Postgres, `pi` as the first real adapter, a deterministic fake for every lifecycle path.

What T3 remains good for: a session/run history UI for Claude and Codex only, if that ever becomes
interesting. That is an optional integration at Phase 5, not a dependency, and it must never own
approvals (D-012).

## Costs and side effects

| Item | Value |
|---|---|
| provider calls used | 0 of 7 approved |
| isolated disk used | 6.8 MB, removed after the run |
| live `~/.t3` changes | none (fingerprint identical) |
| live Labs flag | still off |
| processes left behind | none; port 3799 free, PID 11323 stopped |
| user data read | schemas only; no session, message or credential content |
