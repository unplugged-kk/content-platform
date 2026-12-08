# T3 Code spike - read-only evidence (D-009)

Recorded 2026-11-29 by the coding agent, answering round 001 proposal 001. Everything below was
produced by read-only commands on this machine. **No workflow was started, no Labs flag was toggled,
no file under `~/.t3` was modified, and no user content was dumped.** Where a question needs an
isolated run, this document says so instead of guessing.

Version: `t3 v0.1.13`, binary `/Users/kishore/.local/bin/t3`. Server: `T3 Code` PID 28239 listening on
`127.0.0.1:3773` (IPv4). Data directory: `~/.t3` = 999 MB. State store:
`~/.t3/userdata/statev2.sqlite`.

Workflows are off: `t3 workflow list` -> "Workflows are off on this server. Turn them on in its
Settings -> Labs -> Workflows, or without a desktop, set `workflowsEnabled: true` in
`userdata/settings.json` in its T3 home (`~/.t3` by default)."

## Q1 - Durability, step history, and isolation (PARTIAL: structure inspected, behaviour requires a run)

Evidence that the structure supports it:

```sql
-- sqlite3 -readonly ~/.t3/userdata/statev2.sqlite "PRAGMA table_info('orchestration_v2_events')"
sequence | event_id | command_id | thread_id | run_id | node_id | provider | raw_event_id
event_type | occurred_at | payload_json | driver | provider_instance_id
-- indexes include:
orchestration_v2_events_run_sequence_idx
orchestration_v2_events_thread_sequence_idx
orchestration_v2_events_command_idx
sqlite_autoindex_orchestration_v2_events_1   (unique)
```

A per-run monotonic `sequence`, an immutable `event_id`, a `run_id` and a `node_id` (step), plus
`payload_json` and `occurred_at`: that is a durable ordered event log with step attribution.

Isolation is supported and was previously unknown:

```
t3 workflow start --help
  --base-dir string   Explicit T3 Code data directory; runtime state is stored under userdata
                      (equivalent to T3CODE_HOME).
  --key string        Required. Names this run: starting again with the same key is the same run,
                      not a second one.
```

`--base-dir` / `T3CODE_HOME` means the restart test can run against a throwaway profile without
touching Kishore's live `~/.t3`. `--key` is a run-level idempotency key, which matches the proposed
`orchestration_command_receipts` model.

**Not demonstrated:** that a run and its ordered step history are re-queryable after a server restart.
That requires enabling Labs in an isolated profile and starting one no-op workflow: **needs owner
approval**, see the request in `../chatgpt/INBOX.md`.

## Q2 - Provider coverage (NOT DEMONSTRATED)

`t3 serve --help` and `t3 thread --help` describe sessions over "provider sessions" and a
`--mode web|desktop` server, but nothing read-only enumerates supported provider adapters. The audit
already established that this machine has 7 headless CLIs; whether T3 can drive any of them is
unproven. **Requires an isolated profile and one harmless structured-output probe per candidate
runtime** (`pi`, `claude`, `codex`, `opencode`, `commandcode`, `cursor`, `gemini`), recording binary,
invocation, model, exit code and output format. Needs owner approval, and costs a few provider calls.

## Q3 - Questions and approvals (PARTIAL: shape yes, payload no)

```
-- t3 workflow --help
questions   List the questions runs are waiting on a person to answer.
signal      Wake a waiting run, or answer its question.
withdraw    End a run's open question unanswered. The run goes on as if the question timed out.

-- PRAGMA table_info('layout_command_approvals')
project_id | kind | command_hash | approved_at
-- PRAGMA foreign_key_list('layout_command_approvals')  -> empty
```

So: T3 has a first-class "a run is waiting on a person" object with answer, withdraw and timeout
semantics, which is the shape our approval model needs. Approvals are **bound to a `command_hash`**,
which is the integrity property D-005 requires.

But the table stores only `project_id`, `kind`, `command_hash`, `approved_at`: **no payload column and
no foreign key to a run**. Consequences for the design:

