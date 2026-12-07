# Security Audit - Kishore AI Ecosystem (Phase 0)

Slice D of the Kishore Agent OS forensic audit. Target: `/Users/kishore/git/unplugged-kk/dotfiles`
(HEAD `12ad741` = `origin/main`, branch `main`) plus the live host configuration it installs, read
only. No secret value appears in this document; every credential is reported as location only.

## Scope and method

Read-only. Commands that produced evidence:

| Purpose | Command |
|---|---|
| Repo/tree scans | `git ls-files`, `git grep -nE ...`, `git log --diff-filter=A --name-only` |
| Secret guard behaviour | `bash scripts/check-secrets.sh --tree` (read-only, exits 0/1) |
| Host config inventory | `cat`, `python3 -c 'json.load(...)'` with values redacted, `stat -f '%Sp'` |
| Hook authority | `cat ~/.claude/settings.json`, `~/.commandcode/settings.json` + `trusted-hooks.json`, `~/.codex/config.toml` |
| Trust state | `~/.pi/agent/trust.json`, `~/.agents/skill-quarantine/` |
| CI gates | `.github/workflows/ci.yml`, `Makefile` |

Not run, deliberately: installers, `scripts/sync-skills.sh`, `scripts/skills-audit.sh`,
`scripts/agents sync`, any agent CLI session, any MCP server, docker.

Status vocabulary used: implemented | partial | configured-not-operational | installed-unused |
duplicated | deprecated | missing | unknown.

## Summary

| ID | Severity | Finding |
|---|---|---|
| S-01 | High | Repo-wide trust covers all of `~/git`, so any cloned repo runs its hooks unprompted |
| S-02 | High | Unattended shell is the default posture in every runtime; deny rules are string-prefix only |
| S-03 | Medium | `check-secrets.sh` silently skips every executable text file, so all of `scripts/` is unscanned |
| S-04 | Medium | Permission-bearing configs are world-readable (`0644`): claude settings, pi trust, gitconfig |
| S-05 | Medium | Untrusted external content enters the same context that holds shell authority; no runtime boundary |
| S-06 | Medium | Supply chain: unpinned execution paths (npx -y, git-branch pi extension, unpinned audit-tool clone, curl-pipe-sh installers) |
| S-07 | Medium | Third-party transcript egress with an env-overridable base URL (`deepapi.co`) |
| S-08 | Low | Session/prompt content persisted with no retention policy in world-traversable dirs |
| S-09 | Low | Secret scanning never covers git history |
| S-10 | Low | User-supplied URL handed to ffmpeg, which reads local files and arbitrary protocols |
| S-11 | Info | `zero-data-retention` disabled in commandcode |
| S-12 | Info | Fake credential fixture in `scripts/test-agents.sh:90` is what exposed S-03 |

## Findings

### [HIGH] S-01 Repo-wide trust covers all of `~/git`

- **Evidence:** `~/.pi/agent/trust.json` = `{"\/Users\/kishore\/git": true}` (whole parent directory
  trusted, not individual projects). `~/.commandcode/trusted-hooks.json` contains an explicit
  `"/Users/kishore/git"` entry plus 11 individual repos (`/Users/kishore/git/unplugged-kk/dotfiles`,
  `video-factory`, `career-ops`, `firstmate`, `ContentForge`, `artha`, `OpenDots`, `openshorts`, ...).
  All entries share the same hook fingerprint `b780baea5bac49c1`.
- **Also:** `~/.codex/config.toml` carries `trusted_hash = "sha256:..."` per hook file for 8 projects
  (lines 17-137 region). That form is content-addressed and is the correct model; the pi and
  commandcode entries are path-addressed.
- **Impact:** any repository cloned or generated under `~/git` (or nested anywhere below it) inherits
  trust. A hostile repo shipping `.pi` extensions, `.codex/hooks.json` or project hooks executes on
  first session start with the user's full authority and no approval prompt. The control plane
  will create exactly this shape of directory automatically if it materialises repo checkouts under
  `~/git`.
- **Recommendation:** delete the `"/Users/kishore/git"` entries from `~/.pi/agent/trust.json` and
  `~/.commandcode/trusted-hooks.json`; trust named projects only. In the new system, trust must be
  per-run and content-addressed (hash the hook/extension file, like codex does), never per-parent-dir,
  and checkouts must be created outside trusted roots.

### [HIGH] S-02 Unattended shell is the default posture; deny rules are prefix strings

