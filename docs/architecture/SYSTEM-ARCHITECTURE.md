# System Architecture — Content Platform

- **Status**: Approved Target Architecture (Phase 1)
- **Last Updated**: 2026-12-07
- **Consolidation Model**: Hybrid Polyglot Monorepo (Option C — see `docs/decisions/ADR-0001-consolidation-strategy.md`)

---

## 1. System Context Diagram

```mermaid
flowchart TB
    Creator["Creator / Operator"]

    subgraph Platform["content-platform (Hybrid Polyglot Monorepo)"]
        CF["ContentForge\n(apps/contentforge)\nDiscovery · Strategy · Calendar\nPublishing · Analytics · Auth"]
        RF["Reel Factory\n(apps/reel-factory)\nShort-Form Lifecycle\nBrief · Hooks · Script · Storyboard"]
        VF["Video Factory\n(apps/video-factory)\nCanonical Media Engine\nHyperFrames · FFmpeg · TTS · ASR · QA"]
        AIOS["AIOS Control Plane\n(services/aios)\nGeneric Agent Runtime\nTasks · Runs · Events · Approvals"]
        CEH["Creative Engineering Hub\n(apps/ceh)\nGovernance Registry · Security/Licence\nVersion/Digest Pinning · Catalog v2"]
    end

    Social["Social Platforms\n(X, LinkedIn, Instagram,\nThreads, YouTube)"]
    LLMs["AI / LLM Providers\n(Local Ollama, OpenAI-compat,\nAnthropic, Pi Agents)"]
    Upstream["Upstream OSS Repos\n& Creative Skills"]

    Creator -->|"Web UI (Auth0 / OAuth)"| CF
    Creator -->|"Short-Form Studio"| RF
    Creator -->|"Local CLI / Studio (:4310)"| VF
    Creator -->|"Governance CLI (ceh)"| CEH

    CF -->|"video-factory.contract.v1\n(Exchange Folder / HTTP)"| VF
    RF -->|"video-factory.contract.v1\n(RenderRequest)"| VF
    RF -->|"PublishingRequest\n(Target Phase 6)"| CF
    CF -.->|"Task / Run / Approval\n(HTTP + SSE)"| AIOS
    RF -.->|"Agent Run Delegation\n(HTTP + SSE)"| AIOS

    CEH -->|"Read-only SHA256-pinned\nceh-video-factory-catalog/2"| VF
    CEH -->|"Read-only SHA256-pinned\nceh-video-factory-catalog/2"| RF

    CF --> Social
    CF --> LLMs
    AIOS --> LLMs
    CEH -->|"Static inspection only"| Upstream
```

---

## 2. Application & Component Architecture

```mermaid
flowchart LR
    subgraph CF["apps/contentforge (Node 20 · TS · Express 5 · React 18)"]
        CF_UI["Web Workspace\n(CopilotKit Display-Only)"]
        CF_API["REST API + Auth0/Passport"]
        CF_JOBS["pg-boss + node-cron"]
        CF_PG[("Postgres 16\n(36 Drizzle Migrations)")]
        CF_UI --> CF_API --> CF_PG
        CF_JOBS --> CF_PG
    end

    subgraph RF["apps/reel-factory (Python 3.12 · FastAPI · React 19)"]
        RF_UI["Reels Creator Studio"]
        RF_API["FastAPI /api/v1"]
        RF_WF["LocalWorkflowEngine\n+ 8 Specialist Agents"]
        RF_DB[("SQLite / Postgres\n(SQLAlchemy 2.0)")]
        RF_UI --> RF_API --> RF_WF --> RF_DB
    end

    subgraph VF["apps/video-factory (Python 3.12 · Node 22 · Apple Silicon)"]
        VF_CLI["contentos CLI + Studio (:4310)"]
        VF_WRK["factory_worker.mjs (:4300)"]
        VF_PIPE["Artifact-First Pipeline\nHyperFrames 0.8.114 · Remotion · MPT\nKokoro · whisper.cpp · QA"]
        VF_SQL[("SQLite Ledger")]
        VF_FS[("Out-of-Repo Storage\nWorkspace + Publishing Library")]
        VF_CLI --> VF_PIPE
        VF_WRK --> VF_PIPE
        VF_PIPE --> VF_SQL
        VF_PIPE --> VF_FS
    end

    subgraph AIOS["services/aios (Go 1.26 · pgx/v5)"]
        AIOS_API["HTTP + SSE /api/*"]
        AIOS_ENG["State Machine + Reconciler\n+ Fail-Closed Executor Gate"]
        AIOS_RT["Runtime Adapters\n(piadapter, fake)"]
        AIOS_PG[("Postgres 17\n(Immutable Triggers + Outbox)")]
        AIOS_API --> AIOS_ENG --> AIOS_RT
        AIOS_ENG --> AIOS_PG
    end

    subgraph CEH["apps/ceh (Python 3.11+ · PyYAML)"]
        CEH_CLI["ceh CLI"]
        CEH_REG[("YAML Registry\n+ Policies")]
        CEH_CAT["catalog-v2.json\n(SHA256-sealed)"]
        CEH_CLI --> CEH_REG --> CEH_CAT
    end
```

