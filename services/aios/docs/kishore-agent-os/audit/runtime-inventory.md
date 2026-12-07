# Runtime inventory

Audit date: 2026-11-29. Which agent runtimes are installed, what they are configured with, whether they can be driven non-interactively (the property a control plane needs), and which of them actually work right now.

## Scope and method

```
command -v <tool> ; <tool> --version ; <tool> --help | head
file -b $(command -v <tool>)            (arch/exec of the binary)
ls ~/.pi/agent ; ~/.claude ; ~/.codex ; ~/.config/opencode ; ~/.commandcode ; ~/.cursor
python3 -c 'json.load(open("~/.pi/agent/auth.json"))'   (expiry only, no values printed)
python3 -c 'json.load(open("~/.pi/agent/models-store.json"))'  (model ids + declared input modalities)
```

No runtime was started interactively. Two credential findings were produced by making real headless requests, and those are labelled as such. Stderr text is quoted; no secret value is reproduced anywhere in this document.

## 1. Installed runtimes

| Runtime | Path | Version | Binary | Non-interactive entry point (verified from `--help`) | Subagents | Evidence |
|---|---|---|---|---|---|---|
| Pi | `/Users/kishore/.local/bin/pi` | 1.7.0 | node script | `pi -p/--print`, plus `--mode json\|rpc`, `--session-id`, `--no-session`, `--provider/--model` | yes - `pi-subagent-manager@1.9.0` | `pi --help`; `~/.pi/agent/settings.json` `.packages` |
| Claude Code | `/opt/homebrew/bin/claude` | 2.1.330 | arm64 Mach-O | `claude --print`, `--output-format text\|json\|stream-json`, `--json-schema` | yes - `~/.claude/agents/*.md` | `claude --help` |
| Codex | `/Users/kishore/.local/bin/codex` | 0.171.0 | node script | `codex exec [PROMPT]` (`exec` = "Run Codex non-interactively"), `codex exec review`, `codex exec resume` | partial - `~/.codex/agents/*.toml` custom agents | `codex --help`, `codex exec --help` |
| OpenCode | `/Users/kishore/.local/bin/opencode` | 2.3.2 | arm64 Mach-O | `opencode run [message]`, `--prompt` | yes - `~/.config/opencode/agents/` | `opencode --help` |
| Command Code | `/Users/kishore/.local/bin/commandcode` | 1.93.0 | node script | `commandcode -p/--print [query]`, `--output-format text\|json` (NDJSON) | yes - `~/.commandcode/agents/` | `commandcode --help` |
| Cursor | `/opt/homebrew/bin/cursor` | 3.32.10 | shell wrapper | `cursor agent -p/--print`, `--output-format text\|json`, `--api-key`/`CURSOR_API_KEY` | yes - `~/.cursor/agents/` | `cursor agent --help` |
| Gemini CLI | `/usr/local/bin/gemini` | 0.43.0 | node script | `gemini -p/--prompt` ("headless mode") | unknown | `gemini --help` |
| Kiro | not installed | - | - | - | - | `command -v kiro` → MISSING |
| Windsurf | not installed | - | - | - | - | `command -v windsurf` → MISSING |
| Aider | not installed | - | - | - | - | `command -v aider` → MISSING |
| Firstmate | CLI not on PATH (repo at `/Users/kishore/git/firstmate`) | - | - | - | - | `command -v firstmate` → MISSING |

Supporting tooling that is installed and is *not* an agent runtime but is part of the execution layer:

| Tool | Version | Role | Evidence |
|---|---|---|---|
| `graft` | 0.30.1 | repo context graph + MCP server | `graft --version`, `mcp/servers.json` `.servers.graft` |
| `gnhf` | 0.1.53 | overnight autonomous runs | `gnhf --version` |
| `treehouse` | 3.1.8 | isolated git worktrees | `treehouse --version` |
| `gh-axi` | 0.1.52 | GitHub-native workflows | `gh-axi --version` |
| `herdr` | 0.9.1 | launcher/supervisor for the agent CLIs | `herdr --version`, `scripts/install-agent-clis.sh:2` "install/refresh the agent CLIs herdr launches" |

