# Automation Inventory

Audit of every automation, orchestration and scheduling mechanism present on this machine.
Phase 0 evidence for Kishore Agent OS.

## Scope and method

Inspected (read-only): repo `/Users/kishore/git/unplugged-kk/dotfiles` (HEAD `12ad741`),
`/Users/kishore/git/firstmate`, live state under `~/.gnhf`, `~/.treehouse`, `~/.no-mistakes`,
`~/.local/state/herdr`, `~/.trail`, `~/.trail/runs`.
Commands actually run: `command -v`, `--help` on every tool named below, `crontab -l`,
`ls ~/Library/LaunchAgents`, `launchctl list | grep -E 'herdr|no-mistakes|dory'`,
`git -C ... log -1`, `cat` of the config files cited, `ls` of state dirs.
Nothing was started, configured or modified. No agent run was triggered.

Status vocabulary: implemented | partial | configured-not-operational | installed-unused | duplicated | deprecated | missing | unknown.

---

## 1. Summary table

| Mechanism | Purpose | Trigger | Implementation | Status | Evidence |
|---|---|---|---|---|---|
| herdr | Terminal workspace + "mission control" for agent panes; remote control server | manual (`herdr`), plus a launchd remote-control daemon | Rust binary `/opt/homebrew/bin/herdr` + `Herdr.app`; workspace state under `~/.local/state/herdr` | implemented (human-driven) | `README.md:1162`; `launchctl list` => `so.pen.herdr-gpui.remote` pid 991; `~/Library/LaunchAgents/so.pen.herdr-gpui.remote.plist` |
| no-mistakes | Autonomous validation/PR pipeline daemon with CI monitoring and auto-rebase | launchd `RunAtLoad` + `KeepAlive`; per-repo runs enqueued | Go binary `~/.local/bin/no-mistakes`, state in `~/.no-mistakes/state.sqlite` | implemented | `launchctl list` => `com.kunchenguid.no-mistakes.daemon.5bd980a4` pid 985; `~/.no-mistakes/config.yaml` |
| gnhf | Overnight autonomous agent loop, one objective, many iterations | manual CLI | npm global binary, config `~/.gnhf/config.yml` | installed (used manually) | `gnhf --help` flags `--max-iterations`, `--max-run-time`, `--stop-when`, `--worktree` |
| firstmate | Multi-agent crew orchestrator: one chat, spawned supervised workers in worktrees | manual (`fm` alias / `claude` in its home) | git clone of `kunchenguid/firstmate`, state in `state/`, `data/`, `projects/` | configured-not-operational on this machine | `home.nix:183`; actual clone at `/Users/kishore/git/firstmate` (expected `~/git/personal/firstmate`) |
| treehouse | Reusable pre-warmed git worktree pool for parallel agents | invoked by agents (firstmate) or manually | Go binary, config symlinked from repo | implemented | `home.nix:332-333`; `home/.config/treehouse/config.toml` (`max_trees = 16`) |
| Pi background-monitor | Background process supervision inside a Pi session | in-session tool | npm package `pi-background-monitor@1.0.1` | implemented | `~/.pi/agent/settings.json` `packages` list |
| Pi checklist | Task checklist state per session | in-session tool | `pi-checklist@3.3.0`, state `~/.pi/agent/pi-checklist.json` | implemented | same packages list |
| GitHub Actions CI | Repository integrity + Nix eval + VPS smoke | push/PR to dotfiles | `.github/workflows/ci.yml`, `vps-ci-test.yml` | implemented | `.github/workflows/ci.yml:1-40` |
| gh-axi | GitHub operations for agents (17 command groups) | manual/agent CLI | Go binary | installed | `gh-axi --help` |
| lavish-axi | Turn agent output into reviewable HTML artifacts + prompt round-trip | agent CLI | Go binary | installed | `lavish-axi --help`; `home/.claude/settings.json` SessionStart hook |
| trail | Repo code map + per-session learnings | agent hooks + CLI | npm `@trailhq/trail-code` | partial | `~/.trail/settings.json`; `~/.claude/helpers/graft-hooks.cjs` |
| kimchi | Coding CLI over open-source models | manual | brew `getkimchi/tap/kimchi` | installed | `configuration.nix:141`; `kimchi --help` |
| cron | - | - | - | missing | `crontab -l` => "no crontab for kishore" |
| Postgres/MySQL/Redis/Mongo launchd services | local databases | launchd `RunAtLoad` | Homebrew plists | installed-unused by any agent layer | `ls ~/Library/LaunchAgents` |

