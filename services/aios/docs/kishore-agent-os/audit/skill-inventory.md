# Skill inventory

Audit of every skill mechanism in Kishore's AI ecosystem, for the Kishore Agent OS audit (Phase 0).
Slice B. Investigated 2026-11-29.

## Scope and method

| Item | Detail |
|---|---|
| Canonical hub | `~/.agents/skills` (real directory, 661 entries, 645 of them skill dirs) |
| Repo definitions | `/Users/kishore/git/unplugged-kk/dotfiles/skills/` (4 owned skills, 1 lock, 1 customization) |
| Installer | `dotfiles/scripts/sync-skills.sh` (452 lines), read in full; never executed for this audit |
| Sanitizer | `dotfiles/scripts/sanitize-skills.py` (543 lines), read; not executed |
| Verifiers | `dotfiles/scripts/check-skill-lock.sh` (68), `dotfiles/scripts/check-skill-wiring.sh` (124), `dotfiles/scripts/skills-audit.py` (295) |
| Commands run | `ls`, `find`, `wc`, `diff -rq`, `stat -f`, `python3` (json/counter reads), `rg -o -F -f` over session corpora, `git status`, `git diff --stat` |
| Not done | no sync, no installer, no sanitizer run, no network fetch |

Status vocabulary: `implemented | partial | configured-not-operational | installed-unused | duplicated | deprecated | missing | unknown`.
"Installed" is never claimed as "integrated": where use is claimed, the evidence is named.

## 1. How skills are supposed to work (from the repo's own scripts)

| Fact | Evidence |
|---|---|
| `~/.agents/skills` is the canonical authoring location; every host is wired to it | `scripts/sync-skills.sh:8-24` (canonical layout comment block) |
| `~/.claude/skills` and `~/.pi/agent/skills` are whole-directory symlinks to the hub | `scripts/sync-skills.sh:381-386`; live check: `stat -f "%N %HT"` -> both report `Symbolic Link` |
| 10 other hosts get per-skill symlinks (`codex`, `cursor`, `cursor/skills-cursor`, `grok`, `gemini`, `opencode`, `commandcode`, `kiro`, `windsurf`, `adal`) | `scripts/sync-skills.sh:27-39`, `:407-437` |
| Hermes gets an independent `rsync` copy, not a link, because it snapshots at session start | `scripts/sync-skills.sh:389-393` |
| Upstream repos are shallow-cloned to `~/.agents/skill-repos/` and pinned to the commit in `skills/upstream-lock.json`; `SKILLS_UNPINNED=1` overrides | `scripts/sync-skills.sh:96-140` |
| Collision policy: existing canonical copy wins; a repo listed in `OWNER_REPOS` always refreshes | `scripts/sync-skills.sh:26-29`, `:218-241` |
| Dotfiles-owned skills are copied over the hub on every sync | `scripts/sync-skills.sh:246-262` |
| YAML customizations are re-applied after every sync (upstream refresh would otherwise wipe them) | `scripts/sync-skills.sh:266-291`, `skills/customizations/ship.yaml` |
| Sanitization runs after install: prompt-injection scan, hidden-comment directives, base64 payloads, curl-pipe-shell, reverse shells; failures quarantine to `~/.agents/skill-quarantine/` | `scripts/sanitize-skills.py:12-29`, `:54-66`, `:106-160`, `:392-430` |
| A foreign bucket dir `synced/` is excluded via `~/.agents/skills/.ignore` | `scripts/sync-skills.sh:326-341`; live file content is exactly `synced/` |
| Pi's loader honours `.ignore` and skips dot-entries inside skill dirs | `scripts/sync-skills.sh:330-334` |

Status: **implemented**, with the caveats in section 6.

## 2. Provenance mix of the 645 installed skill directories

