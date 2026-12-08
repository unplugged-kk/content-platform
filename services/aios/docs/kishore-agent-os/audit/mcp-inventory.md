# MCP inventory

MCP server manifest, per-host deployment, and drift, for the Kishore Agent OS audit (Phase 0).
Slice B. Investigated 2026-11-29. No server was started; reachability is explicitly unverified.

## Scope and method

| Item | Detail |
|---|---|
| Canonical manifest | `dotfiles/mcp/servers.json` (5 servers) |
| Sync/validate tool | `dotfiles/scripts/agents` (Python, 14,117 bytes; subcommands `list`, `validate`, `doctor`, `sync`, `test`) |
| Host configs read | `~/.claude/settings.json`, `~/.commandcode/mcp.json`, `~/.cursor/mcp.json`, `~/.config/opencode/opencode.jsonc`, `~/.config/kimchi/harness/mcp.json`, `~/.grok/config.toml`, `~/.codex/config.toml`, `~/.mcp.json`, `~/.pi/agent/mcp.json` (absent) |
| Repo templates read | `dotfiles/.mcp.json`, `dotfiles/home/.cursor/mcp.json`, `dotfiles/home/.commandcode/mcp.json`, `dotfiles/home/.claude/settings.json` |
| Commands run | `./scripts/agents doctor` (read-only), `pi mcp list` (read-only listing), `ls`, `cat`, `grep`, `python3` json reads, `diff` |
| Not done | no `agents sync`, no server launch, no tool call, no network probe |

## 1. The manifest

`mcp/servers.json` (`:2` comment: commands are bare names resolved on the session PATH, `${HOME}` is expanded, credentials must be `${VAR}` references).

| Server | Transport | Command / args | Purpose (manifest) | Binary on this host |
|---|---|---|---|---|
| `claude-mem` | stdio | `claude-mem-mcp` | Cross-session memory | `~/.local/bin/claude-mem-mcp` (present) |
| `code-review-graph` | stdio | `code-review-graph serve` | Structural graph and impact analysis for reviews | `~/.local/bin/code-review-graph` (present) |
| `codegraph` | stdio | `codegraph serve --mcp`; override `cursor: serve --mcp --path ${workspaceFolder}` | Symbol and call-path exploration (per-project index) | `~/.local/bin/codegraph` 1.6.4 |
| `graft` | stdio | `graft mcp` | Repo context graph with file:line spans | `~/.local/bin/graft` 0.30.1 |
| `headroom` | stdio | `headroom mcp serve` | Compress large tool output | `~/.local/bin/headroom` 0.44.0 |

Manifest rules enforced by `make check-agents` (documented `docs/agent-os/mcp.md:11-29`, implemented in `scripts/agents`):
- `transport` is `stdio` (requires `command`) or `http` (requires `url`).
- `command` is a bare name, never an absolute path.
- `env` values must match `${VAR}`; a literal that looks like a credential fails the check (`scripts/agents:30-31`, `SECRET_VAL` / `REF` regexes).

Hosts the tool writes: `claude` -> `.claude/settings.json`, `commandcode` -> `.commandcode/mcp.json`, `cursor` -> `.cursor/mcp.json`, `kimchi` -> `.config/kimchi/harness/mcp.json` (`scripts/agents:36-41`).
Hosts it only reports on, because the files are hand-edited/commented: `opencode` -> `.config/opencode/opencode.jsonc`, `grok` -> `.grok/config.toml` (`scripts/agents:44-49`).
`sync` only adds missing servers; a differing entry is kept unless `--force` (`docs/agent-os/mcp.md:38-40`).

## 2. Live state per host

