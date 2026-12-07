# Application inventory

Installed AI applications, CLIs and their integration surfaces, for the Kishore Agent OS audit (Phase 0).
Slice B. Investigated 2026-11-29. Versions are what `<binary> --version` printed on this host.

## Scope and method

| Command | Purpose |
|---|---|
| `ls /Applications` (60 entries) | GUI applications actually installed |
| `command -v <tool>` + `<tool> --version` | which CLIs exist and at what version |
| `ls ~/.local/bin` (92 entries), `ls /opt/homebrew/bin` (filtered) | CLI surface on the session PATH |
| `grep` over `dotfiles/scripts/install-agent-clis.sh`, `install-t3.sh`, `bootstrap.sh` | what the repo installs and why |
| `<tool> --help` | headless/programmatic flags quoted below; nothing was executed beyond `--help`/`--version` |

Nothing was installed, upgraded or started. Two `--help` probes had side effects that are recorded rather than hidden: `freebuff --help` begins a self-download bootstrap, and `omniroute --help` crashes with an uncaught exception.

## 1. GUI applications (AI-relevant subset of 60 bundles)

| App | Category | Evidence | Status |
|---|---|---|---|
| Claude.app | chat / agent client | `/Applications/Claude.app` | installed |
| ChatGPT.app | chat / agent client | `/Applications/ChatGPT.app`; also ships an MCP `node_repl` server used by codex (`~/.codex/config.toml:146-160`) | installed, MCP surface in use by another runtime |
| Cursor.app | coding IDE | `/Applications/Cursor.app` | installed |
| Grok Bot.app | agent client | `/Applications/Grok Bot.app` | installed (this is the product the supplied video calls "Grokbot" in speech; the bundle name is definitive here) |
| OpenCode.app | coding agent GUI | `/Applications/OpenCode.app` | installed |
| Command Code.app | coding agent GUI | `/Applications/Command Code.app` | installed |
| Antigravity / Antigravity IDE.app | agentic IDE | `/Applications/Antigravity*.app` | installed |
| T3 Code (Beta).app | **agent control plane / session switcher** | `/Applications/T3 Code (Beta).app`; purpose quoted in `dotfiles/scripts/install-t3.sh:4-7` | installed |
| Herdr.app | terminal workspace manager for agents | `/Applications/Herdr.app`; `herdr --help` -> "terminal workspace manager for AI coding agents" | installed |
| Zylcut.app | video editor driven by agents | `/Applications/Zylcut.app`; `zylcut --help` -> "drive the Zylcut video editor from any agent", has `zylcut mcp` stdio bridge | installed |
| OpenBot.app, Openship.app, Edits.app | agent/automation products | `/Applications/*.app` | installed, purpose unverified |
| Warp.app, Ghostty.app, WezTerm.app | terminals | `/Applications/*.app` | installed |
| Sublime Text.app, Visual Studio Code.app | editors | `/Applications/*.app` | installed |
| ArtCraft / DeckCraft / GridCraft / LightCraft / PhotoCraft / PdfCraft / WordCraft / Craft Anything | content-craft suite | `/Applications/*.app` | installed, purpose unverified |
| Dory.app, Mole.app | unclassified | `/Applications/*.app` | installed, purpose unverified |
| Wispr Flow.app | voice input for agents | `/Applications/Wispr Flow.app` | installed |

## 2. Agent runtimes and coding CLIs (the ones a control plane could drive)

