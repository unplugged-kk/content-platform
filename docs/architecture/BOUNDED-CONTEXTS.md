# Bounded Contexts & Canonical Ownership

- **Last Updated**: 2026-12-07

```mermaid
flowchart LR
    subgraph C1["Editorial & Growth Context (ContentForge)"]
        D1["Discovery & Research"]
        D2["Campaigns & Editorial Calendar"]
        D3["Multi-Channel Publishing & OAuth"]
        D4["Observed Analytics & Learning"]
        D5["User Auth & Multi-Tenant Isolation"]
    end

    subgraph C2["Short-Form Production Context (Reel Factory)"]
        R1["Reel Briefs & Hook Diagnostics"]
        R2["Immutable Script Versions & Critic"]
        R3["Storyboards & Beat Pacing"]
        R4["Creator Short-Form Review UX"]
    end

    subgraph C3["Media Engine Context (Video Factory)"]
        V1["HyperFrames / Remotion / MPT / FFmpeg"]
        V2["Multilingual TTS & ASR Captions"]
        V3["Look/1 Presets & SceneKit"]
        V4["Technical / Audio / Visual QA"]
        V5["Out-of-Repo Artifact Storage & Export"]
    end

    subgraph C4["Agent OS Context (AIOS)"]
        A1["Generic Task & Run Lifecycle"]
        A2["Runtime Adapters (pi, CLI, fake)"]
        A3["Append-Only Event Stream & Outbox"]
        A4["Dual-Hash Immutable Approvals"]
    end

    subgraph C5["Capability Governance Context (CEH)"]
        G1["Upstream Repo & Skill Registry"]
        G2["Static Security & Licence Gates"]
        G3["Commit & Digest Pinning"]
        G4["Read-Only Catalog v2 Publication"]
    end

    C1 -->|"video-factory.contract.v1"| C3
    C2 -->|"video-factory.contract.v1"| C3
    C2 -->|"PublishingRequest"| C1
    C1 -.->|"Agent Run API"| C4
    C2 -.->|"Agent Run API"| C4
    C5 -->|"ceh-video-factory-catalog/2"| C3
    C5 -->|"ceh-video-factory-catalog/2"| C2
```

## Context Boundaries & Explicit Rules

### 1. ContentForge (`apps/contentforge`)
- **Owns**: Content discovery, research dossiers, audience/topic strategy, campaigns, editorial calendar & scheduling, social account OAuth & multi-platform publishing (X, LinkedIn, Instagram, Threads, YouTube), observed performance analytics, learning/experimentation, and user authentication.
- **Delegates**: Heavy video rendering, TTS/ASR, and media QA to **Video Factory** via `video-factory.contract.v1`.
- **Preserves**: Legacy `posts`/`tweets` queue alongside new Story -> Artifact -> Publication pipeline; single human+autonomy activation path (`Phase 29.3/29.4`); display-only CopilotKit UI.

### 2. Reel Factory (`apps/reel-factory`)
- **Owns**: Creator-facing short-form video lifecycle (intake -> brief -> hook diagnostics -> immutable script versions -> editorial critique -> storyboard -> review/approval UX).
- **Delegates (Target)**:
  - Production video rendering, TTS/ASR, and technical/audio/visual QA -> **Video Factory** (retaining its native `FFmpegRendererAdapter` only as a lightweight offline/CI smoke fallback).
  - Live Instagram/YouTube OAuth & publishing -> **ContentForge** (avoids duplicating OAuth credentials and rate-limit state).
  - Long-term post-publish analytics aggregation -> **ContentForge**.

### 3. Video Factory (`apps/video-factory`)
- **Owns**: Canonical media-production engine — HyperFrames (`0.8.114` pinned), Remotion, MoneyPrinterTurbo, FFmpeg, multilingual TTS (Kokoro, Chatterbox) & ASR (`whisper.cpp`), word-level captions, `look/1` presets, `scenekit`, technical/audio/visual QA gates, ledger render attestations, and out-of-repo artifact storage/export.
- **Non-Goals (Preserved)**: Never owns live social publishing OAuth, user accounts, or paid cloud spend by default.

### 4. AIOS (`services/aios`)
- **Owns**: Domain-agnostic agent runtime control plane — task/run state machine, pluggable CLI/agent runtime adapters (`pi`, `fake`, future `claude`/`codex`), append-only event log with SSE cursor replay, transactional outbox, crash reconciliation, and Postgres-enforced dual-hash immutable approvals.
- **Strict Boundary**: **Must never become content-specific.** Deployed as an independent Go service (`aiosd`) consumed over HTTP/SSE. Zero imports from `apps/*`.

### 5. Creative Engineering Hub (`apps/ceh`)
- **Owns**: Discovery, static security/licence evaluation, upstream tracking, commit/digest pinning, approval lifecycle (`DISCOVERED` -> `APPROVED` -> `PRODUCTION`), skills library, and publication of SHA256-sealed `ceh-video-factory-catalog/2`.
- **Strict Boundary**: Read-only governance source of truth. Consumers MUST fail closed on digest/schema/licence violations and MUST NEVER execute catalog workflow guidance as trusted code.
