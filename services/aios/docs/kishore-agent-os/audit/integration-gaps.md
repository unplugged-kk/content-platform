# Integration gaps - what is configured but not operational

Synthesis of the Phase 0 audit. Every row points at a slice document in this directory and, where
the underlying fact is a file or a command, at the original evidence. Status vocabulary:
implemented | partial | configured-not-operational | installed-unused | duplicated | deprecated |
missing | unknown.

Audit date 2026-11-29. Repo HEAD `12ad741` = `origin/main`. Nothing in `$HOME` or the dotfiles repo
was modified by this audit; the one pre-existing working-tree change
(`home/.pi/agent/settings.json`, Pi extension bookkeeping) was left alone.

## 1. The headline gap

The dotfiles repo is a **definition and installation layer**. It states this itself:

> "This is a set of definitions and the scripts that install them. It is not a scheduler, a task
> store, or a worker supervisor" - `dotfiles/docs/agent-os/README.md:40-42`

Everything the proposed control plane needs - durable task state, run history, approvals, cost
records, schedules, cancellation, health - is absent by design. The gap is not missing tooling, it
is missing **state**.

| Capability the Agent OS needs | Present today | Status | Evidence |
|---|---|---|---|
| Canonical agent, skill, MCP definitions | Yes, all defined and installed by scripts | implemented | `audit/repository-inventory.md` |
| Durable task store | None | missing | `docs/agent-os/README.md:40-42`; no database in any host config |
| Run lifecycle + history | Raw transcripts only (`~/.pi/agent/sessions` 80 files/106 MB, `~/.claude/projects` 375 files/495 MB, `~/.codex/sessions` 66 files, `~/.commandcode/sessions` 90 files) | partial (write-only logs) | `audit/memory-inventory.md` section 1 |
| Cross-runtime search over those transcripts | grep and ripgrep only, no index | missing | same |
| Approval gates | Runtime prompts only, per tool call, no record | partial | `audit/security-audit.md` S-02 |
| Scheduling | launchd daemons for unrelated tools (`herdr`, `no-mistakes`); no agent scheduler | partial | `audit/automation-inventory.md` section 1 |
| Cancellation / stop of a running agent | Per-runtime only (`pi` subagent stop, process kill) | partial | `audit/runtime-inventory.md` |
| Cost tracking | None; provider dashboards only | missing | `audit/memory-inventory.md`, `audit/automation-inventory.md` section 3 |
| Notifications out of a run | None wired to agent events | missing | `audit/automation-inventory.md` section 3 |
| Health / liveness of runtimes | None | missing | `audit/runtime-inventory.md` |
| Unified memory read/write path | 8 separate stores, none authoritative | duplicated + missing | `audit/memory-inventory.md` section 1, 3 |

## 2. Credentials and provider access are the sharpest operational gap

The ecosystem advertises many runtimes. On this machine, most of the credentials failed during the
audit. This was found by making real (cheap, read-only) requests, not by reading config. **Anthropic
and OpenAI Codex were re-authenticated by the user after the audit; the table records both states so
the failure mode stays visible.**

| Provider / runtime | Declared | Verified state at audit time | Evidence |
|---|---|---|---|
| anthropic (OAuth) | 18 models including `claude-opus-5-5`, `claude-sonnet-5-5` | expired during the audit (`invalid_grant / Refresh token expired`, which killed 2 subagent launches and both vision probes); **re-authenticated afterwards, verified `pi -p --provider anthropic --model anthropic/claude-sonnet-5-5` and `anthropic/claude-opus-5-5` both reply** | `~/.pi/agent/auth.json` `.anthropic.expires`; probe runs captured in this session |
| openai / openai-codex (OAuth) | 42 + 10 models | `openai` still past expiry; `openai-codex` re-authenticated (valid ~240 h) and answers, but a ChatGPT-account Codex refuses some model ids (`gpt-5.5-codex` -> "not supported when using Codex with a ChatGPT account") | `~/.pi/agent/auth.json`; probe run in this session |
| xai (OAuth) | `grok-4.7` etc. | expired | same |
| google (API key) | 24 models | **401 API key not valid** on a real call | probe run in this session |
| opencode, opencode-go (API keys) | 85 + 31 models | **401 invalid credential / api_key_expired** | probe run in this session |
| commandcode (OAuth, valid) | plan-restricted subset | `gpt-6.1-terra` refused with **403 MODEL_NOT_IN_PLAN**; `deepseek` models work | subagent launches + probe runs |
| deepseek (API key) | `deepseek-flash` (declares `image` input) | **works**, and is the only vision-capable credential that answered | probe run in this session |

