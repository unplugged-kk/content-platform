# Video ingestion assessment: bradautomates/claude-video vs local `video-knowledge`

## Scope and method

Question: does https://github.com/bradautomates/claude-video (the `watch` skill) add anything the local
`/Users/kishore/git/unplugged-kk/dotfiles/skills/video-knowledge/` skill lacks, and should it be installed?

Commands run (remote cloned into `/tmp` only; nothing under `/Users/kishore/git` touched except this file):

| Command | Result |
|---|---|
| `git clone --depth 1 https://github.com/bradautomates/claude-video /tmp/claude-video` | exit 0, working tree populated |
| `curl -s -o /dev/null -w '%{http_code}' https://raw.githubusercontent.com/bradautomates/claude-video/main/README.md` | 200 |
| `curl -s -o /dev/null -w '%{http_code}' https://raw.githubusercontent.com/bradautomates/claude-video/main/skills/watch/scripts/frames.py` | 200 |
| `curl -s -o /dev/null -w '%{http_code}' https://github.com/bradautomates/claude-video` | 200 |
| `git log -1` in `/tmp/claude-video` | `03ceb42f7fa2c4439aca01752118044baabffb8f bradautomates 2026-09-25 11:25:42 +1000` |
| `python3 -m venv /tmp/tvenv; pip install pytest; /tmp/tvenv/bin/python -m pytest tests -q` | `1 failed, 248 passed in 8.62s` |
| `cd video-knowledge && python3 -m unittest discover -s tests` | `Ran 36 tests in 0.473s / OK` |

Local line numbers are relative to `dotfiles/skills/video-knowledge/`; remote line numbers are relative to the
file path named in each citation. The remote is a depth-1 clone, so history before the last commit is not
observable.

The single remote test failure is environmental, not a code defect:
`tests/test_download.py::test_actual_ytdlp_exact_track_with_inherited_all` fails with `Cannot run yt-dlp (OSError)`.
On this machine `/usr/local/bin/yt-dlp` is an x86_64 Homebrew symlink whose interpreter reports
`bad interpreter: Bad CPU type in executable`, so `yt-dlp --version` fails outright.

## Findings

### 1. What the skill is

- Name `watch`, version `0.3.2` (`skills/watch/SKILL.md:1-6`, `metadata.version: "0.3.2"` at line 6; same in `.claude-plugin/plugin.json`).
- Purpose: "Watch a video (URL or local path). Downloads with yt-dlp, extracts auto-scaled frames with ffmpeg, pulls the transcript from captions (or local WhisperX / cloud Whisper fallback), and hands the result to the agent" (`skills/watch/SKILL.md:3`); "Give an agent video evidence: a URL or local file becomes timestamped frames and a transcript" (`README.md:3`).
- Documented install methods, all present: Claude Code plugin marketplace `https://github.com/bradautomates/claude-video` then `/plugin install watch@claude-video` (`README.md:20-44`, `README.md:96-97`); executable equivalents `claude plugin marketplace add ...` (`README.md:108`); Codex via `$skill-installer` prompt (`README.md:51`) or `codex plugin marketplace add bradautomates/claude-video` (`README.md:63`); Skills CLI `npx skills add bradautomates/claude-video -g --skill watch` (`README.md:123`).
- Runtime assumptions: "Python 3.10+, FFmpeg/ffprobe, and current yt-dlp" (`README.md:155`); YouTube additionally needs a JavaScript runtime/EJS setup (`README.md:155`, `README.md:322`); "Installing the skill gives the agent instructions and scripts; it does not bundle these programs" (`README.md:155`).
- Base binary set is declared in code as `REQUIRED_BINARIES = ['ffmpeg', 'ffprobe', 'yt-dlp']` (`skills/watch/scripts/setup.py:19`).
- Pins: the base runtime has no Python dependencies to pin - "The base runtime uses only Python's standard library; optional WhisperX dependencies remain in its separate process/environment" (`skills/watch/SKILL.md:168`). The optional local ASR path is pinned to `WHISPERX_VERSION = '3.8.6'` (`skills/watch/scripts/setup.py:20`), installed by uv into a separate Python 3.12 venv at `~/.cache/watch/whisperx-venv` (`README.md:219`, `skills/watch/SKILL.md:158-168`). Default model `small`, `int8`, batch 8 (`skills/watch/SKILL.md:148`). yt-dlp is deliberately unpinned: "Keep yt-dlp on its latest release" (`README.md:303`).
- Optional cloud paths: Groq/OpenAI transcription and a Gemini video-understanding engine (default `gemini-3.7-flash`) (`README.md:189-198`, `CHANGELOG.md:10-16`).

