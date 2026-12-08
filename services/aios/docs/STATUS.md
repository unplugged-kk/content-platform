# STATUS - verified snapshot

Last verified: 2026-12-01, by the coding agent, in this session. If another doc disagrees about where
we are, this file wins.

Convention: this file records the HEAD that was true when it was written, plus the commit that landed
the update. A doc commit necessarily moves HEAD after the fact, so the next session re-verifies and
rewrites both lines rather than chasing its own SHA.

## Repository

| | |
|---|---|
| Branch | `main` |
| HEAD when verified | `475a7a315a3192b59f4c48bf5dee929c930a104d` |
| Commit that landed this bundle | `4afdf66e17b9e48a588e7ef316e79f9db53cad4b` |
| Commit of the T3 spike verdict | `6ab2d5403fb6cd8c83ede577f24ab4e6b358de36` |
| Commit of sync round 003 | `611aa66f41c7af0f88b896b91719eef551140e81` |
| Commit of sync round 002 | `9b8f164a8460fb59ccd7c7ad866d2e1198d66b27` |
| Commit of sync round 001 | `7b3919bccb6021ed8cc6613412fcef3a3bcc2b79` |
| Upstream | `origin/main`, 0 ahead / 0 behind at verification |
| Working tree | clean |
| Collaboration branch | `collab/chatgpt` at the same SHA |
| Public | yes (`unplugged-kk/aios`) |
| Deployed | no. Runs locally only: `bin/aiosd` + Postgres in docker on `127.0.0.1:55433` |
| Code | Go control-plane slice; see `README.md` |

## Product state

| Phase | State | Proof |
|---|---|---|
| 0 audit | done | `kishore-agent-os/audit/` - 12 documents, evidence-cited |
| 1 contracts | proposal, reviewed once | `kishore-agent-os/architecture/contracts.md`, `decision-log.md` |
| 2 control plane core | **done** - Go service, Postgres schema, `pi` + fake adapters, SSE, approvals, reconcile; 18 tests pass; live E2E and restart probe passed | `cmd/aiosd`, `internal/`, `kishore-agent-os/END_TO_END_VALIDATION.md` |
| 3-7 | not started | same |

Code in this repo: a Go control-plane slice (see `README.md`). No Next.js app yet, no scheduler, no
knowledge index, no cost ledger. `docs/kishore-agent-os/IMPLEMENTATION_STATUS.md` is the detail.

## Test counts actually run in this session

| Suite | Command | Result |
|---|---|---|
| `dotfiles` video-knowledge | `cd skills/video-knowledge/tests && python3 -m unittest discover -s . -p 'test_*.py'` | **Ran 36 tests, OK** (0.480 s) |
| `dotfiles` repo gates | `make check` in `../unplugged-kk/dotfiles` | **exit 0**; node runner reported `tests 52`, `skipped 0`, `todo 0`; selftest all passed |
| this repo | `AIOS_TEST_DSN=... go test -count=1 ./...` | **18 tests pass** (store 3, engine 10, api 3, piadapter 2) |
| this repo, live E2E | `./scripts/e2e.sh http://127.0.0.1:8101` | `E2E OK ... state=succeeded` |
| this repo, restart probe | kill -9 the daemon mid-run, restart | `reattached=0 lost=1`, run failed with last seq intact, retry at attempt 2 |

Local passes only. No CI run was observed for either repo in this session.

## Evidence artefacts on disk, not in git

`knowledge-library/ai-agent-os-video/`: `source/source.mp4` (246 MB), `frames/` (3,100 frames, 342 MB),
`frame-contact-sheets/` (124 sheets), `ocr/` (3,100 JSON files). Git-ignored on purpose; regenerate with
the commands in `../README.md`.

## Uncommitted elsewhere

`../unplugged-kk/dotfiles`: 4 modified/added files from this work (2 FPS sampler, CLI, new test,
`researcher.yml`) plus a pre-existing user edit to `home/.pi/agent/settings.json`. Not committed. See
`ACTIVE_WORK.md` row VK-01.

## Known unknowns

- T3 Code: resolved negatively 2026-11-29. It drives only its own Claude/Codex provider instances
  (Q2) and its workflow definitions are T3-owned files in an undocumented format (Q6), so the restart
  and tamper tests were unrunnable. Verdict and evidence:
  `kishore-agent-os/architecture/t3-spike-run.md`; decisions D-009 closure and D-014.
- Whether the 5 MCP servers in `dotfiles/mcp/servers.json` start: not checked. They were never
  launched during the audit.
- Whether `claude --print`, `codex exec`, `opencode run`, `cursor agent -p` enforce a workdir or tool
  allowlist from the command line: not checked.
- `openai` and `xai` OAuth: expired at last check (`~/.pi/agent/auth.json`), not re-authenticated.