Verified at 2026-11-29 for the design consequence: credential state changes under you, which is the
whole argument for health-as-data in `architecture/contracts.md` section 1.

Consequence for the design, not just for the audit: a runtime adapter must treat "configured" and
"usable" as different states and expose auth health per provider. Four of the six agent types
declared in `~/.pi/agent/subagent-manager/agents/` route to anthropic or commandcode models and
were **not runnable** at audit time (`architect`, `reviewer`, `writer` -> anthropic; `researcher` ->
commandcode/gpt-6.1-terra). Two of my four first-attempt audit subagents died on
`MODEL_NOT_IN_PLAN`; the second attempt ran on deepseek.

## 3. Configured but not operational

| Thing | Claim | Reality at audit time | Evidence |
|---|---|---|---|
| `firstmate` multi-agent crew orchestrator | referenced by `home.nix:183` as installed at `~/git/personal/firstmate` | clone exists at `/Users/kishore/git/firstmate`, expected path absent; no CLI on `PATH` | `audit/automation-inventory.md` section 1 |
| `headroom` memory | memory sub-system with scopes | "Total Memories: 0" - installed, never used | `audit/memory-inventory.md` section 1 |
| `codegraph` | symbol/call graph index | 294 MB installed, no evidence of use | same |
| `code-review-graph` | per-repo graph | one repo indexed (dotfiles, 16.9 MB) | same |
| `graft` in the new project dir | repo index | `/Users/kishore/git/aios/graft` holds only a cache dir, 3 nodes | same |
| Kiro, Windsurf, Aider | listed in the brief's inspection surface | not installed on this machine | `audit/runtime-inventory.md` |
| Gemini CLI | installed, 0.43.0 | works as a CLI; its API key for `pi` is invalid, so it is not usable as a `pi` provider | `audit/runtime-inventory.md` + this session's probe |

## 4. Duplication that a registry must absorb

| Duplicated thing | Extent | Evidence |
|---|---|---|
| Agent role definitions | 4 canonical in `dotfiles/agents/`, mirrored to 5 hosts; plus 12 live Pi subagents; plus `portable-pstack` role taxonomy with 20+ role ids | `audit/agent-inventory.md` |
| Model pins per role | `portable-pstack/adapters/*/models.yaml` + `~/.pi/agent/subagent-manager/agents/*.yml` + provider configs | same |
| Memory / context stores | 8 mechanisms, 3 of them full transcript logs | `audit/memory-inventory.md` |
| Skill directories | 645 installed skill dirs; 336 locally authored, rest from pinned upstream repos | `audit/skill-inventory.md` section 2 |
| Code-context indexing | `graft`, `trail`, `codegraph`, `code-review-graph` all build per-repo graphs | `audit/memory-inventory.md` |
| Mission-control surface | `herdr` (terminal mission control, launchd remote daemon), `lavish-axi` HTML artifacts, `pi` TUI | `audit/automation-inventory.md` |

## 5. Missing with no partial substitute

- A single task identity that survives process restart across all runtimes.
- An event stream that a UI can subscribe to (no websocket/SSE anywhere in the stack).
- Structured logging of agent runs (runtimes log to their own session files).
- Per-run scoped credentials (`audit/security-audit.md` S-02, S-07).
- An artifact store (outputs live in whatever directory the agent wrote).
- A knowledge index that spans video/topic/notebook material; `skills/video-knowledge` produces a
  self-contained library per topic with no cross-topic search.
- Approval records for anything that sent, posted, published or spent.

## 6. What this means for the build order

1. Do not build a second skill system, memory system, or agent definition store. Read
   `dotfiles` and `portable-pstack` as the source of truth; the control plane registers them.
