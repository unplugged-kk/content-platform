# ENVIRONMENT

Names only. No values, no secrets. Verified on this machine 2026-11-29.

## Runtimes

| Tool | Version seen | Used for |
|---|---|---|
| Go | `go1.26.10 darwin/arm64` | planned control plane (Phase 2) |
| Node | `v24.22.1` | planned Next.js UI |
| Python | `3.14.6` | video-knowledge scripts and tests, analysis tools |
| FFmpeg / ffprobe | `9.0.2` | frame extraction, PTS mapping, contact sheets |
| PostgreSQL client | `psql (PostgreSQL) 17.12` | no server yet; planned store |
| `pi` | CLI present (`pi -p` verified working) | first runtime adapter candidate |
| `t3` | v0.1.13, server on `127.0.0.1:3773` | subject of decision D-009 |

## Variables, by name only

Required by the control plane (names only):

- `AIOS_DATABASE_URL` - local Postgres DSN for `aiosd` (dev default points at `aios_dev`).
- `AIOS_TEST_DSN` - DSN the Go tests use; each package isolates itself in its own schema.
- `AIOS_LISTEN_ADDR` - API bind address, default `127.0.0.1:8080`.
- `AIOS_PI_SMOKE` - set to `1` to run the one real `pi` smoke test (spends one provider call).
- `AIOS_WEB_ORIGIN` - reserved for the UI; unused today.

Postgres for this repo runs in docker: `make dev-db` creates `aios-pg` on `127.0.0.1:55433`
(user/password `aios`), database `aios_test` plus `aios_dev`.

Read by the runtimes, never by this repo:

- Provider credentials live in `~/.pi/agent/auth.json` and per-host config. This repo reads none of
  them directly; adapters inherit the CLI's own environment.
- `DEEPAPI_API_BASE_URL` and its key are read by `dotfiles/skills/video-knowledge/scripts/transcript_provider.py:288-295`.
  Note from the security audit: the endpoint is env-overridable, so anything that writes the
  environment can redirect it.

## Ports

| Port | Owner |
|---|---|
| `55433` | this project's Postgres (docker container `aios-pg`) |
| `3773` | T3 Code app (not part of this project; D-009 closed NO-GO) |
| `8080` | `aiosd` default listen address |
| `3000` | reserved for the planned Next.js UI |
| `3230` | the reference product in the video, not present here |

## Tests

- `dotfiles` video-knowledge: `python3 -m unittest discover -s . -p 'test_*.py'` from
  `skills/video-knowledge/tests`. Local only, no network, no database.
- `dotfiles` gates: `make check`. Hermetic, offline.
- This repo: `AIOS_TEST_DSN=... go test -count=1 ./...` (18 tests). Requires the docker Postgres above;
  packages use separate schemas so they can run in parallel. `make test` wraps it.
