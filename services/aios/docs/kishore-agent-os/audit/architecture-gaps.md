# Architecture gaps - capability matrix and what it forces on the design

Phase 0 synthesis. `audit/integration-gaps.md` covers configured-vs-operational issues; this file
answers two questions: what capability exists today across the 14 discovery dimensions, and what do
the 12 proposed architecture components have to look like given those gaps.

Audit date 2026-11-29. Repo HEAD `12ad741` = `origin/main`. Evidence column points at the slice
document that carries the file:line proof.

## 1. Discovery dimensions, one row each

| # | Dimension | State today | Status | Evidence |
|---|---|---|---|---|
| 1 | Installed AI coding applications | 7 runtimes usable as CLIs: pi 1.7.0, claude 2.1.330, codex 0.171.0, opencode 2.3.2, commandcode 1.93.0, cursor 3.32.10, gemini 0.43.0. Kiro, Windsurf, Aider absent | implemented | `runtime-inventory.md` section 1 |
| 2 | Agent runtimes | All 7 expose non-interactive modes (`pi -p`, `claude --print`, `codex exec`, `opencode run`, `commandcode -p`, `cursor agent -p`, `gemini -p`) | implemented | `runtime-inventory.md` section 1 |
| 3 | Agent definitions | 4 canonical (`agents/*.md`) wired to 5 hosts; 12 live Pi subagents; `portable-pstack` role taxonomy | implemented but duplicated | `agent-inventory.md` sections 1-2 |
| 4 | Subagent configurations | Per-host models pinned in `~/.pi/agent/subagent-manager/agents/*.yml`, `portable-pstack/adapters/*/models.yaml`, host agent dirs; no single source | duplicated | `agent-inventory.md` section 3 |
| 5 | Model-provider configuration | 9 providers configured in `~/.pi/agent/auth.json`; **most credentials were dead on the audit date** (anthropic OAuth expired, google 401, opencode 401, openai/xai expired, commandcode plan-restricted, deepseek working) | partial (broken) | `integration-gaps.md` section 2 |
| 6 | MCP servers | Defined in `mcp/servers.json`, installed to each host; drift matrix produced; reachability never tested | partial | `mcp-inventory.md` |
| 7 | Available skills | 645 installed skill dirs across 13 hosts, hub at `~/.agents/skills`; sanitization + quarantine implemented | implemented | `skill-inventory.md` sections 1-2 |
| 8 | Memory implementations | 8 mechanisms: claude-mem (SQLite+FTS5, 1357 observations), graft, trail, headroom (0 memories), codegraph, code-review-graph, 4 raw session stores, `docs/project-intelligence/` | duplicated, no authority | `memory-inventory.md` section 1 |
| 9 | Workflow orchestration tools | `firstmate` (dormant), `gnhf` (manual overnight loops), `no-mistakes` (PR validation daemon), pi subagent-manager | partial | `automation-inventory.md` section 1 |
| 10 | Background process supervisors | launchd: `no-mistakes` daemon, `herdr` remote-control daemon; pi background-monitor (session scoped) | partial | same |
| 11 | CLI tools | graft 0.30.1, gnhf 0.1.53, treehouse 3.1.8, gh-axi 0.1.52, herdr 0.9.1, lavish-axi, kimchi | implemented | `runtime-inventory.md` section 1 |
| 12 | AI-native application integrations | None. Nothing outside the agent CLIs is integrated; every external app is a separate credential in a separate UI | missing | `application-inventory.md` |
| 13 | Existing scheduling | No agent scheduler. `crontab` empty; no launchd label starts an agent. Vercel cron is referenced only inside the analysed video, not on this machine | missing | `automation-inventory.md` section 3 |
| 14 | Event and monitoring systems | No event bus, no websocket/SSE, no metrics, no alerting. Logs are per-runtime files | missing | `automation-inventory.md` section 3, `memory-inventory.md` section 1 |

## 2. The 12 proposed components against what exists

| Component | Reuse | Build | Why |
|---|---|---|---|
| A. Mission Control frontend | Design direction only (VoltAgent-style dark tokens) | Yes - new | No web UI exists in the ecosystem (`herdr` is a terminal TUI, not a control plane) |
| B. Control plane API | Nothing | Yes - new | No service is running that owns task state |
| C. Agent registry | `agents/*.md`, `portable-pstack/core/roles.yaml`, per-host yml | Thin read-through registry + generated index | Definitions already exist and are authoritative; the registry must not become a second source |
| D. Runtime adapter system | 7 runtimes, all headless-capable | Yes - 1 adapter per runtime over a common contract | Proven entry points exist; nothing wraps them |
| E. Task and workflow engine | `gnhf`/`no-mistakes` for inspiration only | Yes - new, Postgres-backed | No durable task or run state anywhere |
| F. Intelligence and memory layer | claude-mem (FTS5), graft, session stores, `video-knowledge` libraries | New index that points at them, not a new store | 8 parallel stores; adding a 9th worsens the problem |
| G. Application discovery registry | Nothing | New, seeded from the video analysis + machine inventory | Dimension 12 is empty today |
| H. Skills and MCP registry | `skills/upstream-lock.json`, `mcp/servers.json`, `skills-audit.py` | New read model + health | Definitions exist; capability metadata (`inputs`, permissions, cost) does not |
| I. Prompt registry | Nothing; prompts live in skills, `AGENTS.md`, and now the reconstructed video prompt | New, small | No prompt versioning or reuse surface |
| J. Event and observability layer | Structured logs only | New: Postgres outbox + SSE | Nothing to extend |
| K. Approval and security engine | Runtime permission prompts, `sanitize-skills.py`, `check-secrets.sh` | New gate service; reuse the scanners | Approvals exist per-tool-call with no record (`security-audit.md` S-02, S-05) |
| L. Persistent data layer | Postgres 18 client installed, no server running for this purpose | New database | Single durable system of record is the core gap |