2. Build the durable state first (task, run, event, approval, artifact, cost). It is the only
   thing with no existing implementation.
3. Treat provider auth as first-class state with a health check, because half the fleet was dead
   on the audit date.
4. Make the runtime adapter contract tolerant of "installed, configured, not usable".

## 7. Findings from the completed audit slices that belong in the same list

These arrived with the slice close-outs and are recorded here so one document owns "configured, not
operational". Each points at the slice that carries the proof.

| Finding | Why it matters | Evidence |
|---|---|---|
| The Pi runtime has **no MCP servers configured at all**: `pi mcp list` -> "No MCP servers configured", while claude, commandcode, cursor, opencode, codex, kimchi and grok each carry 5+ | the runtime that owns the orchestration extensions cannot call graft, codegraph, claude-mem or headroom | `audit/mcp-inventory.md`; command run 2026-11-29 |
| Codex's MCP config has drifted outside the drift checker: 11 `[mcp_servers.*]` tables vs 5 in the manifest, `codegraph` missing, 7 unmanaged extras | the manifest is not the whole truth on that host, and `scripts/agents:36-49` never looks there | `audit/mcp-inventory.md` |
| `~/.codex/config.toml` holds a literal `AGENTKEY_API_KEY`, which the repo's own rule forbids in the manifest (`scripts/agents:31`) | a credential in a config file outside the repo, outside the repo's scanner | `audit/mcp-inventory.md`, `audit/security-audit.md` |
| The intended orchestrator is not runnable: `~/.local/bin/hermes` execs `~/.hermes/hermes-agent/.hermes/bin/hermes`, which does not exist | the role the video's architecture assigns to the team runner has no binary | `audit/application-inventory.md` |
| `FIRSTMATE_HOME` points at `~/git/personal/firstmate`, which does not exist; the clone is at `/Users/kishore/git/firstmate` | the `fm` alias is dead and `scripts/update-tools.sh` silently skips firstmate | `audit/automation-inventory.md` |
| Two hook scripts the committed Claude settings call (`herdr-agent-state.sh`, `helpers/graft-hooks.cjs`) are not tracked in the repo | a repo rewrite loses unmanaged state that hooks depend on | `audit/automation-inventory.md` |
| `~/.claude/settings.json` on disk is not the repo copy (`agents doctor` WARN) | a rebuild clobbers plugin, hook and permission settings | `audit/skill-inventory.md` |
| The installed hub copy of `skills/video-knowledge` is behind the working tree (this session's 2 FPS work is not synced) | users of the skill get the old sampler until `scripts/sync-skills.sh` runs | `git status` in `dotfiles`; `diff -rq skills/video-knowledge ~/.agents/skills/video-knowledge` |
| **T3 Code v0.1.13 is installed and running** (`127.0.0.1:3773`, `~/.t3` 999 MB) and already hosts a durable workflow + approval + event model, behind a Labs flag | the control plane this project intends to build partially exists; a build-vs-integrate decision is required first | `t3 --help`, `t3 workflow --help`, `~/.t3/userdata/statev2.sqlite` tables; see `architecture/decision-log.md` D-009 |
| 336 of 645 installed skills are locally authored and outside any pin; 116 have no textual trace in 620 MB of session logs | the registry has to state provenance and usage, not just presence | `audit/skill-inventory.md` sections 2 and 5 |

## 8. Two live security exposures, independent of this project

Both are inherited from the current machine state and are already listed in `security-audit.md`; they
are repeated here because they are the conditions this new software must not amplify.

1. **S-01, high:** `~/.pi/agent/trust.json` is `{"/Users/kishore/git": true}` and
   `~/.commandcode/trusted-hooks.json` has the same parent entry - any repo cloned under `~/git`
   runs its hooks unprompted with full user authority.
2. **S-02, high:** unattended shell is the default (`opencode.jsonc` allows `shell:*`, `claude`
   `acceptEdits` + `skipDangerousModePermissionPrompt`, `home.nix:57,59` aliases bound to
   `--dangerously-skip-permissions` / `--full-auto`), guarded only by literal string prefixes
   (`"rm -rf *"`, `"sudo *"`) that `rm -fr` and `/bin/rm` both pass.
