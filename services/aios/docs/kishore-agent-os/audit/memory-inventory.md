# Memory Inventory

Audit of every memory, knowledge and context mechanism present on this machine.
Phase 0 evidence for Kishore Agent OS.

## Scope and method

Inspected (read-only):

- Repo `/Users/kishore/git/unplugged-kk/dotfiles` (HEAD `12ad741`, branch `main`, one user-modified file `home/.pi/agent/settings.json` not touched).
- Live state: `~/.claude-mem`, `~/.trail`, `~/.headroom`, `~/.codegraph`, `~/.agents`, `~/.pi/agent`, `~/.claude`, `~/.codex`, `~/.commandcode`.
- Commands actually run: `command -v`, `ls`, `wc -l`, `du -sh`, `grep/rg`, `git log`, `sqlite3` read-only queries against `~/.claude-mem/claude-mem.db`, `headroom memory stats`, `headroom memory list`, `graft --version`, `trail --version`.

Not done: no server was started, no index was rebuilt, nothing was written outside
`/Users/kishore/git/aios/docs/kishore-agent-os/audit/`. Search quality of any store was
not evaluated - only presence, location, format and volume.

Status vocabulary: implemented | partial | configured-not-operational | installed-unused | duplicated | deprecated | missing | unknown.

---

## 1. Summary table

| Mechanism | What it remembers | Storage | Searchable | Volume (observed) | Status | Evidence |
|---|---|---|---|---|---|---|
| claude-mem | Session observations, session summaries, user prompts, cross-session context injection | SQLite `~/.claude-mem/claude-mem.db` (FTS5) | yes (FTS5 tables present) | 1357 observations, 125 summaries, 133 prompts, 69 sdk_sessions, 8.2 MB db | implemented (Claude-only) | db table counts via `sqlite3 -readonly`; `~/.claude-mem/supervisor.json` |
| graft / trail | Repo context graph: per-file and concept markdown nodes with `file:line` spans | `<repo>/graft/*.md` + `<repo>/graft/.cache` | yes (`graft ask/grep/skeleton/callers`) | 3 nodes indexed in `/Users/kishore/git/aios/graft/`; 10+ repos have `graft/` | implemented | `AGENTS.md:282-310`; `/Users/kishore/git/unplugged-kk/dotfiles/graft/INDEX.md` |
| trail learnings | Per-repo `.trail/` session learnings and skills | `~/.trail/` (1.2 MB) + `<repo>/.trail/` | unknown | 1 repo has `.trail/` (`/Users/kishore/git/ContentForge/.trail`) | partial | `~/.trail/sessions/*.json`, `~/.trail/settings.json` |
| headroom | "Memories" (USER/SESSION/AGENT/TURN scopes) + response compression | `~/.headroom/memory.db` (57 KB) | via MCP/CLI | 0 memories | installed-unused (memory sub-system) | `headroom memory stats` => "Total Memories: 0" |
| code-review-graph | Symbol/call graph per repo for review impact analysis | `<repo>/.code-review-graph/graph.db` | via MCP | 16.9 MB in dotfiles | partial (one repo indexed) | `ls -la .code-review-graph/` |
| codegraph | Per-project symbol and call-path index | `~/.codegraph/versions/v1.6.4` | via MCP | 294 MB | installed-unused | `ls ~/.codegraph`, symlink `current` |
| pi session store | Full agent transcripts (jsonl, typed events) | `~/.pi/agent/sessions/` | grep only, no index | 80 files / 106 MB | implemented (raw log) | first line is `{"type":"session","version":3,...}` |
| claude session store | Full Claude Code transcripts | `~/.claude/projects/` | grep only | 375 files / 495 MB | implemented (raw log) | `ls ~/.claude/projects | wc -l` => 21 project dirs |
| codex session store | Codex transcripts | `~/.codex/sessions/2026/...` | grep only | 66 files / 18 MB | implemented (raw log) | `find ~/.codex/sessions -type f | wc -l` |
| commandcode sessions | Command Code session logs | `~/.commandcode/sessions/` | grep only | 90 files / 444 KB | implemented (raw log) | `ls ~/.commandcode/sessions | head` |
| docs/project-intelligence/ | Repo execution memory: state, logs, evidence register, handoff | repo Markdown | grep only | 8 files / 929 lines | implemented (per-repo, manual) | `AGENTS.md:176-184`; `docs/project-intelligence/CURRENT_STATE.md:1-12` |
| AGENTS.md / CLAUDE.md | Long-lived rules per host and per repo | Markdown | n/a | `AGENTS.md` (dotfiles, 14.8 KB), `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`, `~/.config/opencode/AGENTS.md` | implemented | `AGENTS.md:1-40` |
| pi-context-decisions | Records which skill descriptions were advertised per prompt | `~/.pi/agent/pi-context-decisions/` | no | 1 file / 4 KB | partial | `home/.pi/agent/pi-context-decisions/settings.json` |
| context-prune | Prunes old context with a summarizer model | `~/.pi/agent/context-prune/` | no | 1 file / 4 KB | implemented (lossy) | `home/.pi/agent/context-prune/settings.json` |