---

## 2. Findings by mechanism

### A-01 herdr is the current de facto dashboard (terminal, not web)

- The repo's own guide tells the reader to treat it as mission control: `README.md:1162` ("# herdr is your mission control - everything runs inside it").
- It owns the pane model and key bindings in committed config: `home/.config/herdr/config.toml` (prefix `ctrl+b`, split keys, plugin key commands), symlinked by `home.nix:328-329`.
- It exposes a remote-control server as a launchd job: `~/Library/LaunchAgents/so.pen.herdr-gpui.remote.plist` -> `/Applications/Herdr.app/Contents/MacOS/herdr-remote-control serve --state-dir ~/.local/state/herdr/gpui/remote --port 7443 --bind all --privacy generic --device-idle-days 30`; loaded (`launchctl list` pid 991).
- Live state: `~/.local/state/herdr/{client,endpoints.json,endpoint-selection.json,status.toml,agent-detection,gpui}` plus `home/.config/herdr/herdr-server.log`, `herdr.sock`.
- What it does not provide: any durable task store, run history, cost record or approval gate. It is a terminal workspace, and its "status" is pane state (`status.toml`), not a task model.

### A-02 no-mistakes is the only long-running autonomous supervisor on this machine

- Running daemon, loaded at login and kept alive: `launchctl list` => `985 0 com.kunchenguid.no-mistakes.daemon.5bd980a4`; plist `~/Library/LaunchAgents/com.kunchenguid.no-mistakes.daemon.5bd980a4.plist` runs `~/.local/bin/no-mistakes daemon run --root ~/.no-mistakes` with `RunAtLoad` and `KeepAlive` true and logs at `~/.no-mistakes/logs/daemon-bootstrap.log`.
- It carries real operational policy in config: `~/.no-mistakes/config.yaml` - `agent: auto` (fallback list supported), `ci_timeout: "168h"` with base-advance re-arming, `step_quiet_warning: "10m"` documented as "observability only; it never cancels work", per-step deadlines.
- State: `~/.no-mistakes/{state.sqlite,state.sqlite-wal,repos,servers,socket,daemon.pid,config.yaml}`. This is the closest existing thing to a durable run store - but it is single-purpose (validation/PR pipelines), not a general task engine, and it is not exposed as an API to other tools in the repo.
- Repo interaction is only a hygiene rule: `.no-mistakes/` is gitignored (`.gitignore:29-30`) and `AGENTS.md:195-199` forbids committing it.

### A-03 gnhf - overnight autonomous loop, configured, no run history found

- Present as npm global (`~/.local/bin/gnhf`), config `~/.gnhf/config.yml` with `agent: claude` and commented `agentArgsOverride` examples for codex/pi/copilot.
- Capability surface (from `gnhf --help`): agent selection (`claude, codex, rovodev, opencode, copilot, pi, cursor, acp:<target>`), `--max-iterations`, `--max-tokens`, `--max-run-time`, `--max-rate-limit-wait`, `--fallback-model`, `--stop-when`, `--prevent-sleep`, `--worktree`. This is the closest thing to a bounded autonomous executor with cost caps already installed.
- Repo support: `home.nix:75-76` documents usage ("gnhf \"your objective\" ... & gnhf --worktree ... &"), no alias needed because it is on PATH.
- No gnhf run log directory was found under `~/.gnhf` (only `config.yml`), so run history is `unknown`/probably none.

### A-04 firstmate - configured and cloned, but at the wrong path (drift)

- Declared as the multi-agent crew orchestrator with a shell alias: `home.nix:78-80` (`fm = "cd $FIRSTMATE_HOME && claude"`).
- `FIRSTMATE_HOME` points at `${homeDir}/git/personal/firstmate` (`home.nix:183`); bootstrap clones to the same path (`bootstrap.sh:482`, `[ -d "$FIRSTMATE_DIR" ]` at 492); `scripts/update-tools.sh:162` pulls the same path and prints "firstmate not cloned - skipping (bootstrap clones it)" when absent.
- The actual clone is at `/Users/kishore/git/firstmate`; `/Users/kishore/git/personal/firstmate` does not exist (`ls` => "No such file or directory"). Consequence: the `fm` alias cannot start, and `scripts/update-tools.sh` silently skips firstmate (it takes the `! -d "$dir/.git"` branch).
- The clone itself is a real orchestrator with disk-backed state: `README.md:33` (spawns autonomous agents in a visible backend, clean worktree per task, supervises to completion), `README.md:54` ("all state lives on disk and in the active session backend (tmux by hard default, herdr or cmux when selected...)"), backends under `bin/backends/`.
- Usage evidence is stale: `data/backlog.md` in-flight items dated `since 2026-10-18` (vf-motion-t3a-verify, vf-w2-jobstate), `projects/` contains only `video-factory`, and repo HEAD commit is `11990a20` dated `2026-10-17`. Status: configured-not-operational (path drift) and unused since 2026-10-18.