- **Evidence:**
  - `~/.config/opencode/opencode.jsonc` permissions: `edit:* allow`, `shell:* allow`,
    `webfetch:* allow`; the only denials are `shell "rm -rf *" deny` and `shell "sudo *" ask`.
  - `~/.claude/settings.json`: `permissions.defaultMode = "acceptEdits"`,
    `skipDangerousModePermissionPrompt = true`, `permissions.allow` includes `Bash(trail:*)` and 13
    `mcp__*` grants.
  - `dotfiles/home.nix:57` `cc = "claude --dangerously-skip-permissions"`;
    `home.nix:59` `agy-yolo = "agy --dangerously-skip-permissions"`; `README.md:977`
    `co = "codex --full-auto"`.
  - `~/.codex/config.toml` sets no `approval_policy` and no `sandbox_mode`, so the unattended
    posture is whatever the installed default is (default unverified).
- **Impact:** the deny list is matched against the literal command string, so `rm -fr x`,
  `/bin/rm -rf x`, `find . -delete`, `python -c "import shutil..."` and `sudo -n` variants all pass
  the only two guards that exist. With `acceptEdits` and three `--dangerously*` aliases in the shell
  profile, a single injected instruction reaches arbitrary command execution with the user's
  credentials (`~/.ssh/id_rsa`, `~/.ssh/spawn_ed25519`, gh token at `~/.config/gh/hosts.yml` mode
  `0600`, macOS keychain via `/usr/bin/security`).
- **Recommendation:** the control plane must not inherit these defaults: no `--dangerously-*`
  anywhere in its spawn path, per-run tool allowlist, denylist expressed on parsed argv (program +
  subcommand), and a human approval gate for anything outside a declared write scope. Treat the
  current aliases as interactive-convenience only and keep them out of automation.

### [MEDIUM] S-03 The secrets guard skips every executable text file

- **Evidence:** `scripts/check-secrets.sh:79` skips any file whose `file(1)` output matches
  `(binary|image|archive|executable)`. On this machine `file scripts/test-agents.sh` returns
  `Bourne-Again shell script text executable, ASCII text`, so the file is skipped. Proof of the
  blind spot: `scripts/test-agents.sh:90` contains a `ghp_`-shaped token
  (`"TOKEN": "ghp_aaaaaaaaaaaaaaaaaaaaaaaaaaaa"`); the pattern in `scripts/check-secrets.sh:41`
  matches it, yet `bash scripts/check-secrets.sh --tree` exits `0` with no output. A controlled
  reproduction (`printf '#!/bin/sh\nTOKEN=ghp_...\n' > /tmp/demo.sh; chmod +x`) is likewise skipped.
- **Impact:** the guard's coverage is limited to non-executable text. Every committed hook script,
  installer and helper under `scripts/` (30+ files) can carry a credential into the repo and the
  pre-commit hook plus CI will both pass. The one existing hit in the tree is a fixture, not a leak,
  so the weakness is currently latent rather than exploited.
- **Recommendation:** classify by content, not by mode: skip only files with a NUL byte in the first
  8 KiB, for example `head -c 8192 "$f" | grep -q $'\0' && continue`; drop `executable` and `image`
  from the skip test and rely on the NUL check. Add a fixture test asserting that an executable
  `.sh` containing a token-shaped value fails the guard.

### [MEDIUM] S-04 Permission-bearing configs are world-readable

- **Evidence:** `stat -f '%Sp'` gives `-rw-r--r--` for `~/.claude/settings.json` (contains
  `permissions.defaultMode`, `permissions.allow`, all hook definitions),
  `~/.pi/agent/trust.json` (trust list) and `~/.gitconfig`; `drwxr-xr-x` for `~/.agents` (661
  installed skills). Credential files themselves are correct: `~/.pi/agent/auth.json`,
  `~/.codex/auth.json`, `~/.commandcode/auth.json` are `0600`, `~/.config/opencode/secrets` is
  `0700`, `~/.config/gh/hosts.yml` is `0600`, `~/.ssh` is `0700`.
- **Impact:** no secret leaks from the readable set, but a second local account or any process
  running as another user can map exactly which tools are granted, which MCP servers exist and which
  paths are trusted; that is a targeting aid, not a compromise on its own.
- **Recommendation:** set `0600` on the settings/trust files and `0700` on `~/.agents`,
  `~/.pi/agent`, `~/.pi/agent/sessions`, `~/.claude/projects`; encode the modes in `home.nix` so the
  next activation restores them.