---

## 2. Findings by mechanism

### M-01 claude-mem - the only cross-session memory that actually holds data

- Wired as an MCP server in the canonical manifest: `mcp/servers.json:4-9` (`"claude-mem"`, stdio, `command: claude-mem-mcp`, purpose "Cross-session memory").
- The command is a repo-owned wrapper, symlinked into `~/.local/bin`: `home.nix:478-479` (`home.file.".local/bin/claude-mem-mcp"`), source `home/.local/bin/claude-mem-mcp:1-7` which execs `$HOME/.claude/plugins/marketplaces/thedotmack/plugin/scripts/mcp-server.cjs` with system `node`.
- Requires `bun`; documented as a known operational dependency: `AGENTS.md:122` (Setup hook needs bun to materialise `zod` and tree-sitter grammars), `home.nix:160`, and `bun` resolves at `/etc/profiles/per-user/kishore/bin/bun`.
- Live daemon confirmed running: `ps -p 21147` => `bun .../claude-mem/13.11.0/scripts/worker-service.cjs --daemon` (elapsed 18h at observation), recorded in `~/.claude-mem/supervisor.json` (`processes.worker.pid = 21147`).
- Data actually stored (read-only SQLite query of `~/.claude-mem/claude-mem.db`):

  | Table | Rows |
  |---|---|
  | observations (+ `observations_fts`) | 1357 |
  | session_summaries (+ FTS) | 125 |
  | user_prompts (+ FTS) | 133 |
  | sdk_sessions | 69 |
  | pending_messages | 0 |
  | schema_versions | 27 |

- Configuration: `~/.claude-mem/settings.json` - model `haiku`, provider `claude`, `CLAUDE_MEM_CONTEXT_OBSERVATIONS: 50`, `CLAUDE_MEM_CONTEXT_SESSION_COUNT: 10`, `CLAUDE_MEM_CODEX_TRANSCRIPT_INGESTION: false`, `CLAUDE_MEM_TRANSCRIPTS_ENABLED: true`.
- Scope limit with evidence: the wrapper targets the Claude Code plugin tree, and `CLAUDE_MEM_CODEX_TRANSCRIPT_INGESTION` is `false`, so memory is written by Claude sessions only. Nothing in the repo wires claude-mem into Pi, Codex, OpenCode or Command Code session starts (`home/.claude/settings.json` hooks contain no claude-mem entry; hook list is code-review-graph, graft, gh-axi, lavish-axi, herdr).

### M-02 graft / trail - repo context graph (two packages, one lineage, version skew)

