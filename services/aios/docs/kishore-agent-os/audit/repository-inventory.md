# Repository inventory - dotfiles (unplugged-kk)

Audit date: 2026-11-29. Audit scope: the repository that owns Kishore's agent, skill, MCP and harness definitions, plus the live host trees those definitions are installed into. All paths absolute. `dotfiles/` = `/Users/kishore/git/unplugged-kk/dotfiles`.

## Scope and method

Commands run (read-only):

```
git -C dotfiles remote -v
git -C dotfiles status --short / -sb
git -C dotfiles log -1 --format='%H %ci %s'
git -C dotfiles rev-parse origin/main ; git -C dotfiles tag ; git -C dotfiles tag | wc -l
find docs -type f ; ls agents ; ls skills ; ls portable-pstack ; ls scripts ; ls mcp
python3 -c 'json.load(open("skills/upstream-lock.json"))'
python3 -c 'json.load(open("mcp/servers.json"))'
grep -n '^[a-zA-Z0-9_-]*:' Makefile ; grep -n '^check:' -A3 Makefile
diff -rq agents ~/.agents/agents ; ls -la ~/.pi/agent/subagent-manager/agents
```

Nothing under `$HOME` was modified, no sync/install script was run, and the one modified file in the working tree was left alone.

## 1. Local checkout versus GitHub

| Fact | Value | Evidence |
|---|---|---|
| Remote | `https://github.com/unplugged-kk/dotfiles.git` (fetch and push) | `git remote -v` |
| Branch | `main`, tracking `origin/main` | `git status -sb` → `## main...origin/main` |
| HEAD | `12ad741f9fa25871daa579b9b5dfeedc143984f0` | `git log -1` |
| origin/main | `12ad741f9fa25871daa579b9b5dfeedc143984f0` | `git rev-parse origin/main` |
| Divergence | none - local equals the fetched remote ref | same two hashes |
| Last commit | 2026-11-22 07:55:37 +0000, `chore(pi): use deepseek-v4.1-flash-fast as context-prune summarizer` | `git log -1` |
| Tags | none (0) | `git tag \| wc -l` |
| Uncommitted | 1 file, `home/.pi/agent/settings.json` (+5/-4) | `git status --short`, `git diff --stat` |

The single working-tree modification is Pi extension bookkeeping, not user configuration drift:

```
-  "lastChangelogVersion": "1.5.2",
+  "lastChangelogVersion": "1.7.0",
-  "npm:pi-commandcode-provider": "0.8.6",
+  "npm:pi-commandcode-provider": "0.8.8",
+  "npm:pi-context-decisions@4.2.2": "4.2.2"
```

Evidence: `git diff home/.pi/agent/settings.json`. It is a Pi-runtime write-back into a tracked dotfile, which means the file will drift again on the next Pi upgrade. Left untouched.

## 2. Top-level layout

| Path | Purpose | Evidence |
|---|---|---|
| `AGENTS.md` | Repo rules, deliberate decisions, what "done" means | 14.8 kB file at repo root; `make check` invokes its assertions via scripts |
| `agents/` | Canonical agent role contracts (4 `.md`) | `docs/agent-os/agents.md:3-4` "agents/*.md in this repo is the source" |
| `skills/` | Owned skills + `customizations/*.yaml` patches + `upstream-lock.json` | `docs/agent-os/README.md:11-14` |
| `portable-pstack/` | Agent-neutral engineering method (roles, commands, adapters, translation rules, upstream vendored copy) | `portable-pstack/README.md`, `portable-pstack/core/*` |
| `mcp/` | Canonical MCP server manifest | `mcp/servers.json` `$comment` |
| `scripts/` | Install, sync, wire and verify scripts (30 `.sh`/`.py`) | `ls scripts` |
| `home/` | Declarative copies of host configs (Nix home-manager style) | `home/.pi/agent/*`, `home/.claude/settings.json`, `home/.cursor/*`, `home/.commandcode/mcp.json` |
| `graft/` | Generated graft repo-graph cards (per-file wiring summaries) | `graft/*.md`, `graft/INDEX.md` |
| `graphify-out/` | Generated graphify AST/semantic dumps | directory present, committed |
| `docs/` | `agent-os/` (4 files), `pi-harness/` (8 files), `project-intelligence/` (8 files) | `find docs -type f` |
| `bootstrap.sh`, `flake.nix`, `home.nix`, `configuration.nix` | macOS host provisioning | repo root |

Canonical-versus-installed is stated explicitly in the repo's own table: skill library comes from pinned upstream repos into `~/.agents/skills/`, owned skills overlay, skill patches apply after the overlay, agent roles live in `agents/*.md` and are wired per host, MCP servers come from `mcp/servers.json`, and the pstack method comes from `portable-pstack/`. Evidence: `docs/agent-os/README.md:5-16`.

## 3. What `make check` actually asserts

`Makefile:194`:

```
check: check-secrets check-json lint-scripts check-declared-files check-skill-lock check-agents check-doc-links test-agents test-sanitization test-sync-idempotency test-handoff-skill pstack-test
```