| Host | Config file | Servers found | In manifest | Status | Evidence |
|---|---|---|---|---|---|
| claude | `~/.claude/settings.json` (`mcpServers` inline) | 5 | all 5 | in sync | `python3` read of live file; `agents doctor` -> `claude: in sync` |
| commandcode | `~/.commandcode/mcp.json` | 5 | all 5 | in sync, identical to repo template | live vs `dotfiles/home/.commandcode/mcp.json` - same 5 names, same commands/args, `enabled: true` |
| cursor | `~/.cursor/mcp.json` | 5 | all 5, `codegraph` uses the `${workspaceFolder}` override | in sync, identical to repo template | live vs `dotfiles/home/.cursor/mcp.json` |
| kimchi | `~/.config/kimchi/harness/mcp.json` | **6** | 5 + extra `caveman-shrink` | names in sync (extra not managed) | `python3` read; file is a symlink into `/nix/store/...home-manager-files/` |
| opencode | `~/.config/opencode/opencode.jsonc` (`mcp.servers`) | **6** | 5 + `obsidian` (`disabled: true`) | hand-edited, names in sync | `agents doctor` -> `opencode: hand-edited, not written; names in sync` |
| grok | `~/.grok/config.toml` | 5 | all 5 | hand-edited, names in sync | `grep`. `mcp_servers.{codegraph,headroom,code-review-graph,claude-mem,graft}` at `~/.grok/config.toml:26,36,44,49,54` |
| codex | `~/.codex/config.toml` | **11** | 4 (`codegraph` missing) + 7 unmanaged | **drifted, and unmonitored** | 11 `[mcp_servers.*]` tables: `agentkey`, `claude-mem`, `code-review-graph`, `edits`, `graft`, `headroom`, `node_repl`, `open-knowledge`, `openshorts`, `trail`, `zylcut` |
| pi | `~/.pi/agent/mcp.json` | **0** | none | **not configured** | `pi mcp list` -> "No MCP servers configured. Add them to /Users/kishore/.pi/agent/mcp.json or .pi/mcp.json." |
| (root) | `~/.mcp.json` | 1 (`graft`) | subset | unmonitored | file content; not in `HOSTS` or `REPORT_ONLY` |

`agents doctor` output as observed on 2026-11-29:

```
    claude: WARN /Users/kishore/.claude/settings.json is not the repo symlink - a rebuild will overwrite it
    claude: in sync
    commandcode: in sync
    cursor: in sync
    kimchi: in sync
    opencode: hand-edited, not written; names in sync
    grok: hand-edited, not written; names in sync
```

## 3. Drift matrix

| Finding | Server(s) | Evidence |
|---|---|---|
| In manifest, on every tracked host except codex | `codegraph` | `~/.codex/config.toml` has no `[mcp_servers.codegraph]`; the other 7 hosts have it |
| On host, not in manifest | `caveman-shrink` (kimchi), `obsidian` (opencode, disabled), `agentkey`, `edits`, `node_repl`, `open-knowledge`, `openshorts`, `trail`, `zylcut` (codex) | host config reads above |
| Managed host whose live file is not the repo copy | `claude` | doctor WARN; `dotfiles/home/.claude/settings.json` exists but live `~/.claude/settings.json` is a real file, so local edits (plugins, hooks, permissions) live outside the repo and a rebuild would clobber them |
| Managed host generated by Nix, not by `agents sync` | `kimchi` | live file is a symlink to `/nix/store/sr6z873xzn4k0bvjviji9sbcpm4bj1c5-home-manager-files/.config/kimchi/harness/mcp.json`; a write through it would target the read-only store |
| Whole host never checked | `codex`, root `~/.mcp.json` | neither appears in `HOSTS` nor `REPORT_ONLY` (`scripts/agents:36-49`) |
| Host with no MCP at all | `pi` | `pi mcp list` |
| Command-level difference | `codegraph` | cursor needs `--path ${workspaceFolder}` (`mcp/servers.json` `overrides.cursor`); every other host runs `serve --mcp` |

## 4. Credentials and secrets referenced by MCP servers

No manifest entry declares `env` today, so the manifest itself carries no secrets (`mcp/servers.json`).