| Tool | Path | Version | Headless interface verified from `--help` | Notes |
|---|---|---|---|---|
| `claude` (Claude Code) | `/opt/homebrew/bin/claude` | 2.1.330 | `-p/--print`, `--output-format <text\|json\|stream-json>`, `--agents <json-or-file>`, `--permission-mode`, `--model`, `--resume <session-id>`, `--session-id` | installed by the `claude-code` cask, not by `install-agent-clis.sh` (`scripts/install-agent-clis.sh:7-12`) |
| `codex` (Codex CLI) | `~/.local/bin/codex` | codex-cli 0.171.0 | `codex exec` (non-interactive, alias `e`), `codex review`, `--output-schema`, `-s/--sandbox`, `-m/--model`, `-C/--cd`, `resume --last`, `codex app-server`, `codex remote-control`, `codex mcp`, `--dangerously-bypass-approvals-and-sandbox` | npm `@openai/codex`, refreshed by `scripts/install-agent-clis.sh:72` |
| `opencode` | `~/.local/bin/opencode` | v2.3.2 | `opencode run [msg...]` with `--format json`, `--model`, `--agent`, `--session/-s`, `--continue`, `--fork`, `--worktree`, `--file`; global `--auto`, `--standalone`, `--server <url>`, `--print-logs` | a second entry point `opencode2` also exists |
| `pi` (Pi coding agent) | `~/.local/bin/pi` | 1.7.0 | `-p/--print`, `--mode text\|json\|rpc`, `--provider`, `--model <provider/id:thinking>`, `--session <path\|id>`, `--session-id`, `--session-dir`, `--no-session`, `--tools`, `--agent-dir`, plus MCP subcommands (`pi mcp`) | the runtime that holds this ecosystem's orchestration extensions and checklist |
| `grok` (Grok Build TUI) | `~/.local/bin/grok` | grok 1.0.92 (b06756fd6256) | `--output-format`, `--json-schema`, `--prompt-file`, `--prompt-json`, `--max-turns`, `--permission-mode`, `--agent`, `--agents <json>`, `--allow`, `--always-approve` | headless-capable for non-interactive runs |
| `cursor-agent` / `agent` | `~/.local/bin/cursor-agent`, `~/.local/bin/agent` | 2026.11.19-f005e9d | prompt as positional arg, `--api-key`, `-e/--endpoint`, `-H/--header` | `agent` and `cursor-agent` are the same binary surface (both print "Start the Cursor Agent") |
| `kimchi` | `/opt/homebrew/bin/kimchi` | 1.1.36 | TUI + subcommands; `--help` warns its own config is world-readable (`~/.config/kimchi/config.json`, mode 644) | open-source-LLM coding CLI; MCP servers wired via `~/.config/kimchi/harness/mcp.json` |
| `commandcode` / `command-code` / `cmd` / `cmdc` | `~/.local/bin/*` | Command Code v1.93.0 | interactive agent ("continuously learns your taste of writing code") | 4 names for the same product family |
| `prime-agent` | `~/.local/bin/prime-agent` | unknown (`--help` prints usage only) | "AI coding assistant with an IPython tool" | overlaps `pi` |
| `hermes` (orchestrator runtime) | `~/.local/bin/hermes` | **broken** | launcher is `exec /Users/kishore/.hermes/hermes-agent/.hermes/bin/hermes "$@"`, and that path does not exist -> `No such file or directory` | `~/.hermes/{config.yaml,plugins,skills}` still exist and hold a 660-entry skill copy; **configured-not-operational** |
| `t3` (T3 Code CLI) | `~/.local/bin/t3` | unknown | `t3 --help` -> "Run T3 Code in this terminal and open it in your browser" | a pre-existing agent control plane; see section 5 |
| `herdr` | `/opt/homebrew/bin/herdr` | herdr 0.9.1 | `herdr --session <name>`, `--machine <label>`, `--remote <ssh-target>` | session multiplexer; `herdr-app`, `herdr-core`, `herdr-reviewr` also present |

## 3. Orchestration, memory and context CLIs