### [MEDIUM] S-05 Untrusted content and shell authority share one context

- **Evidence:** seven hook events inject text into the session before or during tool use:
  `~/.claude/settings.json` hooks (`SessionStart` runs `gh-axi`, `lavish-axi`, `herdr-agent-state`,
  graft; `UserPromptSubmit`/`Stop`/`PreToolUse`/`PostToolUse` run
  `node ~/.claude/helpers/graft-hooks.cjs`; `statusLine` runs a herdr plugin). Commandcode's
  `~/.commandcode/hooks/graft-session.sh:8-18` pipes `graft map` output straight into
  `hookSpecificOutput.additionalContext`. The ingestion pipeline
  (`skills/video-knowledge/scripts/transcript_provider.py`) pulls arbitrary external transcripts and
  frames by design, and `skills/video-knowledge/tests/fixtures/07_prompt_injection.json` exists
  precisely because that pipeline expects injected text. The only injection filtering in the
  ecosystem is a static regex pass at skill-sync time
  (`scripts/sanitize-skills.py:54-58`, `PROMPT_INJECTION_PATTERNS`), which never sees runtime-fetched
  content.
- **Impact (OWASP LLM01, LLM06):** a video transcript, a web page fetched under `webfetch:* allow`, or
  a quarantined-then-restored skill can carry "ignore previous instructions" text into a context
  whose tools include unrestricted shell. The task brief itself plans to feed untrusted video and a
  discovery registry through this same context.
- **Recommendation:** the new layer needs an explicit trust label on every artifact (repo-authored |
  upstream-pinned | runtime-fetched), instruction-stripping or quoting when untrusted spans are
  rendered into a prompt, and a rule that a tool call whose plan derives from an untrusted span
  requires approval regardless of the agent's standing permissions. Keep
  `sanitize-skills.py` and extend its patterns to fetching, not just to snapshot.

### [MEDIUM] S-06 Supply chain: the pinned paths are pinned, the unpinned ones execute

- **Good, verified:** ten upstream skill repos are pinned by 40-char commit in
  `skills/upstream-lock.json:6-48` and validated by `scripts/check-skill-lock.sh:31`
  (`^[0-9a-f]{40}$` plus SYNC_REPOS parity), with a documented `SKILLS_UNPINNED=1` escape hatch
  (`upstream-lock.json` `$comment`).
- **Weak, verified:**
  - `scripts/sanitize-skills.py:82-85` clones `https://github.com/sharbelxyz/skill-audit.git`
    (`AUDIT_REPO_URL`, line 48) with `--depth 1` and no ref pin into `~/.agents/tool-repos` at scan
    time, and its verdict gates quarantine (`:363`).
  - `~/.config/opencode/opencode.jsonc` starts `npx -y mcp-obsidian` (unpinned registry package,
    currently `disabled: true`); re-enabling it executes whatever the registry serves that day.
  - `dotfiles/home/.pi/agent/settings.json` extension list contains
    `git:github.com/netandreus/pi-cursor-provider` with no commit pin, and the extension runs on
    every session.
  - `curl | bash` with no hash or signature verification at `bootstrap.sh:250,537,580,639,649,685`,
    `scripts/install-agent-clis.sh:40`, `scripts/install-t3.sh:57`,
    `scripts/update-tools.sh:219,223,239,243,262,274,287`.
  - 661 skills installed under `~/.agents/skills`, 2 quarantined artifacts in
    `~/.agents/skill-quarantine/` (`polish-pdf-to-ebook`, `injection-test-fixture`).
- **Impact:** the review discipline that pinning buys is undone wherever a tool resolves "latest".
  A compromised `pi-cursor-provider` branch or registry package gains code execution in every session
  and is not covered by any lock check.
- **Recommendation:** pin the pi extension to a commit, replace `npx -y` with a pinned version or a
  vendored install, pin the skill-audit tool to a commit, and add a `sha256sum -c` (or a recorded
  digest) step after each `curl -fsSL` download in the installers.

### [MEDIUM] S-07 Third-party transcript egress with env-overridable base URL

- **Evidence:** `skills/video-knowledge/scripts/transcript_provider.py:288` reads
  `DEEPAPI_API_BASE_URL` (default `https://deepapi.co`), `:289` posts `{"url": url, ...}`, `:290-295`
  posts to `/v1/scrape/youtube/transcript` with an API key header; `:205-206` fetches caption tracks
  from whatever URL YouTube returns, with a spoofed browser `User-Agent`.