### 2. Contract

- Invocation: `python3 "${SKILL_DIR}/scripts/watch.py" "<URL-or-local-path>" --question "<the user's question, verbatim>"` (`skills/watch/SKILL.md:92`). Input is exactly one URL or local path plus flags: `--detail`, `--fps`, `--start/--end`, `--timestamps`, `--max-frames`, `--resolution`, `--whisper`, `--sub-lang`, `--cookies*`, `--out-dir` (`skills/watch/SKILL.md:110-120`).
- Output is a Markdown report on stdout - not a file, not JSON: header `# watch: video report` (`skills/watch/scripts/watch.py:300`), bullet summary (`watch.py:301-360`), `## Frames` with one bullet per frame carrying path, `t=MM:SS` and `reason` (`watch.py:377-395`), `## Transcript` as a fenced block (`watch.py:396-408`), `## Unavailable evidence` on failure (`watch.py:414-416`), trailing `_Work dir: ... delete when done._` (`watch.py:420`). Exit code 1 only when nothing usable was produced (`watch.py:422`).
- Frames are sampled, and the rate is derived from a frame budget rather than requested directly: "Auto-fps targets a frame budget, not a fixed rate" (`skills/watch/scripts/frames.py:2-8`); `auto_fps` targets 12/40/60/80/100 frames by duration bucket (`frames.py:158-174`). Detail caps: `efficient` 50, `balanced` 100, `token-burner` uncapped (`README.md:252-255`), restated in the skill (`SKILL.md:58-61`).
- No frame manifest on disk. A repo-wide `grep -rn "manifest\|contact.sheet\|tile\|montage\|sheet" --include=*.py --include=*.md` over `skills/watch` returned zero matches. The only structured output is stdout JSON when `frames.py` runs directly (`frames.py:749-758`: `meta`, `fps`, `target`, `focused`, `deduped_count`, `frames[]` with `index`, `timestamp_seconds`, `path`, `reason`); `watch.py` never reads or writes that JSON - it only prints the report (`watch.py:377-420`).
- No contact sheets. No evidence IDs: frames are addressed by filesystem path plus timestamp (`watch.py:386-392`), and the only taxonomy is the free-text `reason` field - `uniform` (`frames.py:216`), `keyframe`/`scene` (`frames.py:517-655`), `transcript-cue` (`frames.py:379`).
- Transcript is not required. Native captions come first and are the only mandatory-free path (`SKILL.md:3`); a caption-only pass skips the media download (`README.md:265`). Fallbacks are `whisperx` (local), `groq`, `openai`, or `none` (`SKILL.md:67-73`, `SKILL.md:142-156`).
- No-caption behaviour is reported, not silently degraded: `track_available = False` (`watch.py:177`) sets `transcript_state = "fallback disabled; no captions available"` (`watch.py:286`) or `"no audio stream"` (`watch.py:288`); the report prints that state in place of the transcript and adds "Re-run with `--detail balanced` for visual evidence" (`watch.py:404-408`), while the frame path still runs. Caption-less input is a labelled partial result, never a hard failure.

### 3. Implementation reality

