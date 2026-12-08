# CHANGELOG

Merges and decisions that matter. Git log is the full history. Newest first.

| Date | Commit | Why it matters |
|---|---|---|
| 2026-12-01 | `475a7a315a3192b59f4c48bf5dee929c930a104d` | Phase 2 slice implemented: Go control plane, Postgres schema, runtime contract + fake + pi adapter, approvals with dual hashes and a fail-closed gate, SSE replay, reconcile; 18 tests pass, live E2E and restart probe passed |
| 2026-11-30 | `611aa66f41c7af0f88b896b91719eef551140e81` | sync round 003: D-015 seven replacement-engine gates accepted; D-014 stays default; D-009 NO-GO endorsed; Phase 2 unblocked |
| 2026-11-29 | `6ab2d5403fb6cd8c83ede577f24ab4e6b358de36` | isolated T3 spike under a 7-call budget: Q2 (fleet coverage) and Q6 (definition format) fail, so D-009 closes NO-GO; D-014 makes the control plane own the run engine; 0 provider calls used |
| 2026-11-29 | `9b8f164a8460fb59ccd7c7ad866d2e1198d66b27` | sync round 002: D-012 (T3 never the approval authority), D-013 (commit-pinned projection), and four contract corrections - deny-by-default classes, hard-denied shell, dual hashes, outbox dead-letter |
| 2026-11-29 | `7b3919bccb6021ed8cc6613412fcef3a3bcc2b79` | sync round 001: accepted ChatGPT proposals 001-003 (D-009 protocol, D-010 Phase 2 slice, D-011 deny-first approvals); recorded read-only T3 evidence; contracts sections 5 and 6 updated |
| 2026-11-29 | `83c9c29f63c96e031823213150d6f1c9264eb414` | collaboration branch became a self-driving loop: standing contract, charter with accountable queue, status digest, round cursor |
| 2026-11-29 | `347194a9d751d1399d0a2a55253749355dd953da` | created `collab/chatgpt` channel plus `HANDOFF.md`; chat and repo no longer exchange pasted summaries |
| 2026-11-29 | `aa7ceb7b209cc052091291a6236ec3b750c8aa82` | removed a prompt heading a second vision pass invented; every heading claim now checks the OCR index |
| 2026-11-29 | `d39af8a3129544875b74afb572dd3ee19eb841c2` | corrected two wrong claims and five mis-citations found by independent review |
| 2026-11-29 | `332c2e99038e1044b07f4d45405ca6fa60198a1d` | recorded D-009: Phase 2 gated on a T3 Code spike; added slice close-out findings |
| 2026-11-29 | `73fce2794914afa04f966be4e3cc4f1adb039d31` | Phase 0 audit (12 documents) and Phase 1 contracts landed |
| 2026-11-29 | `d69b6dd42ed93860a0513e2543e061eae7adcedf` | initial README from the GitHub side (pre-existing) |

## Decisions accepted

| Id | Decision | Commit |
|---|---|---|
| D-001 | new project; `dotfiles` stays authoritative for definitions | `73fce27` |
| D-003 | Postgres + transactional outbox; no Kafka/Temporal/Redis yet | `73fce27` |
| D-005 | approvals carry payload + hash | `73fce27` |
| D-007 | extend `skills/video-knowledge`; do not install the upstream video skill | `73fce27` |
| D-009 | **provisional**: spike T3 Code before writing the Go service | `332c2e9` |

D-002, D-004, D-006, D-008 are recorded in `kishore-agent-os/architecture/decision-log.md` with their
rejected alternatives; D-009 remains open.