| Provenance | Count | Evidence |
|---|---|---|
| Locally authored / not from any pinned repo | 336 | set difference of `~/.agents/skills` vs `~/.agents/skill-repos/*/**/SKILL.md` (python scan) |
| Installed from the 12 pinned upstream repos | 299 | same scan, intersection with repo cache |
| Owned by this dotfiles repo | 4 | `find dotfiles/skills -maxdepth 2 -name SKILL.md` |
| Bundled by command-code npm package | 7 | `scripts/sync-skills.sh:141-178` (copies `<pkg>/dist/bundled/*/SKILL.md`) |
| Total | 645 | `python3` dir count; `ls | wc -l` gives 661 because of file entries such as `.ignore`, `.sanitized-manifest.json`, `.DS_Store` |

Consequence: the hub is dominated by locally grown skills, not the reviewed upstream set. Only 47% of installed skills trace to a pinned, reviewed revision.

## 3. Pinned upstream sources (the reviewed set)

`skills/upstream-lock.json` records 12 sources, all pinned to a commit SHA with a commit date, all `recorded: 2026-10-31` (`skills/upstream-lock.json:2-6` states the contract: the lock records what was reviewed and does not by itself make a revision reviewed).

| Source | Commit (12) | Commit date | Skills available | URL |
|---|---|---|---|---|
| mattpocock | a496f5513d4a | 2026-10-29 | 38 | https://github.com/mattpocock/skills.git |
| davidondrej | 8e90e9d63498 | 2026-10-31 | 62 | https://github.com/davidondrej/skills.git |
| superpowers | 2ce8aa15d05b | 2026-10-21 | 15 | https://github.com/obra/superpowers.git |
| anthropics | ca45fc496a34 | 2026-10-28 | 20 | https://github.com/anthropics/skills.git |
| gstack | 5276afe3f2a0 | 2026-10-31 | 71 | https://github.com/garrytan/gstack.git |
| uiux-pro-max | 9a3f14f74230 | 2026-10-31 | 13 | https://github.com/nextlevelbuilder/ui-ux-pro-max-skill.git |
| addyosmani | 8bfcc1f9916f | 2026-10-30 | 25 | https://github.com/addyosmani/agent-skills.git |
| ai-agents-skills | 27404c2dc274 | 2026-10-29 | 40 | https://github.com/hoodini/ai-agents-skills.git |
| ai-toolkit | 96b2c9d099f8 | 2026-06-18 | 61 | https://github.com/c0x12c/ai-toolkit.git |
| shadcn-improve | cac56e1ebd3c | 2026-09-12 | 1 | https://github.com/shadcn/improve.git |
| terraform-skill | 9c1e92d962a5 | 2026-10-24 | 1 | https://github.com/antonbabenko/terraform-skill.git |
| archify | a4065941f12b | 2026-10-31 | 5 | https://github.com/tt-a1i/archify.git |

Counts are `find <repo> -name SKILL.md | wc -l` per `~/.agents/skill-repos/<name>`; several repos carry skills the sync deliberately skips (`scripts/sync-skills.sh:186-209`: anthropics `template/*`, gstack root/router + `openclaw/*` + `test/*`, ai-agents-skills `templates/*` and `copilot-*`, ai-toolkit `.codex/*`, uiux-pro-max `cli/*`, archify `.agents/*`), so 299 < 352 available.

Owner mappings (always refreshed from upstream): `shadcn-improve:improve`, `davidondrej:distribute-skill-to-all-agents`, `terraform-skill:terraform-skill`, `archify:archify` (`scripts/sync-skills.sh:78-83`).

## 4. Owned skills (authored in this repo)

| Skill | Purpose (frontmatter) | Installed | Drift vs hub | Use evidence (mentions) |
|---|---|---|---|---|
| `video-knowledge` | "Extract comprehensive, trustworthy, actionable technical knowledge packs and companion PDFs from one or many YouTube videos or local recordings." (`skills/video-knowledge/SKILL.md:1-6`) | yes | **differs** - session 2 FPS work (see section 7) | 2,991 |
| `project-execution-handoff` | execution-continuity handoff between sessions | yes | none (`diff -rq` clean) | 0 |
| `skill-orchestrator` | routes skill selection | yes | none | 473 |
| `cloudflare-access-browser-ssh` | browser SSH through Cloudflare Access | yes | none | **0** |