- Scripts: ten files under `skills/watch/scripts/` - `watch.py` (430 lines, orchestrator), `frames.py` (758), `whisper.py` (425), `setup.py` (338), `download.py` (207), `config.py` (174), `gemini.py` (162), `local_whisperx.py` (147), `transcribe.py` (113), `runtime.py` (35), plus `hooks/scripts/check-setup.sh` (16). The bundled set is listed at `SKILL.md:168`; line counts from `wc -l` on the clone.
- Shell-outs: `ffprobe` for metadata (`frames.py:86-88`); `ffmpeg` with `showinfo` for uniform frames (`frames.py:216`), scene candidates (`frames.py:267`), cue frames (`frames.py:372`) and keyframes (`frames.py:623`); `yt-dlp` for captions and media (`download.py:134`, `download.py:199`); the WhisperX console script inside its own venv for local ASR (`local_whisperx.py:56-58`). The Gemini path is stdlib HTTP via `urllib.request` (`gemini.py:15-16`), so no `requests` dependency.
- Error handling mostly refuses to lie: subprocess helper with timeouts plus bounded `diagnostic()` (`frames.py:85-110`, `frames.py:118`); `_emitted_frames` raises `SystemExit("ffmpeg output is missing valid frame timestamps; refusing to mislabel images.")` when showinfo stamps do not match emitted files (`frames.py:144-156`) and asserts stamps are non-decreasing (`frames.py:150-151`); captions survive media/probe failures ("Successful captions survive download, decoding, or probe failures", `README.md:284`); no silent engine downgrade ("**No silent fallback.**", `SKILL.md:104`, `watch.py:81-91`).
- Frame rate is configurable but hard-capped: `MAX_FPS = 2.0` (`frames.py:23`), applied in `_clamp_fps` (`frames.py:52-55`) and again in `extract` as `rate = min(fps, MAX_FPS, max_frames / (end - start))` (`frames.py:209`). `--fps` is honoured (`frames.py:708-709`, `frames.py:737-739`) and documented as "at most 2 fps" (`SKILL.md:115`, `README.md:265`). 2 FPS is a ceiling, not a floor: `--fps 3` silently yields 2.
- Timestamps come from presentation timestamps, not index arithmetic. The filter chain appends `showinfo` (`frames.py:216`) and frames are built as `offset + stamps[i]` parsed by `SHOWINFO_TS_RE = re.compile(r"pts_time:([^\s]+)")` (`frames.py:42`, `frames.py:145-146`), with `offset` the `-ss` seek point (`frames.py:211`, `frames.py:219`). There is no index fallback: mismatch is fatal (`frames.py:144-156`). Contrast the local skill, which falls back to `i/fps` (section 5).
- Sampling engines: uniform bucket selection `select='isnan(prev_selected_t)+gt(floor(t*rate),floor(prev_selected_t*rate))'` so each bucket keeps the first real frame (`frames.py:213-216`); scene candidates `select='eq(n\,0)+gt(scene\,0.20)'` (`frames.py:267`, `SCENE_THRESHOLD = 0.20` line 24); keyframe engine (`frames.py:584`); scene-or-uniform chooser with static-clip floor `SCENE_MIN_FRAMES = 8` (`frames.py:30`, `frames.py:517-565`); uniform fallback when keyframes are too sparse, `KEYFRAME_MIN = 4` (`frames.py:33`, `frames.py:584-655`); focus-mode denser budget (`frames.py:177-195`); pinned cue timestamps reserving budget first (`frames.py:301-395`); 16x16 RGB mean-difference dedup, `DEDUP_THUMB = 16` / `DEDUP_THRESHOLD = 2.0` (`frames.py:40-41`, `frames.py:419-468`, `frames.py:470-515`).

### 4. Licence, author, last commit, vendored code

- MIT (`LICENSE:1-3`: "MIT License / Copyright (c) 2026 Bradley Bonanno"), declared again at `SKILL.md:4` and `.claude-plugin/plugin.json`.
- Author Bradley Bonanno, owner `bradautomates` (`.claude-plugin/plugin.json` author block, `LICENSE:3`, `git log -1` author `bradautomates <bradley_bonanno@outlook.com>`).
- Last commit `03ceb42f7fa2c4439aca01752118044baabffb8f`, `2026-09-25 11:25:42 +1000`, subject `chore: release 0.3.2` (`git log -1`; `CHANGELOG.md:5` dates the release).
- Vendored code: none found. No `Copyright`/`SPDX`/third-party header in any script (`grep -rn "Copyright\|third-party\|SPDX" skills/watch/scripts/*.py` returned nothing). One behavioural attribution without code reuse: "Matching the reference fork's behaviour" (`frames.py:27-28`). `build-skill.sh` and `dev-sync.sh` are repo tooling, not third-party (`README.md:344`).

### 5. Comparison with local `video-knowledge`

Verified local state: `python3 -m unittest discover -s tests` gives `Ran 36 tests ... OK`; eleven scripts including `visual_sampler.py`, `hierarchical_pipeline.py`, `knowledge_extractor.py`, `semantic_extractor.py`, `doc_generator.py`, `make_pdf.py`; `schema/knowledge-contract.v1.json` (draft 2020-12, `contract_version` enum `1.0.0`, required `sources`, `question_1..5`, `quality_metrics`); `requirements.txt` pins `yt-dlp>=2024.08.01` and `pillow>=10.0.0`.

