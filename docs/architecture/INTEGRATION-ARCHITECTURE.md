# API & Event Integration Architecture

- **Last Updated**: 2026-12-07

## 1. Integration Topology

```mermaid
sequenceDiagram
    autonumber
    participant CF as ContentForge / Reel Factory
    participant EX as Exchange Root / HTTP API
    participant VF as Video Factory Worker
    participant CEH as CEH Catalog v2 (Read-Only)
    participant AIOS as AIOS Control Plane

    Note over VF,CEH: Opt-in, fail-closed SHA256 digest check
    VF->>CEH: Load catalog-v2.json + verify expected digest
    CEH-->>VF: Verified capability metadata (never executed)

    Note over CF,VF: Async media production (video-factory.contract.v1)
    CF->>EX: Write VideoFactoryJobRequest (jobId, format, script, voice, render)
    VF->>EX: Claim job -> work/ -> run contentos production
    VF-->>CF: Readiness manifest.json (:4300) + observational status
    VF->>EX: Write VideoFactoryOutputRef (outputIdentity=sha256, MP4 bytes, QA)
    CF->>EX: Verify outputIdentity + ingest into domain store

    Note over CF,AIOS: Sync control + SSE event stream (aios-task-approval/1)
    CF->>AIOS: POST /api/tasks -> POST /api/tasks/{id}/runs
    AIOS-->>CF: GET /api/runs/{id}/events?after=seq (SSE, at-least-once)
    AIOS-->>CF: Approval requested (payload_hash + action_hash + expires_at)
    CF->>AIOS: POST /api/approvals/{id}/decision (approved/rejected)
    AIOS->>AIOS: Executor gate re-derives dual hashes before side effect
```

## 2. Verified Integration Contracts

| Contract | Schema File | Transport | Sync / Async | Producer -> Consumer | Idempotency & Correlation |
|---|---|---|---|---|---|
| **`video-factory.contract.v1`** | `schemas/video-factory-job.v1.schema.json` | Filesystem exchange root (`~/.contentos/exchange`) now; transport-neutral HTTP later | Async job queue + sync readiness poll (`:4300`) | ContentForge / Reel Factory -> Video Factory | Keyed by `jobId`; output verified by `outputIdentity` (SHA256 hex of MP4 bytes); `reclaimCount` capped at 3. |
| **`ceh-video-factory-catalog/2`** | `schemas/ceh-catalog.v2.schema.json` | Local read-only JSON file + out-of-band pinned SHA256 digest | Pull (read-only) | CEH -> Video Factory, Reel Factory | Deterministic canonical JSON SHA256 (`digest`); fail-closed on any mismatch, unknown key, or restricted licence. |
| **`ceh-artifact/1`** | `schemas/ceh-artifact.v1.schema.json` | Output directory contract (`manifest.json`, `output.mp4`, `sources.json`, `quality-report.json`) | File artifact | Video Factory / Reel Factory -> Reviewers & Downstream | Immutable `artifact_digest` (SHA256 of final MP4). |
| **`aios-task-approval/1`** | `schemas/aios-task-approval.v1.schema.json` | HTTP REST + SSE (`GET /api/runs/{id}/events?after=N`) | Sync commands + Async SSE/Outbox | ContentForge / Reel Factory <-> AIOS | Producer `event_key` unique per `(run_id, event_key)`; dual-hash (`payload_hash`, `action_hash`) + `policy_version` + DB-clock `expires_at`. |

## 3. Compatibility & Versioning Rules

1. **Additive-Only Minor Evolution**: Optional fields may be added to an existing schema version without breaking consumers; removing/renaming fields or changing semantics requires a new major version (`v2`, `/3`, etc.).
2. **Strict Unknown-Field Rejection Where Security-Critical**: `ceh-video-factory-catalog/2` uses `additionalProperties: false` deliberately so unreviewed metadata cannot slip past governance.
3. **No Shared Runtime Dependency Across Languages**: Python (`video-factory`, `reel-factory`, `ceh`), TypeScript (`contentforge`), and Go (`aios`) validate against the JSON Schemas in `schemas/` without sharing a runtime library or mono-package.
4. **Error Handling**: Every cross-app boundary fails closed on integrity/auth errors and surfaces explicit status codes (`unknown` / `unavailable` rather than fabricating success).