`project-execution-handoff` and `cloudflare-access-browser-ssh` have zero textual mentions across 620 MB of session corpora (see section 5 for method). `project-execution-handoff` is nonetheless mandated by the repo's own agent rules (commit `15484b7`, `9cc6d2e` in `git log`), so "no mention" here means the evidence base cannot prove use, not that it is dead.

## 5. Use evidence: no textual trace in any session corpus

Method: one `rg -o -F -f <all 661 names>` pass over `~/.pi/agent/sessions` (106 MB), `~/.claude/projects` (495 MB), `~/.codex/sessions` (18 MB), `~/.commandcode/sessions` (444 KB), aggregated with `awk`. This measures textual traces only; a skill can be used without its directory name appearing, and common-word names (`improve`, `design`, `spec`, `pr`) inflate counts. So counts are an upper bound on use, and "zero mentions" is the only strong signal.

- 545 of 661 names appear at least once; **116 never appear**.
- Never mentioned, notable: `cloudflare-access-browser-ssh` (owned), `project-execution-handoff` (owned), `code-review-and-quality`, `design-system`, `design-review`, `brainstorming`, `browser-qa`, `browser-testing-with-devtools`, `brand-guidelines`, `canvas-design`, `firecrawl-agent`, `benchmark-models`, `benchmark-checklist`, `codex-subagent`, `automate-me`, `browse`, `browser-harness`, `browser-use`.
- Highest-count names include `pr` (1,070,638), `spec` (162,683), `design` (89,707), `how` (73,974) - common words, not proof of skill use. Real skill-usage signals: `video-knowledge` 2,991, `improve` 2,736, `agent-browser` 691, `skill-orchestrator` 473.

Interpretation rule used in this audit: 116 skills are **installed-unused (no evidence)**; they are not deleted-classified, because selection may be runtime-only.

## 6. Duplication and quality signals inside the hub

| Finding | Evidence |
|---|---|
| 148 of 645 skills carry quality flags in the sanitizer manifest (`OVER TOKEN CEILING`, `OVER LINE CEILING`, `SHIPS CODE`) | `~/.agents/skills/.sanitized-manifest.json` (per-skill `issues_found`) |
| Manifest outcome: 638 `pass`, 4 `fixed` (description trigger clause appended: `design`, `distribute-skill-to-all-agents`, `loop`, `polish-pdf-to-ebook`), 3 `quarantined` | same file; `scripts/sanitize-skills.py:285-340` |
| Quarantine contains `injection-test-fixture` and `polish-pdf-to-ebook` plus `quarantine.log` | `ls ~/.agents/skill-quarantine` |
| Duplicated capability families, by name clustering: video editing/lyrics (~40: `*lyrics`, `zylcut-*`, `*reel*`, `hyperframes*`), Instagram (~10 `ig-*`), YouTube (~12 `yt-*`), Firecrawl (~30 `firecrawl-*`), principles (~25 `principle-*`), replica (~10 `replica-*`) | `ls ~/.agents/skills` (full name list reproducible with `ls ~/.agents/skills`) |
| A foreign skill bucket sits inside the hub: `~/.agents/skills/.kits/cursor-pages` and `~/.agents/skills/synced/<uuid>`; only `synced/` is ignored | `ls -d ~/.agents/skills/.kits ~/.agents/skills/synced`; `.ignore` contains `synced/` only |
| Host dirs carry their own non-hub skills (not drift, host-owned): 14 in `~/.codex/skills` (`creative-engineering-hub`, `terminal-browser`, ...), 12 in `~/.commandcode/skills` and 12 in `~/.config/opencode/skills` (`figure-it-out`, `bro`, `interrogate`, ...) | `find <dir> -maxdepth 1 -type l ! -lname "$HOME/.agents/skills/*"` |
| No broken symlinks in any host dir | `find <dir> -type l ! -exec test -e {} \;` -> 0 for codex, commandcode, opencode, cursor, pi |
| Leftover empty backup dir `~/.pi/agent/skills.backup-20260816103617` (0 B) after the hub became a symlink | `ls -d ~/.pi/agent/skills.backup-*`; `du -sh` -> 0B |
| Hermes copy is a real 660-entry directory, last written 2026-11-21 21:31 | `ls -ld ~/.hermes/skills` |
| Per-host entry counts: pi 661, claude 661, commandcode 645, opencode 643, cursor 643, codex 641 | `ls <host>/skills | wc -l` |