## 3. Constraints the audit imposes on the architecture

1. **One source of truth for definitions.** `dotfiles` owns agent/skill/MCP/pstack definitions
   (`docs/agent-os/README.md`). The control plane must ingest them read-only and store only
   *runtime* state. Any write-back belongs in the repo, through the repo's own scripts.
2. **Provider health is part of the model.** Four of the nine providers failed on the audit date.
   Adapters need `capabilities`, `auth_state`, and `last_health_check` per provider, and runs must
   fail fast with a typed error, not a hung subprocess.
3. **Model choice cannot be hard-coded.** `commandcode` refused `gpt-6.1-terra` with
   `403 MODEL_NOT_IN_PLAN` while accepting deepseek models; anthropic OAuth expired mid-audit. The
   agent registry stores model *preferences with fallbacks*, exactly as
   `~/.pi/agent/subagent-manager/agents/*.yml` already does.
4. **Vision and OCR are separate capabilities.** The orchestrating model of this session had no
   image input; the working path was headless `pi` + `deepseek/deepseek-flash` (vision) plus Apple
   Vision OCR. A "look at this screenshot" task must be routable to a vision-capable model and must
   degrade to OCR text rather than silently inventing content.
5. **Isolation is already solved; reuse it.** `treehouse` gives up to 16 pre-warmed worktrees
   (`home/.config/treehouse/config.toml`). Do not build a second worktree manager.
6. **Do not add infrastructure that nothing justifies.** No Kafka, no Kubernetes, no Redis, no
   Temporal for the MVP: there is no stream volume and no workflow history to migrate. Postgres plus
   a transactional outbox covers the event model described in the brief.
7. **Security posture is weaker than the brief assumes.** `~/git` is trusted repo-wide, unattended
   shell is the default, `check-secrets.sh` skips executable files, and untrusted content reaches
   the same context that holds shell authority (`security-audit.md` S-01..S-06). The approval engine
   is not a nicety; it is the compensating control.

## 4. Capability matrix for the six existing roles

| Role | Definition | Wired to hosts | Model available at audit time | Status |
|---|---|---|---|---|
| Architect | `~/.pi/agent/subagent-manager/agents/architect.yml` (opus-5-5, opus-4-8 fallback) | pi only | failed during the audit (anthropic OAuth expired), **works after the user re-authenticated**: `claude-opus-5-5` and `claude-sonnet-5-5` both reply | implemented |
| Coder | `coder.yml` | pi only | yes (commandcode deepseek-v4.1-flash) | implemented |
| Researcher | `researcher.yml` | pi only | **was** commandcode/gpt-6.1-terra -> 403; changed on 2026-11-29 to `commandcode/deepseek/deepseek-v4.1-flash` | implemented after fix |
| Reviewer | `reviewer.yml` (anthropic sonnet-5-5) | pi; plus `agents/reviewer.md` on 5 hosts | works after re-authentication; verified by a real reviewer spawn on 2026-11-29 | implemented |
| Tasker | `tasker.yml` (deepseek-v4.1-flash) | pi only | yes | implemented |
| Writer | `writer.yml` (anthropic sonnet-5-5) | pi only | same credential as reviewer, so works after re-authentication; not exercised in this session | implemented (unexercised) |

Verified by launching each type during this audit: the three anthropic-backed types failed with
`OAuth refresh failed for anthropic ... Refresh token expired`; the commandcode researcher failed
with `403 MODEL_NOT_IN_PLAN` before the fix (`integration-gaps.md` section 2). The user then
re-authenticated anthropic and openai-codex, and the reviewer type was re-verified by a real spawn.
The lesson stands: credential state changed twice in one session, which is why provider health is
modelled as data in `architecture/contracts.md` section 1.

## 5. Consequences for the build order

- Phase 1 should end with a contract set that includes **provider health** and **model fallback**,
  not just task state.
- Phase 2's first vertical slice must be able to complete with one working provider. Today that is
  commandcode deepseek; the design should not assume anthropic is reachable.
- The mission-control UI should show auth/provider state as a first-class panel, because that is
  the failure mode that silently stops work.
- Application discovery (component G) has no incumbent, so it is additive rather than a migration.

## Open questions / unverified

- Whether `claude --print`, `codex exec`, `cursor agent -p` and `opencode run` can be constrained to
  a working directory and a tool allowlist from the command line. The flags exist, the enforcement
  was not tested (starting a session was out of scope for a read-only audit).
- Whether MCP servers in `mcp/servers.json` actually start on this machine. Never invoked.
- Real per-provider rate limits and cost per model; `models-store.json` carries catalog prices, not
  spend.
