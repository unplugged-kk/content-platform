# Proposal 001 - D-009 T3 spike protocol

## Question

What evidence is sufficient to decide whether T3 Code can own durable execution, or whether Kishore Agent OS must build its own Phase 2 engine?

## Evidence

- T3 v0.1.13 is reported installed and listening at 127.0.0.1:3773; its state database is reported at ~/.t3/userdata/statev2.sqlite (HANDOFF.md section 5; architecture/decision-log.md D-009).
- The CLI exposes workflow and thread commands, but workflow execution is currently disabled by a Labs setting (decision-log.md D-009).
- The database is reported to contain orchestration_v2_events, orchestration_v2_effect_outbox, orchestration_command_receipts and layout_command_approvals (decision-log.md D-009).
- The audit explicitly says the T3 behavior, provider coverage, API and definition loading remain unverified (audit/application-inventory.md sections 5 and 7).

## Recommendation

Do not decide "T3 passes" from table names, UI affordances or CLI help. Run a bounded, read-only inspection first, then a separately approved isolated execution test. Keep D-009 open until runtime evidence exists.

Run these read-only commands on Kishore's machine and attach complete output with secrets and personal payloads redacted:

```sh
command -v t3
t3 --version
t3 --help
t3 workflow --help
t3 workflow list
t3 workflow start --help
t3 workflow show --help
t3 thread --help
t3 thread start --help
t3 serve --help
lsof -nP -iTCP:3773 -sTCP:LISTEN
du -sh "$HOME/.t3"
sqlite3 -readonly "$HOME/.t3/userdata/statev2.sqlite" \
  "PRAGMA query_only=ON; SELECT name, sql FROM sqlite_master WHERE type='table' AND name IN ('orchestration_v2_events','orchestration_v2_effect_outbox','orchestration_command_receipts','layout_command_approvals') ORDER BY name;"
sqlite3 -readonly "$HOME/.t3/userdata/statev2.sqlite" \
  "PRAGMA query_only=ON; PRAGMA table_info('orchestration_v2_events'); PRAGMA table_info('orchestration_v2_effect_outbox'); PRAGMA table_info('orchestration_command_receipts'); PRAGMA table_info('layout_command_approvals');"
```

The SQLite commands inspect schema only. Do not dump approval payloads, auth_sessions, messages or other user content into this public repository.

For the six questions:

1. **Durability and step history.** The schema inspection above establishes structure, not durability. First inspect the exact workflow definition and start syntax returned by `t3 workflow start --help` and any installed T3 documentation. Then request an isolated T3 profile/data directory from the coding agent's environment or a disposable OS account. Only in that isolated profile, enable the Labs flag, start one no-op workflow, capture its run/step/event identifiers, stop and restart that isolated server, and query the same run again. Do not toggle the user's live ~/.t3 settings or create a test run in the user's current database. Pass only if the same run and ordered step/event history remain queryable after restart.

2. **Provider coverage.** Help output is discovery only. Inspect the installed T3 runtime/provider documentation and implementation for supported provider adapters. Then, in the isolated profile, run one harmless structured-output probe for each candidate runtime: pi, claude, codex, opencode, commandcode, cursor and gemini. Record exact binary, invocation, provider/model, exit code and output format. A provider counts only after a real successful request. Do not infer support because a CLI exists on PATH. Do not expose credentials or full environment output.

3. **Questions and approvals.** Use the schema-only inspection above, then inspect table constraints, indexes and foreign keys:
```sh
sqlite3 -readonly "$HOME/.t3/userdata/statev2.sqlite" \
  "PRAGMA query_only=ON; PRAGMA foreign_key_list('layout_command_approvals'); PRAGMA index_list('layout_command_approvals');"
```
This answers whether a record shape exists, not whether it stores the exact payload or binds approval to a payload hash. Verify the actual columns and constraints. In the isolated test, request an approval for a harmless payload and establish whether the exact payload and digest are persisted and whether changing the payload invalidates the approval. If not, T3 cannot be the security authority for D-005.

4. **API and authentication.** Run `t3 serve --help` and inspect T3's installed documentation for a documented API contract, authentication mechanism, supported versioning and event transport. Discover route definitions from installed source/package metadata where available. Do not guess endpoints or treat a successful GET of the web UI as an API. If a documented read-only health or schema endpoint is found, call only that documented endpoint on loopback and record the route and auth behavior. If no documented API is found, record CLI-only / undocumented, not "API supported".

5. **Storage, retention and licensing.** The path and size are already reported, but retention and license constraints are unknown. Record `du -sh "$HOME/.t3"`, database page count/size, T3 version, the installed app's license/EULA and official retention/export documentation. Inspect documented export/backup and cleanup commands using help only. Do not delete, compact, migrate or edit the live database. Pass only if run history is exportable/readable without an unaccepted license or service dependency and retention can be configured or is acceptable.

6. **Definition loading.** Inspect documented T3 project configuration and project/thread/workflow help for custom agent, skill, MCP and prompt paths. Search installed documentation/source for references to agent definitions and skills. Confirm in the isolated profile whether a run can use a definition from the dotfiles paths without copying it into a T3-owned registry. If T3 requires a second mutable copy, it fails this requirement unless a read-only generated projection from dotfiles is supported.

## Decision rule

T3 passes as the execution engine only if all six criteria are demonstrated:
- Restart-safe durable run and step history.
- Required runtime coverage, with a practical first adapter path and no credential-dependent control-plane startup.
- First-class approval payload and integrity binding compatible with D-005.
- Documented, authenticated API suitable for a local web client, or an explicitly accepted CLI bridge.
- Acceptable local data ownership, export, retention and license terms.
- Read-through or generated read-only use of dotfiles definitions without a second source of truth.

A partial pass is not a pass. If only the workflow engine passes, it may still be used as a bounded execution dependency, but the missing capabilities remain owned by Kishore Agent OS and must be listed explicitly.

## Cost and risk

Read-only inspection is low risk. A real workflow test can create persistent state and may invoke paid providers, so it is prohibited in the live profile. The isolated test costs one disposable profile and a small number of provider calls. T3 is beta and Labs-gated; relying on undocumented internals would create upgrade risk.

## What would make this wrong

A T3 versioned API contract and official documentation proving all six capabilities, plus repeatable restart and approval-integrity tests, would justify a faster integration decision. Conversely, inability to run T3 in an isolated profile or unsupported runtime coverage would support the build path.

## Unknown

- Exact CLI syntax for a no-op workflow and isolated data-directory selection. Resolve from local `t3 workflow start --help`, `t3 serve --help` and installed documentation before running anything.
- Whether the server exposes a documented API and how it authenticates.
- Whether approval payloads and hashes are persisted and enforced.
- Actual provider/runtime coverage.
- Retention, export and license constraints.
- Whether definitions can be loaded read-only from dotfiles.
