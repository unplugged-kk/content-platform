# Agent inventory

Audit date: 2026-11-29. Every agent/subagent definition that exists on this machine, where it comes from, what model it is pinned to, and whether it is actually reachable from its host.

## Scope and method

Read-only inspection of:

```
dotfiles/agents/*.md                                     (canonical roles)
dotfiles/portable-pstack/core/roles.yaml                 (agent-neutral role taxonomy)
dotfiles/portable-pstack/core/upstream/pstack/agents/    (vendored upstream agent defs)
dotfiles/portable-pstack/adapters/*/models.yaml          (role -> model pins per host)
dotfiles/home/.pi/agent/subagent-manager/agents/*.yml    (tracked Pi role overlays)
~/.agents/agents/                                        (installed hub)
~/.claude/agents/ ~/.cursor/agents/ ~/.config/opencode/agents/ ~/.commandcode/agents/ ~/.codex/agents/
~/.pi/agent/subagent-manager/agents/                     (live Pi agents: .yml overlays + .md agents)
```

Commands: `ls -la` (to see symlink vs copy), `head`, `diff`, `grep -rn`, `grep -c`. No install or wire script was run.

## 1. Canonical roles (owned by the repo)

`dotfiles/agents/` holds four markdown contracts. `docs/agent-os/agents.md:1-4` states that these are the source and that `scripts/wire-agents.sh` installs them.

| Role | Writes? | Purpose | Enforced restriction | Evidence |
|---|---|---|---|---|
| `repo-mapper` | no | Map an unfamiliar repo with `file:line` evidence | `disallowedTools: Edit, Write, NotebookEdit`, `permission.edit: deny`, `permission.bash: ask` | `agents/repo-mapper.md:6-10` |
| `reviewer` | no | Independent review of a diff or branch | same three restrictions | `agents/reviewer.md:6-10` |
| `implementer` | yes | Scoped change + failing-first test + verification | none declared | `agents/implementer.md:1-11` |
| `dotfiles-maintainer` | yes | Changes inside this repo under its documented decisions | none declared | `agents/dotfiles-maintainer.md:1-7` |

Role-to-writes mapping is also documented in `docs/agent-os/agents.md:8-13`.

## 2. Delivery chain and where it stops

`scripts/wire-agents.sh:1-31` is the only installer, and it names exactly four delivery targets:

| Host | Path | Shape | Wired today | Evidence |
|---|---|---|---|---|
| Hub | `~/.agents/agents/<name>.md` | copy | yes, 4 files, byte-identical to repo | `diff -rq agents ~/.agents/agents` → empty |
| Claude Code | `~/.claude/agents/<name>.md` | symlink to hub | yes, 4 symlinks + 2 user-owned files | `ls -la ~/.claude/agents` |
| Cursor | `~/.cursor/agents/<name>.md` | symlink to hub | yes, 4 symlinks | `ls ~/.cursor/agents \| wc -l` → 4 |
| OpenCode | `~/.config/opencode/agents/<name>.md` | generated, `mode: subagent` | yes, 4 generated (marker present) + 2 user-owned | `head ~/.config/opencode/agents/repo-mapper.md` |
| Command Code | `~/.commandcode/agents/<name>.md` | generated, tools translated | yes, 4 generated + 2 user-owned | `head ~/.commandcode/agents/repo-mapper.md` → `tools: "*"`, `disallowedTools: edit_file, write_file` |
| Codex | `~/.codex/agents/` | not handled by the script | **no** - only 2 non-repo `.toml` agents | `ls ~/.codex/agents` → `comment-sicko.toml`, `poteto-agent.toml` |
| Pi | `~/.pi/agent/subagent-manager/agents/` | not handled by the script | **no** - manual, hand-transformed copies | `diff dotfiles/agents/implementer.md ~/.pi/agent/subagent-manager/agents/implementer.md` |

The Script covers claude, cursor, opencode and commandcode only (`scripts/wire-agents.sh:7-10`). Codex and Pi are outside the wiring contract, which is the single largest definition-drift risk in the ecosystem.

## 3. Pi agent ecosystem (the runtime that spawns subagents)

Pi is the only runtime here with a working spawn surface (`agent_spawn` tool, `pi-subagent-manager@1.9.0` in `home/.pi/agent/settings.json` packages). It reads `~/.pi/agent/subagent-manager/agents/`, which today holds 12 files:

| File | Kind | Model pin | Thinking | Evidence |
|---|---|---|---|---|
| `architect.yml` | overlay | `anthropic/claude-opus-5-5`, fallback `claude-opus-4-8` | high | `~/.pi/agent/subagent-manager/agents/architect.yml:2-5` |
| `coder.yml` | overlay | `commandcode/deepseek/deepseek-v4.1-flash`, fallback `…-flash-fast` | medium | `coder.yml:2-5` |
| `researcher.yml` | overlay | `commandcode/gpt-6.1-terra`, fallback `anthropic/claude-sonnet-5-5` | medium | `researcher.yml:2-5` |
| `reviewer.yml` | overlay | `anthropic/claude-sonnet-5-5`, fallback `claude-opus-5-5` | high | `reviewer.yml:2-5` |
| `tasker.yml` | overlay | `commandcode/deepseek/deepseek-v4.1-flash` | low | `tasker.yml:2-5` |
| `writer.yml` | overlay | `anthropic/claude-sonnet-5-5`, fallback `commandcode/claude-sonnet-5-5` | medium | `writer.yml:2-5` |
| `code-reviewer.md` | agent | inherits parent model | - | `head -6`, machine-local |
| `dotfiles-maintainer.md` | agent | inherits parent | - | machine-local copy, frontmatter differs from repo |
| `implementer.md` | agent | inherits parent | - | machine-local copy, frontmatter differs from repo |
| `security-auditor.md` | agent | inherits parent | - | machine-local |
| `test-engineer.md` | agent | inherits parent | - | machine-local |
| `web-performance-auditor.md` | agent | inherits parent | - | machine-local |

The repo tracks only the six `.yml` overlays (`dotfiles/home/.pi/agent/subagent-manager/agents/*.yml`); the six `.md` agents are untracked machine-local files. `docs/pi-harness/03-agent-orchestration.md:43-50` says so explicitly and explains the consequence: `.md` agents inherit the parent model, so model choice for them is uncontrolled.

The two shared names (`implementer`, `dotfiles-maintainer`) exist twice with different frontmatter shapes:

```
repo:  description: >-  (folded)  ... no tools key
pi:    description: "..." (inline) ... tools: { allow: [read, bash, edit, write, grep, find, ls] }
```

Evidence: `diff dotfiles/agents/implementer.md ~/.pi/agent/subagent-manager/agents/implementer.md`. The body text is identical; only the frontmatter was hand-transformed. No script produces this shape, so it re-drifts on every edit to `agents/`.

## 4. Portable pstack role taxonomy (agent-neutral, not Pi agents)

`portable-pstack/core/roles.yaml` defines 17 role ids with an effort ladder `[low, medium, high, xhigh, max]` (`roles.yaml:8-9`) and maps upstream pstack labels onto canonical names (`roles.yaml:12-22`). It deliberately contains no concrete model: adapters resolve models (`roles.yaml:1-6`).

Per-host pins diverge:

| Adapter | Sample pins | Evidence |
|---|---|---|
| `adapters/claude-code/models.yaml` | implementation → `sonnet`/high, judgment → `opus`/high, how_* → `sonnet`/`opus`, arenas → panel `[opus, sonnet]` | `models.yaml:6-22` |
| `adapters/command-code/models.yaml` | `xai/grok-4.7` for multiple roles | `models.yaml:7,11` |
| `adapters/generic`, `adapters/cursor`, `adapters/opencode` | present as adapter trees | `ls portable-pstack/adapters` |

So the same conceptual role runs on three different model families depending on the host, with no cross-host equivalence check in `make check` (`Makefile:194` covers lock/roles/scripts/docs/tests, not adapter pin equivalence).

## 5. Agents present at each host

| Host | Count | Repo roles | Non-repo agents | Form |
|---|---|---|---|---|
| `~/.agents/agents` | 4 | 4 | 0 | hub copies |
| `~/.claude/agents` | 6 | 4 (symlinks) | `comment-sicko.md`, `poteto-agent.md` | md |
| `~/.cursor/agents` | 4 | 4 (symlinks) | 0 | md symlinks |
| `~/.config/opencode/agents` | 6 | 4 (generated) | `comment-sicko.md`, `poteto-agent.md` | md |
| `~/.commandcode/agents` | 6 | 4 (generated) | `comment-sicko.md`, `poteto-agent.md` | md |
| `~/.codex/agents` | 2 | 0 | `comment-sicko.toml`, `poteto-agent.toml` | toml |
| `~/.pi/agent/subagent-manager/agents` | 12 | 2 (drifted) | 4 machine-local + 6 role overlays | yml + md |

`comment-sicko` and `poteto-agent` originate outside this repo: the pstack upstream tree (`portable-pstack/core/upstream/pstack/agents/poteto-agent.md`) and a machine-local Claude config. `docs/agent-os/agents.md:33-35` explains the coexistence rule (unmarked files are treated as user-owned and never overwritten).

## 6. Capability matrix

Requested roles from the brief, mapped to what exists:

| Requested role | Implemented as | Status | Evidence |
|---|---|---|---|
| Architect | Pi `architect` overlay (opus-5-5, high) | implemented for Pi only; no `.md` contract, no host rendering | `architect.yml:2-5`, absence in `agents/` |
| Coder | Pi `coder` overlay (deepseek-v4.1-flash) + repo `implementer` contract | partial - two parallel definitions, no shared source | `coder.yml`, `agents/implementer.md` |
| Researcher | Pi `researcher` overlay (gpt-6.1-terra → sonnet) | implemented for Pi only | `researcher.yml:2-5` |
| Reviewer | repo `reviewer` contract (wired to 5 hosts) + Pi `reviewer` overlay + machine-local `code-reviewer` | duplicated (3 definitions) | `agents/reviewer.md`, `reviewer.yml`, `~/.pi/.../code-reviewer.md` |
| Tasker | Pi `tasker` overlay (deepseek, thinking low) | implemented for Pi only | `tasker.yml:2-5` |
| Writer | Pi `writer` overlay (sonnet → CC sonnet) | implemented for Pi only | `writer.yml:2-5` |

Only `repo-mapper`, `implementer`, `reviewer`, `dotfiles-maintainer` are portable across hosts. Everything else is Pi-local.

## 7. How an agent is actually executed today (file-proven only)

| Runtime | Mechanism | Proof level |
|---|---|---|
| Pi | `pi-subagent-manager` extension reads role overlays and `.md` agents; spawned via the `agent_spawn` tool with a path identity | observed in this session (spawns succeeded for `commandcode/deepseek-*`, failed for `anthropic/*` because OAuth refresh token expired, and for `commandcode/gpt-6.1-terra` with 403 `MODEL_NOT_IN_PLAN`) |
| Claude Code | native subagents from `~/.claude/agents/*.md` | definition present; execution not exercised in this audit |
| Cursor | native subagents from `~/.cursor/agents/*.md` (symlinks to hub) | definition present; execution not exercised |
| OpenCode | `mode: subagent` agents in `~/.config/opencode/agents/` | definition present; execution not exercised |
| Command Code | agents with translated tool ids | definition present; execution not exercised |
| Codex | `~/.codex/agents/*.toml` custom agents | only 2 non-repo agents exist; the repo's 4 roles are not available there |

Model readiness is a separate problem from definition presence, and `docs/pi-harness/03-agent-orchestration.md:36-41` warns about it: "A model can be in the catalog and still have no credentials. Verify with a real request, not `pi auth check`." This audit confirms the warning twice over:

- `anthropic` credentials failed with `invalid_grant / Refresh token expired` (`~/.pi/agent/auth.json` `.anthropic.expires` = 1795720363736 ms, earlier than the audit time).
- `commandcode/gpt-6.1-terra` is in the catalog (`~/.pi/agent/commandcode-models.json`) and in `researcher.yml`, but the plan refuses it with HTTP 403 `MODEL_NOT_IN_PLAN`.

Two of six Pi role overlays (`architect`, `researcher` first choice, `reviewer`, `writer` first choice) therefore cannot resolve on this machine right now. An `agent_spawn` of type `researcher` fails outright; `architect` would too.

## 8. Findings

| # | Finding | Status | Evidence |
|---|---|---|---|
| A1 | Four canonical roles are wired mechanically to 5 destinations with an ownership marker and pruning | implemented | `scripts/wire-agents.sh:1-31,56,87-95` |
| A2 | Codex and Pi receive no mechanical wiring; Pi copies are hand-transformed and already differ from the repo | partial | `diff dotfiles/agents/implementer.md ~/.pi/.../implementer.md` |
| A3 | Six Pi role overlays carry model pins that are not portability-checked and are partly unusable (expired Anthropic OAuth, plan-refused gpt-6.1-terra) | configured-not-operational | `researcher.yml:2-5`, `~/.pi/agent/auth.json`, 403 error at spawn |
| A4 | Reviewer logic exists in three places (`agents/reviewer.md`, Pi `reviewer.yml`, Pi `code-reviewer.md`) with different write permissions | duplicated | `reviewer.yml:2`, `agents/reviewer.md:6-10`, `code-reviewer.md` frontmatter allows edit |
| A5 | No agent declares cost, token budget, timeout or concurrency limits; only thinking level | missing | all 12 Pi files, 4 repo files |
| A6 | No agent has a health check, version field, or last-verified timestamp | missing | same files |
| A7 | Non-repo agents (`comment-sicko`, `poteto-agent`) coexist on 5 hosts with no registry entry anywhere | unknown | `ls` of each host dir, `docs/agent-os/agents.md:33-35` |

## Open questions / unverified

- Whether Claude Code, Cursor, OpenCode and Command Code actually load these agent files at runtime (no session was started to prove it).
- Whether `~/.codex/config.toml` supports a project-level agents directory that would let `wire-agents.sh` target Codex (not investigated).
- Which of the 6 machine-local Pi agents the author still uses; no usage data was inspected here (session logs were not parsed in this slice).