- T3 can enforce "this exact command was approved" (hash binding) but it is not the store of record for
  the artefact the human saw.
- Kishore Agent OS therefore still owns the approval payload artefact and its own approval row, with
  T3's `command_hash` as the cross-check. That is an addition, not a substitute.

**Not demonstrated:** that changing a payload invalidates an approval at execution time. Requires the
isolated run.

## Q4 - API and authentication (YES, with a caveat on documentation)

```
-- t3 --help
serve        Run T3 Code in this terminal, with no browser.
pair         Mint a pairing token for a running T3 Code server and print it as a QR code.
auth         Manage the local auth control plane for headless deployments.
workflow     Start, inspect and steer durable workflow runs on the running server.
hooks        List the URL paths that start runs. Each holds its hook's secret; add the server's origin.

-- t3 serve --help
--port integer    Port for the HTTP/WebSocket server.
--host string     Host/interface to bind.
--base-dir string Explicit T3 Code data directory (equivalent to T3CODE_HOME).
--bootstrap-fd integer  Read one-time bootstrap secrets from the given file descriptor.
```

There is a real transport (HTTP + WebSocket), a real auth mechanism (pairing tokens, "local auth
control plane for headless deployments"), and inbound webhook endpoints with per-hook secrets. What is
missing is a **versioned, published API contract**: no route reference was found read-only. Treat this
as "documented CLI + documented auth, undocumented HTTP surface" until an API reference is located.

## Q5 - Storage, retention, licensing (PARTIAL)

`~/.t3` is 999 MB for a beta desktop app; `userdata/statev2.sqlite` holds events, threads, messages,
approvals and auth sessions in one SQLite file. No retention, compaction or export command was found in
the subcommand list; `t3 doctor` "inspect[s] this T3 Code data directory and repair it" and
`t3 store` manages persisted workflow state between runs, but neither is documented as an export path.
License/EULA terms were not read (nothing was found at a documented path read-only).
**Not demonstrated:** exportability, retention configuration, license acceptability.

## Q6 - Definition loading from dotfiles (NOT DEMONSTRATED)

No read-only command exposes where workflow or thread definitions are read from. `--base-dir` implies
definitions live under the data directory, which would mean a T3-owned copy rather than a read-through
of `dotfiles/agents` and `~/.pi/agent/subagent-manager/agents`. If that holds, T3 fails Q6 unless it
supports a generated read-only projection. **Requires inspection of the isolated profile's directory
layout**, which is a read of a throwaway directory, not of user data.

## Incidental findings worth keeping

1. `t3 policy` - "Inspect the administrator's managed policy." T3 already has a policy surface, which
   is directly relevant to W-04 (deny-first approval policy, round 001 proposal 003).
2. `orchestration_v2_effect_outbox` is a complete leasing outbox: `effect_id`, `command_id`,
   `effect_type`, `payload_json`, `status`, `attempt_count`, `available_at`, `lease_owner`,
   `lease_expires_at`. That is the same design as `contracts.md` section 4, including the part our
   contract did not specify (leasing).
3. `orchestration_command_receipts`: `command_id`, `aggregate_kind`, `aggregate_id`, `accepted_at`,
   `result_sequence`, `status`, `error`, `command_type`. Command -> resulting event sequence, which is
   exactly the idempotency record a UI needs to avoid duplicate submits.
4. `t3 workflow hooks` - workflows can be started from URL paths holding per-hook secrets. That is a
   scheduler and webhook ingress in one, relevant to Phase 6.

## Verdict, and why it is still open

Read-only evidence answers Q4 (yes, with an undocumented HTTP surface) and partially answers Q1, Q3 and
Q5. Q2 and Q6 are unanswered, and Q1/Q3/Q5 need a restart test and a payload-tamper test.

Per proposal 001's decision rule, a partial pass is not a pass. **D-009 stays open.** The next action is
one isolated-profile run under `--base-dir /tmp/t3-spike`, approved by Kishore, which would close Q1,
Q2, Q3 and Q6 in one sitting.