| Tool | Version | What it is | Status |
|---|---|---|---|
| `treehouse` | v3.1.8 | pool of pre-warmed git worktrees so parallel agents can work on one repo | installed; `bootstrap.sh:320-334` |
| `gnhf` | 0.1.53 | overnight autonomous run launcher ("good night, have fun", takes an objective) | installed |
| `graft` | 0.30.1 | repo context graph, `graft mcp`; the only MCP server with real documentation weight | installed, wired to 7 hosts |
| `headroom` | 0.44.0 | compresses large tool output; `headroom mcp serve` | installed, wired to 7 hosts, referenced by no agent/skill/doc |
| `codegraph` | 1.6.4 | symbol/call-path index; `codegraph serve --mcp` | installed, wired, allow-listed in Claude permissions |
| `claude-mem-mcp` | unknown (`--version` prints nothing) | cross-session memory MCP server | installed, wired to 7 hosts, unreferenced in docs |
| `trail` | unknown | "a code map for your coding agents" + session learnings | installed; also an MCP server in `~/.codex/config.toml` |
| `graphify` | **broken** | code graph generator; launcher points at `/Users/kishore/.local/pipx/venvs/graphifyy/bin/python`, which fails | configured-not-operational |
| `open-knowledge` | unknown | "local-first knowledge base with CRDT collaboration" | installed; `open-knowledge` MCP entry in codex config |
| `obsidian` MCP | npx `mcp-obsidian` | notes MCP | present but `disabled: true` in opencode config |
| `rtk` | unknown | "CLI proxy that filters and summarizes outputs before they reach the LLM" | installed |
| `omniroute` | **crashes** on `--help` (`node:internal/modules/run_main` uncaught exception) | unclassified router | configured-not-operational |
| `spawn` | unknown | "launch any AI coding agent on any cloud" | installed |
| `zylcut` | unknown | video-editor control incl. `zylcut mcp` stdio bridge | installed |
| `firecrawl` | unknown | scrape/crawl CLI backing ~30 firecrawl-* skills | installed |
| `axi` family: `gh-axi`, `pg-axi`, `docker-axi`, `kubernetes-axi`, `sqlite-axi`, `tasks-axi`, `quota-axi`, `gws-axi`, `gitsheets-axi`, `chrome-devtools-axi`, `lavish-axi` | node CLIs | tool-specific wrappers (built on `axi-sdk-js`) that give agents narrow, deterministic access to GitHub, Postgres, Docker, Kubernetes, SQLite, tasks, quotas, Google Workspace, sheets, Chrome DevTools | installed, 11 tools |
| `freebuff` | unknown | `--help` starts a 33.9 MB self-download | installed; behaviour unverified |
| `yt-dlp` | 2026.3.17 (x86_64 Homebrew) | video downloader used by `video-knowledge` | **broken on arm64** (`bad interpreter: Bad CPU type in executable`); the python module (2026.10.21) works |

## 4. Duplicates and naming collisions

| Duplicate | Evidence |
|---|---|
| Command Code ships 4 entry points: `commandcode`, `command-code`, `cmd`, `cmdc` (all v1.93.0) | `--help` output identical for `cmd`/`cmdc` |
| Cursor agent ships twice: `agent`, `cursor-agent` | both print "Start the Cursor Agent" |
| OpenCode ships twice: `opencode`, `opencode2`, plus `OpenCode.app` | binaries in `~/.local/bin`, bundle in `/Applications` |
| Two coding assistants with near-identical framing: `pi` and `prime-agent` | `pi --help` vs `prime-agent --help` |
| Two "context/compression" servers (`headroom`, `rtk`) and three graph/index tools (`graft`, `codegraph`, `code-review-graph`, plus `graphify` and `trail`) | section 3 |
| Two terminal/agent session managers: `herdr`, `t3` | section 2 |

## 5. Existing control-plane attempt (material for the Agent OS design)

`dotfiles/scripts/install-t3.sh:4-7` describes T3 Code as "the control plane for the agent CLIs this repo already installs: it drives whatever is signed in on the machine and exposes it to a desktop, web, or phone client". `install-t3.sh:17-21` states the service is deliberately not installed on headless hosts and that remote access is a per-machine decision.