- **Impact:** every video ingested through that provider is disclosed to a third party, and an
  attacker who can set `DEEPAPI_API_BASE_URL` (any process writing the environment, any `.env`) can
  redirect the request and the credential to their own host. For a personal knowledge library that
  may include private or paid material this is a confidentiality decision, not just a design one.
- **Recommendation:** remove the env override in production paths or make it a config value that
  must be set deliberately; record the egress provider in the artifact metadata
  (`source-metadata.json`) so a knowledge item always states where its transcript came from; prefer
  the local yt-dlp path (which is what is working here: `source.en-orig.json3`, 683 caption lines,
  0.32 s to 1547.68 s) and keep the third-party provider as an explicit fallback.

### [LOW] S-08 Prompt and session content persisted without retention policy

- **Evidence:** `~/.pi/agent/pi-context-decisions/` and `~/.pi/agent/sessions/` persist prompt and
  decision state; `~/.pi/agent/extensions/trail-hooks.ts` and `herdr-agent-state.ts` write session
  state; claude-mem plugin (`claude-mem@thedotmack` in `~/.claude/settings.json`) stores cross-session
  memory and exposes it through the `claude-mem` MCP server. `~/.pi/agent/sessions` and `~/.claude/projects`
  inherit the `0755` directory mode reported in S-04.
- **Impact:** conversation content, including any secret pasted into a prompt, is retained
  indefinitely, in multiple stores, with no deletion path and no local-user isolation.
- **Recommendation:** declare a retention window per store, add a documented purge command, and set
  `0700` on these directories. The new Memory layer must carry `retention_days` and `source` on every
  record from day one.

### [LOW] S-09 Secret scanning never covers git history

- **Evidence:** `scripts/check-secrets.sh:62-68` collects the index (`git diff --cached`), the tracked
  tree (`git ls-files`) or tracked+untracked (`--all`); no `git log -p` mode exists.
  `git log --diff-filter=A --name-only -- '*auth*.json' '*secrets*' '*.env'` shows one hit ever:
  `scripts/check-secrets.sh` itself. So history is clean today by luck of never having committed one,
  not by policy.
- **Recommendation:** add a one-off history scan (`gitleaks`/`trufflehog` or `git log -p | grep` with
  the same pattern array) and a CI job on a schedule; if a hit appears, rotate rather than rewrite.

### [LOW] S-10 User-supplied URL handed to ffmpeg

- **Evidence:** `skills/video-knowledge/scripts/visual_sampler.py:91` and `:124`/`:140` pass the
  caller's `video_path_or_url` directly as an ffmpeg `-i` argument with no scheme or host validation.
- **Impact:** ffmpeg resolves protocols itself, so a value such as a `file:`/`concat:` prefix or a
  local path makes the extractor read arbitrary local files into the output evidence directory, and
  an arbitrary remote host makes the workstation fetch it. Since the new system will pass video URLs
  discovered from untrusted sources into this pipeline, the boundary has to be explicit.
- **Recommendation:** accept only `https://` with a host allowlist (`youtube.com`, `youtu.be`,
  `www.youtube.com`) for remote inputs, and only paths under the job directory for local inputs; pass
  `-protocol_whitelist file,http,https` for local jobs and `http,https` for remote ones.

### [INFO] S-11 `zero-data-retention` disabled

- **Evidence:** `~/.commandcode/zero-data-retention.json` = `{"enabled": false}`.
- **Impact:** none by itself; it means session content may be retained by the provider. Worth a
  deliberate decision before the control plane routes work containing private repositories through
  that runtime.

### [INFO] S-12 Fake credential fixture

- **Evidence:** `scripts/test-agents.sh:90` contains a `ghp_`-shaped token used as a negative fixture
  in the manifest validator test.
- **Impact:** none - it is fake. It is the artifact that exposed S-03; keep it and make the guard fail
  on it.

## Verified controls that are good

- **MCP manifest carries no credentials.** `mcp/servers.json` `$comment` states env values must be
  `${VAR}` references, and `scripts/test-agents.sh` tests exactly that (its `bad secret` case at
  line 90-91). Host-specific divergence is expressed as `overrides.<host>`, not as forked files.
