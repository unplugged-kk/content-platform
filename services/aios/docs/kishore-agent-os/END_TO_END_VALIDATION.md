# END_TO_END_VALIDATION - what was actually run

Verified 2026-11-29 on this machine. Everything below was executed in this session; anything not run is
listed at the end and was not run.

## Environment

macOS arm64. `ffmpeg 9.0.2`, `python3 3.14.6`, `go1.26.10`, `node v24.22.1`, `psql 17.12`,
`pi` CLI (headless `-p` verified), `t3` v0.1.13 (listening on `127.0.0.1:3773`). No database server for
this project.

## Video pipeline (the analysis behind the knowledge library)

| Step | Command | Result |
|---|---|---|
| Download | `python3 -m yt_dlp -f 'bv*[height<=1080]+ba' --merge-output-format mp4 ...` | `source.mp4` 246 MB, 1550.234 s, 60 fps CFR, 1920x1080, 93,009 source frames |
| Captions | `--write-auto-subs --sub-langs en-orig` | `source.en-orig.json3`, 683 events, 0.32 s to 1547.68 s |
| Frames at 2 FPS | `visual_sampler.py ... --fps 2 --contact-sheets` | **3,100 frames**, interval 0.5 s, `frame-manifest.json` with `showinfo` PTS and nearest source-frame PTS |
| Contact sheets | same run | 124 sheets, 25 frames each, plus `sheet-manifest.json` |
| OCR | `tools/ocr` (Apple Vision) over all frames | 3,100 JSON files, 0 failures |
| Scene grouping | `tools/frame-states.py` | 353 pixel scenes |
| Keyframes | `tools/pick-keyframes.py` | 372 text keyframes (Jaccard < 0.75 or 20 s) |
| Vision pass | `tools/vision-batch.py --workers 4` | 372/372 frames described, 0 failures |
| Slides | `tools/transcribe-slides.py` | 29 of 36 deck slides, twice (deepseek then sonnet) |
| Prompt | `tools/transcribe-prompt.py` + `order-prompt.py` | 21 sections, 99 lines, 18 of 20 STEP headings |
| Ledger | `tools/build-ledger.py` | 87 claims; quality report 11 requirements, 8 known gaps |

Slide and card agreement between the two transcription passes: 1 of 29 headings, 7 of 29 card lists;
all resolved in favour of the pass that read more text.

## Test suites

| Suite | Command | Result |
|---|---|---|
| `dotfiles` video-knowledge | `python3 -m unittest discover -s . -p 'test_*.py'` | `Ran 36 tests`, `OK` (0.480 s) |
| `dotfiles` gates | `make check` | exit 0; node runner `tests 52`, `skipped 0`, `todo 0`; selftest all passed |
| this repo | none | no suite exists |

## Git

`main` at `83c9c29f63c96e031823213150d6f1c9264eb414`, upstream `origin/main`, 0 ahead / 0 behind,
working tree clean at verification. `collab/chatgpt` at the same SHA. `collab/chatgpt` was rebased onto
the remote's initial commit `d69b6dd42ed93860a0513e2543e061eae7adcedf`; no force-push was used.

## Not run, and therefore not claimed

- No CI run was observed for either repo. All results above are local.
- No T3 workflow was started (`workflowsEnabled` is off; switching it on is the owner's call).
- No MCP server was launched; reachability of the 5 servers in `dotfiles/mcp/servers.json` is unverified.
- No live runtime adapter test: `claude --print`, `codex exec`, `opencode run`, `cursor agent -p` were
  read from `--help` output, not executed.
- The prompt pass was not re-run on the second model; only the slides were.
- The transcript was not independently verified; it remains supporting evidence only.

---

# Phase 2 slice - validation (2026-12-01)

Executed in one pass after ChatGPT round 004's handoff. Everything below was run in this session.

## Environment

Go `go1.26.10 darwin/arm64`; Postgres 17 in docker (`postgres:17-alpine`) on `127.0.0.1:55433`
(user/password `aios`), databases `aios_test` and `aios_dev`. No cloud dependency. `make dev-db`
recreates it.

## Build and static checks

| Command | Result |
|---|---|
| `go build ./...` | exit 0 |
| `go vet ./...` | exit 0 |
| `gofmt -l .` | no files listed |

## Tests

| Command | Result |
|---|---|
| `AIOS_TEST_DSN=... go test -count=1 ./...` | **18 tests pass**, 0 failures: `internal/store` 3, `internal/engine` 10, `internal/api` 3, `internal/runtime/piadapter` 2 |
| `go test -run TestPiSmoke` | skipped by default (`AIOS_PI_SMOKE=1` would spend one provider call; not spent) |

What the 18 tests prove: lifecycle with monotonic per-run sequence; duplicate delivery does not
create a second row and does not consume a sequence; approval request stores payload artifact + both
hashes; approve resumes the runtime and the gate authorises; tampered payload, tampered argv and a
widened write scope each fail closed; expiry blocks authorisation and an expired approval cannot be
approved; rejection ends the run; cooperative cancel; cancel that is ignored is force-killed after
grace with reason `grace_elapsed`; restart reattaches and continues with no sequence gap; a lost
runtime is marked failed with committed sequence preserved and the retry is a new run at attempt 2;
approval immutability trigger rejects payload/policy/expiry edits; events reject updates; the outbox
backs off and dead-letters after 8 attempts; HTTP surface (task, plan, run, SSE replay, approvals,
decision, 403 on tampered authorize, 200 on the real one); health is credential-free; invalid
transitions are refused with 409.

## Live end-to-end run (RUNTIME evidence)

```
$ make dev-db && make build
$ AIOS_DATABASE_URL=postgres://aios:aios@127.0.0.1:55433/aios_dev?sslmode=disable \
  ./bin/aiosd -addr 127.0.0.1:8101 -fake-dir /tmp/aios-fake4 -fake-script approval
$ ./scripts/e2e.sh http://127.0.0.1:8101
E2E OK: task=a769031a-... run=e02be632-... approval=eb304812-... state=succeeded
```

Committed event sequence for that run:

```
1 run.started
2 run.approval_requested
3 approval.requested
4 approval.decided
5 run.resumed
6 run.log
7 run.succeeded
8 approval.authorized
```

The tampered-authorize step inside the same script returned HTTP 403, and the correct one returned
`{"authorized": true}`.

## Restart durability, live (RUNTIME evidence)

```
before kill: paused_for_approval seq 2
kill -9 <aiosd>
restart aiosd
reconciled reattached=0 lost=1 expired_approvals=0
after restart: failed seq 3 err "runtime gone at reconcile: runtime handle is gone"
retry: attempt 2 state running
```

## Health output, credential-free

```
runtimes: {'fake': 'ready', 'pi': 'ready'}
providers: deepseek ready, commandcode ready, google ready, opencode ready, opencode-go ready,
           anthropic unauthenticated, openai unauthenticated, xai unauthenticated
```

`pi` health is derived from `~/.pi/agent/auth.json` expiries only - no provider call, no credentials
required to start the service.

## Not run, and therefore not claimed

- No real `pi` generation: the smoke test is gated behind `AIOS_PI_SMOKE=1` and was not enabled, so
  zero provider calls were spent. The adapter's streaming path is exercised only by Health and by
  the fake runtime.
- No claude, codex, opencode, commandcode, cursor or gemini adapter: Phase 3.
- No scheduler, no UI beyond the health page, no knowledge index, no cost ledger: excluded by the
  round 004 brief and D-010.
- No CI run: all results are local. `make test` expects a Postgres at `AIOS_TEST_DSN`.
- No multi-user testing: one user by design.