So a control plane already exists in this ecosystem. Its scope, per the script's own wording: drive signed-in CLIs, expose a desktop/web/phone client. What it does not claim anywhere in this tree: durable task state, approvals, cost tracking, event history, or a registry. That is the honest gap for the Agent OS, and it is an integration question before it is a build question (could T3 be the runtime-facing layer rather than reimplemented).

## 6. Integration surface a control plane could drive today

Every flag below was read from the tool's own `--help` on this host. "Structured output" means the tool can emit machine-parsable results, which is what a control plane needs to persist run history.

| Runtime | Invocation | Structured output | Session reuse | Notes |
|---|---|---|---|---|
| claude | `claude -p "<prompt>"` | yes (`--output-format json\|stream-json`) | yes (`--resume`, `--session-id`) | closest to a clean adapter contract |
| codex | `codex exec "<prompt>"` | `--output-schema`, `codex review` for reviews | `resume --last` | sandbox flags make permission mapping explicit (`-s/--sandbox`) |
| opencode | `opencode run "<msg>"` | yes (`--format json`) | yes (`-s`, `-c`, `--fork`) | also has a server mode (`--server <url>`, `--standalone`) |
| pi | `pi -p "<prompt>"` | yes (`--mode json\|rpc`) | yes (`--session-id`, `--session-dir`) | RPC mode is the most structured of the four |
| grok | `grok "<prompt>"` with `--output-format`/`--json-schema` | yes | `--max-turns` for bounded runs | `--agents <json>` gives inline subagents |
| cursor-agent | `cursor-agent "<prompt>"` | unverified | unverified | `--api-key`/`--endpoint` allow per-run credentials |
| kimchi | interactive TUI + subcommands | unverified | unverified | clear headless story not found in `--help` |
| hermes | broken launcher | n/a | n/a | would be the intended orchestrator; not runnable now |

## 7. Capability matrix (application layer)

| Capability | Status | Evidence |
|---|---|---|
| Multiple heterogeneous agent runtimes installed | implemented | section 2 (8 usable + hermes broken) |
| Headless/programmatic execution | implemented for claude, codex, opencode, pi, grok, cursor-agent | `--help` flags above |
| Structured output | partial | 5 runtimes emit json; cursor-agent/kimchi unverified |
| Session reuse / resumability per runtime | partial | claude `--resume`, codex `resume --last`, opencode `-s/-c`, pi `--session-id`; no shared session id space |
| Uniform cost/usage reporting | missing | no `--usage`/cost flag surfaced by any `--help`; subscriptions tracked by hand (per the supplied video) |
| Isolated workspaces for parallel agents | implemented | `treehouse` (worktree pool), `opencode --worktree`, `herdr` sessions |
| Existing control plane / session switcher | partial | T3 Code (`/Applications/T3 Code (Beta).app`, `t3`, `scripts/install-t3.sh:4-7`); no durable task store |
| Orchestrator runtime | configured-not-operational | `hermes` launcher dangling |
| Desktop/web client for the control plane | partial | T3 Code claims desktop/web/phone; not installed as a service (`install-t3.sh:17-21`) |
| Tool inventories for agents (narrow wrappers) | implemented | 11 `*-axi` CLIs |
| Media/agent-driven production tooling | implemented | `zylcut` (MCP bridge), `Zylcut.app`, ~40 video skills |

## Open questions / unverified

1. Whether `T3 Code` already satisfies part of the Mission Control requirement - resolves by running `t3` and inspecting its task/run model. Not run here (it would start a service).
2. Whether `cursor-agent`, `kimchi`, `prime-agent` support non-interactive structured runs - not established from `--help`.
3. Whether the `axi` wrappers are on PATH for agent subprocesses or only for interactive shells (`~/.local/bin` placement suggests the former; unverified).
4. Which of the unclassified bundles (`Dory`, `Mole`, `OpenBot`, `Openship`, `Edits`, the `*Craft` suite) are AI-native products versus unrelated utilities - purpose not verified.
5. Whether `freebuff` completes its self-download and what it installs; not run to completion.