- Repo-level rules make it mandatory before searching: `AGENTS.md:282-310` ("For ANY task here ... get context from the graph before grepping"), and `AGENTS.md:186-190` (graft always advertised via `globalAllowlist`).
- Two global npm packages are installed and produce two binaries over the same code: `~/.local/bin/graft -> ../lib/node_modules/@nanonets/graft/dist/bin/graft.js` and `~/.local/bin/trail -> ../lib/node_modules/@trailhq/trail-code/dist/bin/trail.js`.
- Observed version skew: `graft --version` => `0.30.1`, `trail --version` => `0.30.5`. The hook helper documents why: `~/.claude/helpers/graft-hooks.cjs:9-11` tries `@trailhq/trail-code`, then `@nanonets/graft`, then `@trailhq/trail` and uses whichever answers.
- Indexes present per repo as committed Markdown: `/Users/kishore/git/unplugged-kk/dotfiles/graft/` (INDEX.md + per-file cards, e.g. `graft/skills/...`), `/Users/kishore/git/aios/graft/` (built 2026-11-29 during this session), and 10 other repos under `/Users/kishore/git/*/graft`.
- Index artefacts: `<repo>/graft/.cache/{ask-index.json, stats.json, telemetry-repo-id.json}`, e.g. `/Users/kishore/git/aios/graft/.cache/telemetry-repo-id.json` holds only `{"repoId": "..."}` (an anonymous id, no content).
- Query interface: CLI (`graft ask|grep|skeleton|callers|map`, per `AGENTS.md:288-310`) and MCP (`mcp/servers.json:27-31`, `command: graft`, `args: ["mcp"]`).
- Gap: the graph is per-repo and rebuilt per-repo. There is no cross-repo index, so no mechanism answers "where did I solve this before" across the ~25 repos under `/Users/kishore/git`.

### M-03 headroom - compression implemented, its memory store empty

- Registered as MCP server: `mcp/servers.json:33-37` (`command: headroom`, `args: ["mcp","serve"]`, purpose "Compress large tool output").
- Binary present (`~/.local/bin/headroom`) and self-described as "The Context Optimization Layer ... Manage memories, run the optimization proxy, and analyze metrics" (`headroom --help`).
- Its memory feature is not in use: `headroom memory stats` => `Total Memories: 0`, `Database Size: 56 KB`; `headroom memory list` => `No memories found.` DB file `~/.headroom/memory.db` (57 KB, mode 600).
- Status: installed-unused for memory; token compression usage unverified (no counter inspected in this slice).

### M-04 code-review-graph and codegraph - structural graphs, unevenly populated

- code-review-graph: MCP server `mcp/servers.json:10-14`; a live index exists at `/Users/kishore/git/unplugged-kk/dotfiles/.code-review-graph/graph.db` (16,887,808 bytes, mtime 2026-11-19). Only one repo index was found on disk under `/Users/kishore/git` at max depth searched.
- codegraph: MCP server `mcp/servers.json:16-25` with a Cursor-specific `--path ${workspaceFolder}` override; install tree `~/.codegraph/versions/v1.6.4` is 294 MB with a `current` symlink, so the tool and its per-version assets are present. No per-repo codegraph index was located in this pass - per-project index location is `unknown`.

### M-05 Raw session transcripts - the largest memory corpus, indexed by nothing

| Store | Path | Files | Size | Format |
|---|---|---|---|---|
| Pi | `~/.pi/agent/sessions/` | 80 | 106 MB | jsonl, typed events (`session`, `model_change`, `thinking_level_change`, ...) as in `2026-11-29T07-32-13-159Z_*.jsonl:1-3` |
| Claude Code | `~/.claude/projects/` | 375 (21 project dirs) | 495 MB | jsonl transcripts per project |
| Codex | `~/.codex/sessions/` | 66 | 18 MB | date-partitioned sessions |
| Command Code | `~/.commandcode/sessions/` | 90 | 444 KB | jsonl |

- No index, no embeddings, no retention policy: nothing in the repo prunes or compacts these (only `context-prune` acts on the live in-memory context of a Pi session, not on disk). Total ~620 MB of uncompressed conversational memory reachable only by grep.
- `~/.pi/agent/pi-context-decisions/` and `~/.pi/agent/context-prune/` each hold a single 4 KB settings artefact, not a decision history.

### M-06 docs/project-intelligence - the repo's own hand-maintained execution memory