## 7. Special focus: `skills/video-knowledge` (reuse target for the Agent OS)

### 7.1 Architecture (module -> role, with entry points)

| Module | Role | Key API |
|---|---|---|
| `scripts/transcript_provider.py` | interchangeable transcript backends; URL/video-id normalisation, cue model, timestamp links | `class TranscriptProvider(ABC)` + `fetch(url, video_id) -> VideoMetadata` (`:89-102`), `LocalYtDlpProvider` (`:105`), `format_timestamp` (`:38`) |
| `scripts/job_manager.py` | resumable job manifest, dedupe, per-video status, artifact registry | `normalize_youtube_url` (`:23`), `JobManager(output_root, topic_title)` (`:113-195`), `update_job` (`:181`), `record_artifact` (`:190`) |
| `scripts/visual_sampler.py` | frame extraction + evidence tracking | `VisualSampler(output_dir)` (`:27`), `sample_video(video, duration_seconds, target_frame_budget=12)` (`:51`) |
| `scripts/knowledge_extractor.py` | single-video knowledge profile (concepts, techniques, trade-offs, quotes, citations, commands, recipes) | `KnowledgeExtractor(metadata).extract() -> VideoKnowledgeProfile` (`:97-224`) |
| `scripts/hierarchical_pipeline.py` | token-budget chunking, overlapping chunks, per-segment persistence, resume | `AdaptiveChunker(token_budget=4000, overlap_tokens=150)` (`:76-210`), `split_oversized_chunk` (`:177`), `HierarchicalIntermediateStore` (`:211-266`), `HierarchicalPipeline` (`:267`) |
| `scripts/semantic_extractor.py` | transcript -> canonical contract (architecture, data flow, mental models, workflows, decisions, pitfalls, agent execution contract) | `SemanticExtractor.process() -> CanonicalKnowledgeContract` (`:50-67`), `_derive_agent_execution_contract` (`:591`) |
| `scripts/synthesis_engine.py` | multi-video agreement/divergence | `SynthesisEngine(topic_title, profiles).synthesize() -> CrossVideoSynthesis` (`:29-36`) |
| `scripts/doc_generator.py` | Markdown library generation (16 artifacts: knowledge.json, knowledge-spec.json, quality-report.json, coverage-report.json, summary.md, implementation-playbook.md, source-catalog.md, glossary.md, open-questions.md, video-NN.md, cross-video-synthesis.md, knowledge-guide.md, README.md, agent-prompt-context.md) | `DocumentGenerator.generate_all() -> Dict[str, Path]` (`:43`) |
| `scripts/make_pdf.py` | dependency-free PDF renderer with clickable timestamps | `MarkdownPDFRenderer.render_markdown` (`:99-127`), `generate_pdf_from_markdown` |
| `scripts/view_projector.py` | projects contract into per-question views | `ViewProjector` |
| `scripts/models.py` | contract dataclasses (evidence, concepts, architecture, workflows, decisions, pitfalls, proposed changes, experiments) | `models.py:12-142` |
| `schema/knowledge-contract.v1.json` | versioned JSON Schema for the canonical contract; required top-level keys include `processing_status`, `question_1..5`, `quality_metrics` | `schema/knowledge-contract.v1.json:6-24` |
| `references/` | providers, layout spec, VPS deployment, extraction rubric, security | `skills/video-knowledge/references/*.md` |