### A-05 treehouse - worktree pool, correctly wired

- Config lives in the repo and is symlinked: `home.nix:332-333` -> `home/.config/treehouse/config.toml`, which documents `max_trees = 16`, a `post_create` hook contract and `npm install` fallback.
- Commands (`treehouse --help`): `get`, `lease`, `enter`, `return`, `status`, `prune`, `destroy` - i.e. an explicit lease/return lifecycle an external scheduler could drive.
- Live state: `~/.treehouse/update-check.json` only; no pool metadata was found at that path, so pool state presumably lives per-repo. Pool occupancy is `unknown`.

### A-06 In-session supervision: Pi extensions

- `~/.pi/agent/settings.json` `packages` list pins `pi-checklist@3.3.0`, `pi-subagent-manager@1.9.0`, `pi-background-monitor@1.0.1`, `pi-context-prune@2.2.0`, `pi-context-decisions@4.2.2`, `pi-context-usage@2.1.0`, `pi-cache-graph@1.2.1`, plus `pi-commandcode-provider` and a cursor provider (unpinned git source) - so some extensions are version-pinned and some are not.
- `pi-background-monitor` is what supervises long-running commands, and its state is a tmux server + in-memory events (this session used it: `bgmon_start` ids `vid-dl`, `vid-dl2`, `frames-2fps`, `ocr-all`). Those die with the Pi session's own lifetime and are not a durable queue.
- `pi-subagent-manager` is what makes agent delegation exist at all today: agents defined in `~/.pi/agent/subagent-manager/agents/` (see audit/agent-inventory.md).

### A-07 CI in the dotfiles repo

- `.github/workflows/ci.yml:1-40`: `make check` on `macos-latest` and `ubuntu-latest` (deliberately calling the Makefile "rather than listing steps: a check added to the Makefile must not be silently absent from CI"), plus a separate Nix evaluation job with `--no-build`, `permissions: contents: read`, and `concurrency` cancel-in-progress per ref.
- A second workflow `vps-ci-test.yml` exists (VPS smoke path). Contents not read in this slice.
- What CI asserts is whatever `make check` assembles - the 20+ targets listed in the `Makefile` header (secrets scan, JSON parse, shell lint, declared files, skill lock, MCP manifest, sync idempotency, agent wiring, doc links, Pi harness).

### A-08 Supporting CLIs that do work but keep no schedule

- `gh-axi` (`gh-axi --help`: 17 command groups incl. `pr`, `run`, `workflow`, `release`, `secret`), used as a Claude `SessionStart` hook (`home/.claude/settings.json` hooks.SessionStart => `gh-axi`).
- `lavish-axi` (rich HTML review surfaces + `poll` for feedback), also a `SessionStart` hook.
- `trail` / `graft` (code map + learnings), invoked through `~/.claude/helpers/graft-hooks.cjs` on `UserPromptSubmit`, `PostToolUse` and `SessionStart` - the only hooks that write per-turn telemetry (`tool-savings`, `prompt`, `post-edit`, `session-start`).
- `kimchi` (brew `getkimchi/tap/kimchi`, `configuration.nix:141`) - manual coding CLI, no integration found.
- `herdr-agent-state.sh` runs on every Claude `SessionStart` (`home/.claude/settings.json`), exists at `~/.claude/hooks/herdr-agent-state.sh` (3 KB) - but is **not** in the dotfiles repo (`home/.claude/` contains only `settings.json`), so that hook is unmanaged by the repo that installs the settings file.

---

## 3. Capability matrix: what exists for real

