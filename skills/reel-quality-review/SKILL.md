---
name: reel-quality-review
version: 1.0.0
description: Independent technical, audio, visual, editorial, and licence QA before creator approval.
compatibility: [claude-code, codex, cursor, pi]
licence: ORIGINAL
---

# Reel Quality Review Skill

## Checks
1. **Technical**: ffprobe integrity, 1080x1920 resolution, >=24 fps, H.264/AAC streams, duration bounds.
2. **Audio**: ebur128 integrated loudness, true-peak clipping (<= -0.5 dBFS), non-silent track (> -60 LUFS).
3. **Visual**: blackdetect (>1.0s), freezedetect (>2.5s), safe-zone profile declaration.
4. **Editorial & Licence**: script completeness, commercial asset licence clearance.

## Gate Policy
- Any `CRITICAL` check with `FAIL` or `UNKNOWN` blocks approval and publishing.
- The agent that wrote the script or ran the render must never approve its own artifact.