### 7.2 Tests

`python3 -m unittest discover -s . -p 'test_*.py'` from `skills/video-knowledge/tests/` -> **36 tests, OK** (run 2026-11-29; `pytest` is not installed on this host, `unittest` is the working runner).

| Test file | Tests | Covers |
|---|---|---|
| `test_golden_fixtures.py` | 10 | 10 golden scenarios (raft architecture, coding walkthrough, AI agent Hermes, sparse transcript, no-captions, contradictory statements, prompt injection, visual-only presentation, minimal fireside, original failure regression) |
| `test_long_video_pipeline.py` | 12 | long-video matrix: 5/45/90 min, 3h, 4h chapters, overlap dedupe, seeded facts, cross-section contradictions, resume, coverage, oversized split, missing intervals (`tests/test_long_video_pipeline.py:1-27`) |
| `test_transcript.py` | 4 | providers and cue parsing |
| `test_job_manager.py` | 3 | URL parsing, manifest state |
| `test_visual_sampler.py` | 3 | **added in this session** - fixed-fps sampling, frame manifest, contact sheets, legacy budget behaviour preserved |
| `test_extractor.py` | 2 | extraction and clustering |
| `test_integration.py` / `test_pdf_renderer.py` | 1 / 1 | end-to-end pipeline, PDF validation |

### 7.3 Stated and observed limitations

| Limitation | Evidence |
|---|---|
| Visual sampling is budget-based, not rate-based: default 12 frames, `interval = max(5, duration // budget)` | `scripts/visual_sampler.py:51-64` (pre-session code) |
| Legacy sampler timestamps are computed as `index * interval`, i.e. arithmetic, not presentation timestamps | `scripts/visual_sampler.py:82-90` |
| Legacy sampler hard-codes a 60 s ffmpeg timeout, so long videos silently yield zero frames | `scripts/visual_sampler.py:76` |
| Legacy sampler writes no frame manifest and no contact sheets; `ExtractedFrame.is_key_change` is set `True` for every frame although no scene detection runs | `scripts/visual_sampler.py:86` |
| Extraction is transcript-driven; the pipeline degrades to `extractive_semantic_fallback` when no LLM backend is passed | `scripts/video_knowledge_cli.py:120` (`include_visuals` opt-in), schema `processing_status.extraction_mode` enum (`schema/knowledge-contract.v1.json:37-44`) |
| No OCR/vision model step: on-screen text is never read; visual evidence is frames plus timestamp labels only | `scripts/visual_sampler.py` (no OCR call anywhere in the skill; `ls scripts/`) |
| `requirements.txt` lists `yt-dlp`, `truststore` (darwin), `pillow`; PDF path needs no third-party package | `skills/video-knowledge/requirements.txt:1-6` |
| `yt-dlp` on this host is an x86_64 Homebrew build that fails on arm64 (`Bad CPU type in executable`), so the CLI's own provider cannot run as shipped; the python module (2026.10.21) works | `file /usr/local/bin/yt-dlp`; `python3 -m yt_dlp --version` -> 2026.10.21 |

### 7.4 Uncommitted extension made in this session (must be reviewed, then synced)

`git status` in the dotfiles repo reports `M skills/video-knowledge/scripts/visual_sampler.py`, `M scripts/video_knowledge_cli.py`, `?? tests/test_visual_sampler.py` (plus a pre-existing user edit to `home/.pi/agent/settings.json`).