Twelve hermetic gates, per `docs/agent-os/README.md:27-31` with the property that `make check` never touches `~/.agents`, never needs an agent binary and never uses the network. The gates map to `scripts/check-secrets.sh`, `check-json.sh`, `lint-scripts.sh`, `check-declared-files.sh`, `check-skill-lock.sh`, `check-agents` (Makefile:83), `check-doc-links.sh`, `scripts/test-agents.sh`, `test-skill-sanitization.sh`, `test-sync-idempotency.sh`, `test-handoff-skill` (Makefile:92), and `portable-pstack/tests` (`cli.test.mjs`, `contracts.test.mjs`, `registry.test.mjs`, `translate.test.mjs`, `yaml.test.mjs`).

Two verification entry points are *not* part of `make check` and are the ones a control plane would care about: `./scripts/agents doctor` (MCP drift per host) and `./scripts/check-skill-wiring.sh` / `scripts/check-agent-wiring` (Makefile:98, 103). Nothing in the repo runs them automatically.

## 4. Counts

| Artefact | Count | Command |
|---|---|---|
| Repo-owned agent roles | 4 (`dotfiles-maintainer`, `implementer`, `repo-mapper`, `reviewer`) | `ls agents/*.md` |
| Owned skills | 4 (`cloudflare-access-browser-ssh`, `project-execution-handoff`, `skill-orchestrator`, `video-knowledge`) | `ls -d skills/*/` minus `customizations/` |
| Skill patch files | 1 (`skills/customizations/ship.yaml`) + README | `ls skills/customizations` |
| Pinned upstream skill sources | 6, all commit SHAs | `skills/upstream-lock.json` `.sources` |
| Installed skills on host | 661 | `ls ~/.agents/skills \| wc -l` |
| Canonical MCP servers | 5 (`claude-mem`, `code-review-graph`, `codegraph`, `graft`, `headroom`) | `mcp/servers.json` `.servers` |
| Scripts | 30 | `ls scripts/*.sh scripts/*.py \| wc -l` |
| Pi extension packages pinned | 10 | `home/.pi/agent/settings.json` `.packages` |

Upstream skill sources are pinned by full commit, not tag (`skills/upstream-lock.json:6-38`): mattpocock `a496f551…`, davidondrej `8e90e9d6…`, superpowers (obra) `2ce8aa15…`, anthropics `ca45fc49…`, gstack `5276afe3…`, uiux-pro-max `9a3f14f7…`. The lock was generated 2026-10-31 and has not moved since.

## 5. Explicit boundaries the repo sets for itself

`docs/agent-os/README.md:38-43`:

> ## Boundaries
> This is a set of definitions and the scripts that install them. It is not a scheduler, a task store, or a worker supervisor, and it does not promise that every runtime can spawn subagents - where a host has no subagent support the work runs inline.

`docs/agent-os/README.md:22-24`:

> This repo owns the agent definitions; the runtimes execute them. Nothing under `~/.agents/`, a host's skill directory, or a generated agent directory is edited by hand - edit this repo, then run the sync.

Both statements are the acceptance criteria for a new control plane: it must not become a second source of truth for definitions (section "the repo owns definitions"), and it must not assume uniform subagent support across runtimes.

## 6. Findings

| # | Finding | Status | Evidence |
|---|---|---|---|
| R1 | Local checkout is identical to GitHub; no unpushed work, no tags | implemented | section 1 |
| R2 | The only working-tree change is Pi's own upgrade bookkeeping in a tracked file - tracked runtime state will keep dirtying the tree | partial | `git diff home/.pi/agent/settings.json` |
| R3 | Definitions are canonical in git and generated per host, with pruning and an ownership marker | implemented | `scripts/wire-agents.sh:1-31`, `docs/agent-os/agents.md:24-31` |
| R4 | Verification is hermetic and offline; host drift checks exist but are not wired into `make check` | partial | `Makefile:194`, `docs/agent-os/README.md:27-31` |
| R5 | Repo declares itself out of scope for scheduling, task state and supervision - the exact gap the Agent OS must fill | missing (by design) | `docs/agent-os/README.md:38-43` |
| R6 | 6 upstream skill sources pinned by commit; 661 skills installed from them; no integrity check beyond lock comparison | partial | `skills/upstream-lock.json:6-38`, `scripts/check-skill-lock.sh` |
| R7 | Machine-local agent roles (`code-reviewer`, `security-auditor`, `test-engineer`, `web-performance-auditor`) live only in `~/.pi/agent/subagent-manager/agents/`, untracked, sourced from the addyosmani skill repo | configured-not-operational for portability | `docs/pi-harness/03-agent-orchestration.md:43-50`, `~/.agents/skill-repos/addyosmani/agents/` |
| R8 | `graft/`, `graphify-out/` and `.graphify_*.json` generated artefacts are committed, so the repo carries derived state | duplicated | `ls graft graphify-out`, `.graphify_ast.json` at root |

## Open questions / unverified

- Whether `make check` currently passes on this machine: not run in this audit (`make check` is a write-free gate, but it was outside the Slice A brief and the host is mid-work).
- Whether `./scripts/agents doctor` reports drift: not run.
- The GitHub repository's branch protection, Actions history and remote tags were not inspected (only the local ref `origin/main`).