---

## 3. Target Repository Structure

The smallest layout that preserves each app's native toolchain and supports independent development, testing, and deployment without empty abstraction packages:

```text
content-platform/
├── apps/
│   ├── contentforge/          # Node 20 / TS / Express / React 18 / Drizzle / Postgres
│   ├── video-factory/         # Python 3.12 / Node 22 (HyperFrames 0.8.114) / SQLite
│   ├── reel-factory/          # Python 3.12 / FastAPI / React 19 / SQLAlchemy
│   └── ceh/                   # Python 3.11+ / YAML Registry / Governance CLI
├── services/
│   └── aios/                  # Go 1.26 / Postgres 17 / Generic Agent OS (zero app imports)
├── schemas/                   # Language-neutral JSON Schemas (only verified cross-app contracts)
│   ├── ceh-catalog.v2.schema.json
│   ├── ceh-artifact.v1.schema.json
│   ├── video-factory-job.v1.schema.json
│   └── aios-task-approval.v1.schema.json
├── tests/
│   └── contracts/             # Cross-app contract validation & compatibility suite
├── tools/                     # History-preserving migration, verification, and doctor scripts
├── docs/
│   ├── audits/                # Phase 0 living audit reports & capability matrix
│   ├── architecture/          # System, bounded contexts, integration, data ownership
│   ├── decisions/             # ADRs
│   ├── migration/             # Plan, sources, ledger, validation report
│   └── operations/            # Runbook, backup/restore, rollback
├── .github/workflows/         # Path-aware CI per component + shared contract CI
├── Makefile                   # Thin root delegator to native app commands
├── AGENTS.md                  # Platform-wide agent guardrails & boundaries
└── README.md
```

**Deliberately Omitted**: `packages/python/`, `packages/typescript/`, `packages/clients/`, `integrations/`, and `infrastructure/` are **not** created empty. They will only be introduced when at least two migrated apps share code that cannot be solved more simply by a JSON Schema.

---

## 4. Deployment Architecture

```mermaid
flowchart TB
    subgraph VPS["VPS / Cloud Host (Docker Compose + Cloudflare Tunnel)"]
        CF_PROD["ContentForge Container\n(Node 20 Alpine, :5000)\n+ Postgres 16 Volume"]
        RF_PROD["Reel Factory Container\n(Optional / Phase 6, :8000)\n+ Postgres 16"]
    end

    subgraph Mac["Apple Silicon Workstation (Local-First Hardware)"]
        VF_HOST["Video Factory Worker\n(HyperFrames + Kokoro + whisper.cpp + FFmpeg)\nReadiness :4300 · Studio :4310"]
        VF_MPT["Docker: MoneyPrinterTurbo (:8081)"]
        EXCH["Exchange Root\n~/.contentos/exchange\n(Mounted Data-Only)"]
        AIOS_HOST["aiosd Binary (:8080)\n+ Postgres 17 (:55433)"]
        CEH_HOST["ceh CLI (Local Governance)"]
    end

    CF_PROD <-->|"Tailscale / Mounted Exchange\n(video-factory.contract.v1)"| EXCH
    VF_HOST <--> EXCH
    VF_HOST --> VF_MPT
```

---

## 5. Developer Workflow & AI Agent Integration Model

- **Native First**: Engineers and agents work inside `apps/<name>` or `services/aios` using that project's native toolchain (`npm`, `uv`, `pytest`, `go`). Root `Makefile` targets (`make dev-contentforge`, `make test-aios`, etc.) strictly delegate to native commands.
- **No Silent Cross-Boundary Coupling**:
  - `services/aios` must NEVER import or reference content-platform business concepts.
  - `apps/ceh` catalog output is strictly data; consumers (`video-factory`, `reel-factory`) MUST verify SHA256 digests and NEVER execute catalog instructions as code.
  - AIOS is the canonical runtime for generic autonomous agent execution with dual-hash approvals; ContentForge's CopilotKit remains display-only with Postgres as the source of truth.