| Added capability | Where |
|---|---|
| Explicit rate sampling `sample_video_at_fps(fps=2.0, ...)` with `-vf fps=N,scale=...,showinfo` | `scripts/visual_sampler.py` (new method) |
| Timestamps from ffmpeg `showinfo` output PTS, with an explicit `index/fps` fallback and a warning when counts disagree | same |
| `source_frame_pts()` -> nearest source-presentation-timestamp mapping, so VFR content is not treated as uniform | same |
| `probe_video()` -> duration/start_time/r_frame_rate/avg_frame_rate/nb_frames in the manifest | same |
| `frame-manifest.json` (`video-knowledge.frame-manifest.v1`) with source facts, sampling mode, and per-frame index/PTS/source-PTS | same |
| `build_contact_sheets(per_sheet=25, cols=5)` + `frame-contact-sheets/sheet-manifest.json` mapping sheets to frame ranges and times | same |
| Standalone CLI: `python3 visual_sampler.py <input> --out <dir> --fps 2 --contact-sheets` | same (module `__main__`) |
| Pipeline flags `--fps` and `--contact-sheets`; the 12-frame budget path remains the default | `scripts/video_knowledge_cli.py:185-186`, `:120-127` |

Backwards compatibility held: `sample_video(...)` is unchanged, and the new tests assert the legacy 5-second floor still applies.

**Unsynchronised state:** the hub copy `~/.agents/skills/video-knowledge/scripts/*.py` still holds the pre-session version (that is the only `diff -rq` difference among the four owned skills). A `make skills-sync` (or `scripts/sync-skills.sh --local`) is required before any other host sees the 2 FPS mode. Not run in this audit by design.

## 8. Capability matrix (skills layer)

| Capability | Status | Evidence |
|---|---|---|
| Central canonical hub with per-host wiring | implemented | `sync-skills.sh:8-24`, live symlinks verified |
| Reproducible upstream pinning | implemented | `upstream-lock.json`, `check-skill-lock.sh:1-30` |
| Offline wiring verification by binary presence | implemented | `check-skill-wiring.sh:1-17` (reports `BLOCKED` when the host binary is absent) |
| Skill security scanning and quarantine | partial | `sanitize-skills.py`; 3 quarantined, but detection is regex/heuristic and skips `tests/`, `fixtures/` (`:109`) |
| Description/frontmatter quality gate | implemented | `--validate`, 4 auto-fixes recorded |
| Skill inventory you can query (list/search/inspect) | implemented | `Makefile:16-21` targets `skills-list`, `skills-search`, `skills-inspect`, `skills-audit` |
| Change review for upstream skill updates | partial | pins are reviewed by hand in the lock; no diff-review artifact or approval record per bump |
| Usage telemetry / which skills actually get selected | missing | no instrumentation found; this audit had to infer from session text |
| Executable skills with typed I/O contracts | partial | only `video-knowledge` publishes a JSON Schema (`schema/knowledge-contract.v1.json`); the other 644 have prose contracts |
| Skill versioning beyond the upstream pin | missing | no per-skill version or changelog; `upstream-lock.json` is repo-level only |
| Cross-runtime skill parity | partial | 5 hub-mirroring hosts plus 3 host-owned dirs with divergent skills (section 6) |
| Skill capability metadata for a registry (inputs, permissions, cost) | missing | frontmatter is `name/description/license/compatibility/allowed-tools` only (`SKILL.md:1-11`) |

## Open questions / unverified

1. Whether the 116 never-mentioned skills are dead or simply selected by model without naming them - resolves with runtime selection logging.
2. Whether `~/.agents/skills/.kits/cursor-pages` and `synced/<uuid>` are still written by a live tool - resolves by checking the owning tool's state dir.
3. Whether the sanitizer's `SHIPS CODE` flag on 148 skills is a real risk or a classification artifact - resolves by reading `sanitize-skills.py` quality rules against a sample.
4. Hermes copy freshness: last write 2026-11-21, hub changed since - resolves by running the sync and diffing.
5. Whether any host other than pi/claude resolves the hub symlink correctly at runtime - file-level wiring verified only; no runtime probe was run (a `--help`-level probe cannot prove skill loading).