## 2. Per-runtime configuration

| Runtime | Config file | Model selection | Other declared state | Evidence |
|---|---|---|---|---|
| Pi | `~/.pi/agent/settings.json` | `defaultProvider: anthropic`, `defaultModel: claude-opus-5-5` | 10 pinned packages, compaction on, 3 extensions with settings dirs | `settings.json` keys; `home/.pi/agent/settings.json` tracked |
| Pi models | `~/.pi/agent/models-store.json`, `commandcode-models.json` | 8 provider catalogs, 105 Command Code models | modality declared per model (`text`/`image`) | json inspection |
| Claude Code | `~/.claude/settings.json` | `model: claude-opus-5-5`, `env.ANTHROPIC_DEFAULT_{OPUS,SONNET,HAIKU}_MODEL` | `permissions`, `hooks`, `mcpServers`, `enabledPlugins`, `skipDangerousModePermissionPrompt` | json inspection |
| Codex | `~/.codex/config.toml` | `model = "gpt-6-astra"`, `model_reasoning_effort = "low"` | TUI availability cache | `config.toml:1-2` |
| OpenCode | `~/.config/opencode/opencode.jsonc` | `"model": "claude-sonnet-4-5"` | plugins dir, node_modules, `secrets/` | `opencode.jsonc:5` |
| Command Code | `~/.commandcode/config.json` | `provider: command-code`, `model: deepseek/deepseek-v4.1-flash-fast`, `reasoningEffort`, `imageVisionEnabled` | hooks, trusted-hooks, zero-data-retention | json inspection |
| Cursor | `~/.cursor/cli-config.json`, `~/.cursor/agents/`, `~/.cursor/mcp.json` | not stated in inspected keys | ACP sessions, computer-use sidecar, ai-tracking | `ls ~/.cursor` |
| Gemini CLI | not inspected | unknown | unknown | - |

## 3. Credential readiness (measured, not assumed)

`~/.pi/agent/auth.json` provider entries, expiry only:

| Provider | Type | Expiry | State at audit time |
|---|---|---|---|
| anthropic | oauth | 2026-11-27 00:42 | EXPIRED |
| openai-codex | oauth | 2026-11-27 18:43 | EXPIRED |
| openai | oauth | 2026-11-24 16:38 | EXPIRED |
| xai | oauth | 2026-11-04 13:03 | EXPIRED |
| commandcode | oauth | 2036-10-29 21:18 | valid |
| google | key | - | key present, rejected by the API (below) |
| opencode / opencode-go | key | - | keys present, rejected (below) |
| deepseek | key | - | works (below) |

Real requests made during this audit:

| Probe | Result | Meaning |
|---|---|---|
| `agent_spawn` type `reviewer` (anthropic/claude-sonnet-5-5) | `OAuth refresh failed … invalid_grant … Refresh token expired` | every Anthropic-pinned role is unusable |
| `agent_spawn` type `researcher` (commandcode/gpt-6.1-terra) | `403 MODEL_NOT_IN_PLAN` | the model is catalogued and pinned in `researcher.yml`, but the plan refuses it |
| `pi -p --provider google --model gemini-3.5-flash @frame.jpg` | `401 API key not valid … ACCESS_TOKEN_TYPE_UNSUPPORTED` | Google key is not usable as an API key |
| `pi -p --provider opencode --model opencode/claude-sonnet-4-5` | `401 Invalid credential` | OpenCode credential rejected |
| `pi -p --provider opencode-go --model opencode-go/claude-haiku-5-5` | `401 api_key_expired` | OpenCode Go key expired |
| `pi -p --provider deepseek --model deepseek/deepseek-flash @frame.jpg` | answered with text read from the image | working, and multimodal |

Consequence: the only verified-working model access on this machine is `commandcode` (deepseek family) and `deepseek` (key). Everything requiring Anthropic, OpenAI, xAI or Google fails. `docs/pi-harness/03-agent-orchestration.md:36-41` predicted exactly this failure mode and prescribes a real request as the only valid check; that prescription is honoured here and the check currently fails for 4 of 6 credential classes.