- **Pre-commit gate is actually installed.** `git config core.hooksPath` = `.githooks`, and
  `.githooks/pre-commit:8-12` runs the guard and blocks the commit; `Makefile:57-59` runs the same
  guard in CI, and `.github/workflows/ci.yml:14-15` sets `permissions: contents: read`.
- **Skill supply chain is pinned and checked.** Ten sources at 40-char SHAs, a lock validator that
  fails on branches/tags and on SYNC_REPOS drift, and an explicit documented unpin switch.
- **Injection triage exists at the skill boundary.** `scripts/sanitize-skills.py` scans for injection
  phrasing, hidden markdown directives, base64 payloads, curl-pipe-shell and reverse shells, and
  quarantines rather than silently installing; two quarantined artifacts are present and logged in
  `~/.agents/skill-quarantine/quarantine.log`.
- **Hook trust is content-addressed in codex.** `~/.codex/config.toml` records `trusted_hash`
  (and `trusted_content_hash`) per hook file, so editing a hook invalidates its trust.
- **No command injection in the video pipeline.** Every `subprocess.run` call in
  `skills/video-knowledge/scripts/` uses list-form argv (`visual_sampler.py:53,91,124,140,182,301`,
  `transcript_provider.py:145`); `shell=True` appears nowhere in the skill.
- **Credential files sit outside the repo with tight modes,** and `.gitignore:32-38` bans
  `*.local.json`, `*.secrets`, `.env*` by pattern rather than by memory.
- **`make check` is hermetic and network-free**, so the CI verdict equals the local verdict
  (`Makefile:3`, `ci.yml:18-24`).

## Requirements the control plane must satisfy

Derived from the findings above; these become Phase 1 acceptance criteria.

1. **Secret isolation.** No credential in the agent registry or task payload. A run receives scoped,
   short-lived credentials via environment injection from a store outside the repo; nothing is
   written to the run record, the event log or the artifact store.
2. **Per-run authority.** Every run carries an explicit tool allowlist and a write scope; the default
   is read-only plus the assigned worktree. No `--dangerously-*`, no `bypassPermissions`, no
   `fullAuto` in any adapter's spawn path, asserted by a lint test over the adapter code.
3. **Deny by parsed argv, not by string prefix** (S-02), and an approval gate for shell outside the
   worktree, network egress to unlisted hosts, publishing and infrastructure changes.
4. **Trust is content-addressed and per-run** (S-01): no parent-directory trust entries; a checkout
   created by the system is untrusted until its hooks/hashes are reviewed.
5. **Provenance on every artifact** (S-05, S-07): `source_kind` = repo-authored | upstream-pinned |
   runtime-fetched, plus `fetched_from` and a hash. Untrusted artifacts are rendered quoted, and a
   plan derived from an untrusted artifact forces approval.
6. **Ingestion boundary** (S-10): URL scheme/host allowlist before any ffmpeg/yt-dlp invocation, and
   ffmpeg `-protocol_whitelist` set to the minimum for the job.
7. **Retention and deletion** (S-08): `retention_days` and `source` on memory records, a documented
   purge path, `0700` on every session/memory directory.
8. **Audit log** with run id, agent, runtime, model, argv of every executed tool, approval decisions,
   and artifact hashes; append-only.
9. **Supply-chain gate for adapters** (S-06): a lock file with commit/version pins for every extension
   the system loads, and a CI check that fails on an unpinned entry.
10. **Secret scanning that cannot be silently bypassed** (S-03): content-based classification, a
    fixture test that an executable script containing a token-shaped value fails, and a scheduled
    history scan (S-09).

## Open questions / unverified

- Codex sandbox and approval defaults: `~/.codex/config.toml` sets neither `approval_policy` nor
  `sandbox_mode`, so the effective posture is the binary's default, which I did not verify by running
  a session.
- `make check-skills` (SkillSpector) and `make skills-audit` were not run; their last verdict and date
  are unknown, so the 661 installed skills are unverified as of today.
- `~/.agents/skills` content was not audited entry by entry; 2 quarantined artifacts out of 661 is a
  scan of unknown recency, not a guarantee.
- Reachability of each MCP server is unverified (starting them was out of scope).
- macOS keychain items reachable via `/usr/bin/security` were not enumerated; any process running as
  the user can read the ones it created, which is the same blast radius as S-02.
- `~/.commandcode/history.jsonl`, `~/.claude/history.jsonl` and the session stores were not searched
  for accidentally pasted secrets; that scan is worth running before any of this content is indexed by
  the new Memory layer.
