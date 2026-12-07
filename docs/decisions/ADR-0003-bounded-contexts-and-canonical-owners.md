# ADR-0003: Bounded Contexts and Canonical Capability Ownership

- **Status**: Accepted
- **Date**: 2026-12-07

## Context
Our Phase 0 audit uncovered substantial overlap across the five repositories: three Creator Studio UIs, three video/FFmpeg pipelines, two Instagram publishers, two copies of the CEH catalog v2 reader, and four approval mechanisms.

## Decision
Establish clear canonical owners (detailed in `docs/architecture/BOUNDED-CONTEXTS.md` and `docs/audits/CAPABILITY-MATRIX.md`):
- **ContentForge**: Canonical owner of discovery, research, strategy/campaigns, editorial calendar, social OAuth & multi-platform publishing, observed analytics/learning, and user authentication.
- **Reel Factory**: Canonical owner of short-form video creator workflow (brief -> hooks -> immutable script versions -> editorial critique -> storyboard -> review UX). Delegates production rendering/QA to Video Factory and live social publishing to ContentForge over time.
- **Video Factory**: Canonical media-production engine (HyperFrames, Remotion, MPT, FFmpeg, multilingual TTS/ASR, captions, `look/1` presets, technical/audio/visual QA, out-of-repo artifact storage/export).
- **AIOS**: Canonical domain-agnostic agent runtime control plane (tasks, runs, events, outbox, dual-hash immutable approvals). Must never absorb content-specific logic.
- **CEH**: Canonical governance, static security/licence evaluation, upstream pinning, and read-only `ceh-video-factory-catalog/2` publisher. Consumers must never execute catalog instructions as code.

## Consequences
No working capabilities are deleted during Phase 3 migration. Duplicate implementations (e.g., Reel Factory's local FFmpeg adapter) are retained as offline/dev fallbacks until Phase 6 integrations are validated end-to-end.