| Host config | Secret indication | Handling |
|---|---|---|
| `~/.codex/config.toml` | `[mcp_servers.agentkey.env]` holds a literal API key (`AGENTKEY_API_KEY`), value **redacted** | Unmanaged by the manifest; literal, not `${VAR}`; cross-referenced for the security audit - do not copy the value |
| `~/.codex/config.toml` | `node_repl` passes `env_vars` allowlist names only (`BROWSER_USE_ACCESS_EXECUTOR_ID`, ...) | names only, no values |
| `~/.cursor/mcp.json`, `~/.commandcode/mcp.json`, `~/.claude/settings.json` | no `env` blocks | clean |
| `~/.config/opencode/secrets/` | a directory exists next to the config | contents not inspected (out of slice) |

## 5. Which servers any agent/skill actually references

Counts are files with a textual reference (`rg -l`), from `dotfiles` root:

| Server | agents/ | skills/ | portable-pstack/ | docs/ |
|---|---|---|---|---|
| `graft` | 1 | 0 | 8 | 5 |
| `codegraph` | 1 | 0 | 0 | 1 |
| `code-review-graph` | 1 | 0 | 0 | 0 |
| `claude-mem` | 0 | 0 | 0 | 0 |
| `headroom` | 0 | 0 | 0 | 0 |

`graft` is the only server with real documentation weight. `claude-mem` and `headroom` are installed on 7 hosts but referenced by no agent definition, no skill, and no doc - they are wired but unused by any written instruction.

Claude Code additionally allow-lists MCP tools explicitly: `mcp__codegraph__*` and `mcp__headroom__*` (`~/.claude/settings.json` `permissions.allow`, plus 8 individual `mcp__codegraph__*` entries). No allow rules exist for `graft`, `claude-mem`, or `code-review-graph` MCP tools, so in Claude those three would prompt rather than run unattended.

## 6. Capability matrix (MCP layer)

| Capability | Status | Evidence |
|---|---|---|
| Single canonical MCP manifest | implemented | `mcp/servers.json` |
| Offline manifest validation with credential sniffing | implemented | `scripts/agents:29-31`; `Makefile` target `check-agents` |
| Per-host write with host-specific shapes and overrides | implemented | `scripts/agents:36-49`, `:110-120` (`shape()`) |
| Drift detection across every host that runs an agent | partial | codex and root `~/.mcp.json` are outside the checker |
| Coverage of the primary orchestration runtime (pi) | **missing** | `pi mcp list` -> 0 servers |
| Reachability/health verification of servers | missing | no `doctor --ping`; only name/shape comparison |
| Per-agent tool scoping (which agent may call which server) | missing | scoping exists only as Claude `permissions.allow` wildcards |
| Credential injection without literals | partial | rule exists (`${VAR}` only) but unmanaged hosts (codex) carry literals |
| Server version pinning | missing | bare commands on PATH; no versions in the manifest |
| Server inventory metadata for a registry (transport, env, tools, cost) | partial | `purpose` string per server only |

## 7. Notes for the future control plane

1. MCP configuration is the one place the ecosystem already has a real single-source-of-truth plus a verifier; the Agent OS should consume `mcp/servers.json` rather than invent a second registry.
2. Server *reachability* and *tool inventory* are unrecorded. A control plane needs an MCP handshake (`initialize`/`tools/list`), which nothing in this tree performs.
3. `pi` having zero MCP servers is the largest single functional gap found in this slice: the runtime that holds the orchestration extensions cannot call any of the four context/memory servers the rest of the ecosystem is wired to.
4. The `claude` live `settings.json` is outside the repo. Either commit it or make the control plane read-only against it; today a `home-manager switch` would overwrite the live plugin/hook/permission set.

## Open questions / unverified

1. Whether every configured server actually starts and serves tools - no handshake was run (out of scope for a read-only audit).
2. Which tool names each server exposes on this host, and therefore what an approval policy would have to enumerate.
3. Whether `~/.mcp.json` (root, `graft` only) is read by any host, or is a leftover.
4. Why `claude-mem` and `headroom` are wired on 7 hosts with zero textual references - intent unknown; resolves by reading the commit that added them (`git log -S claude-mem`).
5. Whether the `agentkey` entry in `~/.codex/config.toml` is required by a live workflow; if not it is an unnecessary secret on disk.