| Capability | Remote `watch` | Local `video-knowledge` | Winner |
|---|---|---|---|
| Input | one URL or local path (`SKILL.md:92`) | many URLs/IDs/local files, `nargs="*"` (`scripts/video_knowledge_cli.py:189`) | local |
| Primary output | Markdown report to stdout (`watch.py:300-420`) | knowledge library: Markdown + PDF + `agent-prompt-context.md` (`SKILL.md:3`, `scripts/doc_generator.py:59`) | local |
| Machine contract | none on disk; stdout JSON only from `frames.py` (`frames.py:749-758`) | versioned JSON Schema `schema/knowledge-contract.v1.json` plus `--json` flag (`video_knowledge_cli.py:204`) | local |
| Frame manifest | none | `frame-manifest.json`, `schema: video-knowledge.frame-manifest.v1`, records format start_time, r_frame_rate, sampling mode/fps/interval and `timestamp_source` (`scripts/visual_sampler.py:241-273`) | local |
| Source-frame PTS mapping | none (post-resample PTS only) | nearest source-frame PTS per frame via `source_frame_pts` + `bisect` (`visual_sampler.py:130-155`, `visual_sampler.py:201-218`), recorded as `source_pts_seconds` (`visual_sampler.py:268`) | local |
| Contact sheets | none | `build_contact_sheets` tiles via ffmpeg `tile=` and writes `sheet-manifest.json` with `frame_index_range` and `time_range` (`visual_sampler.py:277-338`) | local |
| Evidence IDs | none | `evidence_id: str  # e.g. "ev-001"` (`scripts/models.py:36`), referenced from 11+ model classes (`models.py:54-209`) | local |
| Explicit fps | `--fps`, capped at `MAX_FPS = 2.0` (`frames.py:23`, `frames.py:209`) | `--fps` any positive value, default 2.0, no cap (`visual_sampler.py:156-163`, `video_knowledge_cli.py:194`) | local |
| PTS honesty on the fps path | showinfo PTS; aborts if counts mismatch (`frames.py:144-156`) | showinfo PTS; falls back to `i/fps` with a warning on mismatch (`visual_sampler.py:192-198`) | tie (remote stricter, local more available) |
| Default (non-fps) sampler | scene/keyframe engines + RGB dedup (`frames.py:517-655`) | plain `fps=1/interval` with `interval = max(5, duration//budget)` and timestamps from index arithmetic `ts = i * interval` (`visual_sampler.py:76`, `visual_sampler.py:94`); docstring claims "perceptual deduplication" (`visual_sampler.py:69`) but no dedup or scene detection runs, and `is_key_change=True` is hardcoded (`visual_sampler.py:102`) | remote |
| Visual dedup | 16x16 RGB mean-difference, `DEDUP_THRESHOLD = 2.0`, `--no-dedup` (`frames.py:40-41`, `frames.py:470-515`) | none implemented | remote |
| Focus window with denser budget | `--start/--end` plus `auto_fps_focus` (`frames.py:177-195`) | hierarchical token chunking, no visual focus window (`video_knowledge_cli.py:197-198`) | remote |
| Pin frames at transcript cues | `--timestamps`, budget-reserved (`frames.py:301-395`) | timestamp clustering into segments (`scripts/knowledge_extractor.py`), no cue re-extraction | remote |
| Transcript fallback | native captions, then WhisperX 3.8.6 / Groq / OpenAI / none (`SKILL.md:67-73`) | yt-dlp captions, DeepAPI, or mock provider (`scripts/transcript_provider.py:105-340`) | tie (remote adds keyless local ASR) |
| No-caption handling | labelled partial result, frames still produced (`watch.py:286-288`, `watch.py:404-408`) | hard `processing_status.state = "failed"` with `has_captions=False` and a zero-cue warning (`scripts/hierarchical_pipeline.py:321-330`); visuals are opt-in `--visuals` (`video_knowledge_cli.py:193`) | remote |
| Whole-video model review | Gemini engine (`gemini.py`, `CHANGELOG.md:10-14`) | none | remote |
| Long-video guardrails | token-burner warning above 250 frames (`watch.py:362`), sparse-coverage warning over 600s (`watch.py:370`) | hierarchical chunking with concurrency (`video_knowledge_cli.py:197-199`) | local |
| Test coverage | 248 passed, 1 environment-failed | 36 passed unittest tests | remote (breadth) |

What the remote genuinely adds, in order of value:

1. Real scene-change/keyframe selection with uniform fallback (`frames.py:517-655`) - the capability the local module docstring advertises but the code does not implement (`visual_sampler.py:2-4` vs `visual_sampler.py:63-107`).
2. Perceptual near-duplicate removal by RGB thumbnail delta (`frames.py:419-515`). The local skill has no dedup code at all.
3. `--timestamps` cue pinning with budget reservation (`frames.py:301-395`) and `--start/--end` focus with a denser budget (`frames.py:177-195`).
4. A keyless local ASR path (WhisperX 3.8.6 in an isolated venv, `setup.py:20`).
5. A Gemini whole-video engine, orthogonal to frame pipelines because it bypasses frames entirely (`watch.py:33-91`).

What it does not add: no machine contract, no manifest, no contact sheets, no evidence IDs, no source-PTS fidelity, no uncapped fps. Those are exactly the local strengths.

### 6. Recommendation

**Do not install.** Installing `watch` would add a second, incompatible pipeline whose output is a prose report with no schema, no `frame-manifest.json`, and no evidence IDs - the foundation the local contract rests on - so it would compete with the local skill rather than compose with it. Its 2 FPS ceiling (`frames.py:23`) sits below the local sampler, which is uncapped, and it persists no frame metadata.

**Instead, adapt three MIT-licensed behaviours into the local sampler**, keeping the local manifest schema as the only contract:

1. Port `dedupe_perceptual` (`frames.py:419-515`) into `scripts/visual_sampler.py` and record `deduped_count` plus the surviving frame indices in `frame-manifest.json`, so dedup is auditable instead of implied.
2. Port scene candidate selection with even sampling across the cap (`extract_scene_candidates` `frames.py:231-288`, `_even_sample` `frames.py:397-417`) and the keyframe-with-uniform-fallback chooser (`frames.py:584-655`) as an alternative to `sample_video`'s `fps=1/interval`; either way delete the false "perceptual deduplication" claim at `visual_sampler.py:69`.
3. Port `extract_at_timestamps` (`frames.py:330-395`) so transcript cue times can be re-extracted as pinned frames without a second full pass. The local `knowledge_extractor.py` already produces those cue times, so this is the cheapest capability gain.

Do not port the Gemini engine: it inverts the local evidence model, since the answer comes from a model rather than from inspectable frames. Do not port the WhisperX installer (about 1.5 GB, 8 GB RAM, "Apple Silicon macOS is verified; Linux/Windows recipes and Intel macOS are untested", `SKILL.md:67`) unless no-caption videos become a real workload. If they do, port the caption-absent reporting only (`watch.py:286-288`), because the local pipeline currently fails the whole job (`hierarchical_pipeline.py:321-330`).

Local defects found while comparing, worth fixing regardless:

- `visual_sampler.py:69` claims perceptual deduplication that `sample_video` does not perform.
- `visual_sampler.py:102` hardcodes `is_key_change=True` for every budget-sampled frame, making the field meaningless.
- `visual_sampler.py:94` derives timestamps from `i * interval` on the default path while the fps path is PTS-honest. Either route the default path through `showinfo` or label that path's `timestamp_source` as index arithmetic in the manifest, as the fps path already does for its fallback (`visual_sampler.py:258`).

## Unverified / could not check

- Remote commit history and contributors: depth-1 clone, so `git rev-list --count HEAD` returns 1 and earlier commits and tags are invisible.
- Remote test suite is not fully green here: 1 of 249 tests failed because the installed `/usr/local/bin/yt-dlp` cannot execute on this arm64 machine (`bad interpreter: Bad CPU type in executable`). That test's pass/fail on a working yt-dlp install was not verified.
- The remote Gemini engine was not exercised: no `GEMINI_API_KEY` is configured and no request was made to `generativelanguage.googleapis.com`.
- The remote WhisperX path was not exercised: it needs roughly 1.5 GB of models, a uv-managed Python 3.12 venv and 8 GB RAM (`SKILL.md:67`, `README.md:219`).
- Actual 2 FPS output on a real clip was not measured; the ceiling is proven from source (`frames.py:23`, `frames.py:209`), not by an end-to-end run.
- Non-YouTube sources (Vimeo, TikTok, and similar) depend on yt-dlp, which is non-functional here, so those paths were not run (`README.md:322`).
- The local directory is not a git repository (`git status` in `/Users/kishore/git/unplugged-kk` reports "not a git repository"), so no local commit provenance could be cited, only file mtimes.
