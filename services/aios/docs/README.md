# Docs index

Current = maintained by the bundle rule in `../AGENTS.md`. Archive = frozen, open only to answer what
an old phase did.

## Current

| File | Holds |
|---|---|
| `PROJECT.md` | goal, users, what it does and does not, the one product path |
| `FLOW.md` | lifecycle as records: request -> plan -> approval -> run -> steps -> approval -> artifact; sign-in and approval paths |
| `STATUS.md` | verified snapshot: branch, HEAD, upstream, deployed?, test counts seen |
| `ACTIVE_WORK.md` | the register: one row per workstream, plus a section per active row |
| `HANDOVER.md` | what the next agent must know; newest session first |
| `CONSTRAINTS.md` | protected behaviour, who may change it, git and secret rules |
| `ENVIRONMENT.md` | required variable names, ports, runtimes the tests use |
| `CHECKLIST.md` | what "done" requires, by kind of change |
| `CHANGELOG.md` | merges and decisions worth a line |
| `BUGS.md` | open and recently closed defects |

## Phases

| Folder | Holds |
|---|---|
| `kishore-agent-os/` | the product bundle: `MASTER-PLAN.md`, `HANDOFF.md` (narrative brief for collaborators), `architecture/` (contracts, decision log), `audit/` (12 evidence-cited documents), `chatgpt/` (collaboration channel), `IMPLEMENTATION_STATUS.md`, `END_TO_END_VALIDATION.md` |

Phase folder rules: `architecture/decision-log.md` plays the DECISIONS role, so there is no duplicate
`DECISIONS.md`. `MASTER-PLAN.md` is the plan; `IMPLEMENTATION_STATUS.md` says what is built; the
`END_TO_END_VALIDATION.md` says what was run.

## Outside docs/

| Path | Holds |
|---|---|
| `../knowledge-library/ai-agent-os-video/` | the analysed reference product: frames, OCR, slide and prompt extraction, inventories, evidence ledger, quality report |
| `../README.md` | repo-level orientation |

## Archive

`archive/` is empty: nothing has been superseded yet.