## 4. Runtime x capability matrix

| Runtime | Installed | Config present | Headless | Subagent defs | Wired by dotfiles | Verified working today |
|---|---|---|---|---|---|---|
| Pi | yes 1.7.0 | yes | yes (`-p`, `--mode json`) | yes (12 files) | partially (`home/.pi/agent/*`, 6 yml overlays) | yes for commandcode/deepseek; no for anthropic, google, opencode* |
| Claude Code | yes 2.1.330 | yes | yes (`--print`) | yes (6) | yes (`wire-agents.sh`, symlinks) | no - Anthropic OAuth expired |
| Codex | yes 0.171.0 | yes | yes (`codex exec`) | 2 non-repo toml | no | unverified (openai-codex OAuth expired by timestamp) |
| OpenCode | yes 2.3.2 | yes | yes (`run`) | yes (6) | yes (generated) | unverified - provider key rejected in Pi, native auth not tested |
| Command Code | yes 1.93.0 | yes | yes (`-p`) | yes (6) | yes (generated) | yes for deepseek models via Pi; native CLI not exercised |
| Cursor | yes 3.32.10 | yes | yes (`agent -p`) | yes (4 symlinks) | yes | unverified |
| Gemini CLI | yes 0.43.0 | not inspected | yes (`-p`) | unknown | no | no - Google key rejected |
| Kiro / Windsurf / Aider | no | - | - | - | - | n/a |

`*` OpenCode and OpenCode Go keys were rejected when used through Pi's provider registry; whether the native `opencode` CLI authenticates is a different code path and was not run.

## 5. What this means for a control plane

- There is no single API surface across runtimes: each has its own headless flag, its own output schema (text, json, JSONL/NDJSON, stream-json) and its own session model (`--session-id` in Pi, `exec resume` in Codex, `--continue` in Claude, `~/.opencode` server sessions). A runtime adapter layer is mandatory, not stylistic.
- Model resolution is three-layered and inconsistent: repo role overlays (`*.yml`), pstack adapter maps (`models.yaml`), and per-runtime config defaults (`settings.json`, `config.toml`, `opencode.jsonc`, `config.json`). None of them cross-validate.
- Credential expiry is invisible until an invocation fails. Four of six OAuth classes are expired here and the failure surfaces only at spawn time.
- `herdr` already exists as a launcher/isolation layer for these CLIs, and `treehouse` already provides isolated worktrees. A new orchestration layer must sit above them rather than duplicating them.

## 6. Findings

| # | Finding | Status | Evidence |
|---|---|---|---|
| T1 | Seven agent runtimes install, six with headless modes; Pi, Claude, Codex, OpenCode, Command Code, Cursor, Gemini | implemented | section 1 |
| T2 | Anthropic, OpenAI, xAI, Google and OpenCode credentials are unusable; only Command Code (deepseek) and DeepSeek keys work | configured-not-operational | section 3 probes |
| T3 | Pi role overlays pin models that the current plan refuses (`gpt-6.1-terra`) - catalog presence is treated as availability | partial | `researcher.yml:2-5`, 403 `MODEL_NOT_IN_PLAN` |
| T4 | Output contracts differ per runtime (text / json / NDJSON / stream-json) with no normalisation layer | missing | section 1 flags |
| T5 | Codex has no repo-managed agents and no wiring target in `wire-agents.sh` | missing | `scripts/wire-agents.sh:7-10`, `ls ~/.codex/agents` |
| T6 | Kiro and Windsurf are referenced in the brief but not installed; firstmate has no CLI on PATH | missing | `command -v` results |
| T7 | Agent launcher (`herdr`) and worktree isolation (`treehouse`) already exist and are the correct substrate | implemented | section 1 supporting tooling |

## Open questions / unverified

- Native auth state of `opencode`, `codex`, `cursor` and `gemini` CLIs (only the Pi provider registry path was exercised).
- Whether `gemini` has a config directory that could be wired by the dotfiles repo.
- Token/cost accounting surfaced by each runtime (no runtime was run long enough to emit usage data in this slice).