| Capability | Provided today | Evidence |
|---|---|---|
| Scheduling of agent tasks (cron-like, recurring) | **missing** - no crontab, no launchd job starts an agent; gnhf/firstmate are manual invocations | `crontab -l` empty; `ls ~/Library/LaunchAgents` has no agent-scheduler label |
| Long-running supervision (process alive, restart) | **partial** - no-mistakes daemon (single purpose), herdr remote-control daemon, Pi background-monitor (session-scoped) | `launchctl list` pids 985, 991; `~/.pi/agent/settings.json` |
| Retries | **partial** - inside gnhf iterations, inside no-mistakes steps; nothing generic | `gnhf --help` (`--max-iterations`, `--fallback-model`); `~/.no-mistakes/config.yaml` |
| Cancellation | **partial** - `gnhf --stop-when`, no-mistakes `axi abort --run <id>`, treehouse `return`/`destroy`; no unified cancel | `~/.no-mistakes/config.yaml` comment; `treehouse --help` |
| Durable run history | **partial** - `~/.no-mistakes/state.sqlite`, firstmate `state/*.jsonl`, session logs; no unified run table | `ls ~/.no-mistakes`; `ls ~/git/firstmate/state` |
| Approvals / human gate | **missing** as a system; ad hoc prompt inside each runtime | no approval config found in any dotfile; `~/.claude/settings.json` has `permissions` but no gate service |
| Cost tracking | **missing** - no cost record found; only model-catalog pricing in `~/.pi/agent/models-store.json` and gnhf's `--max-tokens` cap | `~/.pi/agent/models-store.json` (`cost` fields are catalog data, not spend) |
| Notifications | **missing** - no ntfy/telegram/slack/webhook reference in repo scripts (`grep -i 'ntfy|telegram|slack'` on `scripts/*.sh`, `*.nix` returned nothing) | grep result empty |
| Multi-agent fan-out | **implemented** but per-tool: Pi subagent-manager, firstmate crews (dormant), gnhf `--worktree` parallelism | see audit/agent-inventory.md |
| Isolated working copies | **implemented** - treehouse pool (`max_trees = 16`) | `home/.config/treehouse/config.toml` |
| CI as the only enforced gate | **implemented** | `.github/workflows/ci.yml` |

---

## 4. Contradictions and drift worth fixing before building on top

| # | Finding | Evidence |
|---|---|---|
| 1 | `FIRSTMATE_HOME` and the bootstrap/update path point at `~/git/personal/firstmate`; the clone is at `~/git/firstmate`. The `fm` alias is dead and `update-tools.sh` silently skips firstmate. | `home.nix:183`, `bootstrap.sh:482`, `scripts/update-tools.sh:161-166` vs `ls -d /Users/kishore/git/personal/firstmate` (absent), `ls -d /Users/kishore/git/firstmate` (present) |
| 2 | A hook the repo installs (`herdr-agent-state.sh`) is not in the repo, so it is unmanaged and survives repo rewrites. | `home/.claude/settings.json` hooks vs `ls home/.claude` (only `settings.json`); file exists at `~/.claude/hooks/herdr-agent-state.sh` |
| 3 | Same for `~/.claude/helpers/graft-hooks.cjs` and `graft-statusline.cjs`, referenced by the committed settings but absent from the repo. | `home/.claude/settings.json` (hooks + statusLine) vs `ls /Users/kishore/git/unplugged-kk/dotfiles/home/.claude/helpers` => not found |
| 4 | Two npm packages own the same tool lineage and are both installed at different versions. | `graft --version` 0.30.1, `trail --version` 0.30.5; `~/.local/bin/{graft,trail}` symlinks |
| 5 | herdr's committed config lives next to its own runtime logs and sockets (`herdr-server.log`, `herdr.sock` under `home/.config/herdr`), so runtime state sits in a symlinked config tree. | `ls home/.config/herdr` |

## Open questions / unverified

- Whether `no-mistakes` is actually running jobs today: the daemon is loaded and alive, but no inspection of `state.sqlite` contents was done in this slice.
- Whether firstmate's `state/` reflects a live crew or leftovers: files are dated 2026-10-18 while the repo's backlog still lists two in-flight items from the same day.
- treehouse pool occupancy and prune state: `~/.treehouse` holds only `update-check.json`; per-repo pool metadata location is `unknown`.
- `vps-ci-test.yml` contents and the VPS deployment story were not read (out of scope for this slice).
- Whether any Alfred/Raycast/Shortcuts automation invokes agents: not searched.