- Declared as the repo's execution memory and read-before-start rule: `AGENTS.md:176-184`.
- Maintained by a skill, not a service: `skills/project-execution-handoff/SKILL.md:1-20` (frontmatter description names the modes Report/Checkpoint/Handoff/Audit; scripts live in `skills/project-execution-handoff/scripts/`, only `run-check.sh` and `init-artifacts.sh` write, and only under `docs/project-intelligence/`).
- Contents: `AGENT_HANDOFF.md`, `checkpoints/evidence/`, `CURRENT_STATE.md`, `DECISION_LOG.md`, `EXECUTION_LOG.md`, `OPEN_ITEMS.md`, `PROJECT_CONTEXT.md`, `VERIFICATION_EVIDENCE.md` (929 lines total).
- Freshness is manual and already stale relative to HEAD: `docs/project-intelligence/CURRENT_STATE.md:4-8` records checkpoint `ITER-2026-11-20-001` at commit `34119b9`, while HEAD is `12ad741` (two commits later) - see `git log --oneline -3`.
- Scope: one repo only. The same mechanism does not exist for the other ~25 repos, and there is no cross-repo roll-up.

### M-07 Instruction memory (AGENTS.md / CLAUDE.md) and Pi's skill advertisement

- Per-host instruction files exist and are separate documents: `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`, `~/.config/opencode/AGENTS.md`, `~/.commandcode` (skills dir + settings), repo `AGENTS.md` (14.8 KB) and `GEMINI.md`.
- Pi advertises only relevant skills per prompt via `pi-context-decisions`, and that sends prompt text and skill descriptions off the machine: `AGENTS.md:186-188`; config `home/.pi/agent/pi-context-decisions/settings.json` - `backend {backend: typesafe, model: jev-latest}`, `globalAllowlist: ["graft","project-execution-handoff"]`, `decision.failMode: "closed"`, `maxPromptChars: 4000`.
- Relevance signal is therefore an external call (Typesafe), not a local index. This is a privacy boundary the control plane has to know about (see audit/security-audit.md).

### M-08 trail learnings

- `~/.trail/settings.json` shows skills `on` since `2026-10-23`, offers on, `lastNine: []`.
- Data: `~/.trail/sessions/` (json per session), `~/.trail/repos/{index.json,known.json}`, `~/.trail/runs`, total 1.2 MB.
- Only one repo carries committed learnings: `/Users/kishore/git/ContentForge/.trail`. Status: partial.

---

## 3. What a unified memory layer needs that does not exist today

| Need | Today | Gap |
|---|---|---|
| One searchable store across runtimes | claude-mem (Claude only, FTS5), raw jsonl elsewhere, graft per repo | No cross-runtime, cross-repo retrieval. 4 transcript formats, 1 indexed store |
| Provenance / attribution | claude-mem rows carry session ids; graft nodes carry `file:line` | No unified record that says which runtime, model, task and artifact a memory came from |
| Write path the platform controls | hooks in Claude, skill instructions elsewhere | Nothing in the repo defines a write API; each runtime writes its own shape |
| Retention policy | none found (`context-prune` is in-context only) | ~620 MB of transcripts with no TTL, no redaction, no compaction |
| Deduplication | none | claude-mem summaries, session logs and project-intelligence repeat the same facts |
| Cross-repo knowledge (playbooks, solved problems) | graft indexes per repo; `.trail` rarely used | No portfolio-level index |
| Versioning of memories | claude-mem `schema_versions` only | No per-record history or corrections (project-intelligence logs are append-only by convention, not by design) |
| Query interface for a control plane | MCP servers only (MCP stdio per runtime) | No HTTP/REST or DB read path an external Mission Control can use |
| Cost / use accounting | none | No record of how much memory injection cost per run |

## Open questions / unverified

- Whether claude-mem's context injection is actually firing in current Claude sessions: not verified without reading a live transcript's injected block (out of read-only scope for this slice).
- Whether `codegraph` has any per-project index on disk: index location `unknown`; would resolve with `codegraph --help` and one `ls` of its documented index path.
- Retention: no config or cron was found that deletes `~/.claude/projects` or `~/.pi/agent/sessions`, but absence of a scheduled job was not proven - only that no launchd agent or crontab entry references them (`crontab -l` empty; `ls ~/Library/LaunchAgents` has no matching label).
- headroom's compression savings: not measured (`headroom agent-savings` exists but was not run).
