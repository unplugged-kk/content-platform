# Data Ownership & Storage Boundaries

- **Last Updated**: 2026-12-07

## Core Principle: Zero Shared Databases

Every application owns its own database, migrations, and filesystem roots. Cross-application data exchange happens **exclusively** through versioned contracts and content-addressed SHA256 digests (`outputIdentity` / `artifact_digest`), never via direct cross-schema SQL queries.

```mermaid
flowchart TB
    subgraph PG1["ContentForge Postgres 16"]
        T1["users, sessions, connected_accounts (encrypted)"]
        T2["research_*, stories, artifacts, publications"]
        T3["posts/tweets (legacy queue), schedules, pg-boss"]
        T4["learning_signals, experiments, policy_activations"]
    end

    subgraph SQL2["Video Factory SQLite + Out-of-Repo FS"]
        V1["SQLite Ledger (jobs, stages, renders attestation, approvals)"]
        V2["$VIDEO_FACTORY_WORKSPACE/jobs/YYYY/MM/DD/<id>/"]
        V3["$VIDEO_FACTORY_PUBLISH_DIR/ready/<project>/YYYY/MM/"]
        V4["Exchange Root ~/.contentos/exchange (untrusted boundary)"]
    end

    subgraph DB3["Reel Factory SQLite / Postgres"]
        R1["workspaces, creator_profiles, content_ideas"]
        R2["content_briefs, hook_variants, script_versions, storyboards"]
        R3["workflow_runs, approvals, renders, quality_reports"]
        R4["Local media_root (ceh-artifact/1 folders)"]
    end

    subgraph PG4["AIOS Postgres 17"]
        A1["tasks, runs, run_steps"]
        A2["events (append-only trigger), outbox"]
        A3["approvals (immutable trigger), artifacts"]
    end

    subgraph FS5["CEH Git-Backed YAML Registry"]
        C1["registry/resources/CEH-NNNN.yaml"]
        C2["policies/policy.yaml, reports/"]
        C3["integrations/video-factory/catalog-v2.json"]
    end
```

## Storage & Backup Ownership Matrix

| Component | Primary Store | Migration Tool | Sensitive Data | Backup / Restore Mechanism |
|---|---|---|---|---|
| **ContentForge** | PostgreSQL 16 (`contentforge_pg_data`) | Drizzle Kit (`0000`–`0035`) + CI Migration Guard | Encrypted OAuth & AI API keys (`ENCRYPTION_KEY`), user sessions | `make backup` / `make restore FILE=...` (`pg_dump` / `psql`) |
| **Video Factory** | SQLite ledger + external filesystem (`$VIDEO_FACTORY_WORKSPACE`, `$VIDEO_FACTORY_PUBLISH_DIR`) | Python `ledger.py` init | None (secrets live in `~/.contentos/secrets/`, never in repo) | File backup of ledger DB + publishing library; never store media in Git |
| **Reel Factory** | SQLite (dev) / PostgreSQL 16 (prod) | SQLAlchemy 2.0 `Base.metadata` (Alembic recommended pre-prod) | Optional Instagram token via env only | `pg_dump` / SQLite file copy |
| **AIOS** | PostgreSQL 17 (`aios_dev` / `aios_test`) | Embedded SQL migrations (`0001_init.sql`) | Runtime auth read-only from host (`~/.pi/agent/auth.json`) | `pg_dump` / `psql` |
| **CEH** | Git-tracked YAML files | Git history + `ceh validate` | None (static public repo metadata only) | Git repository itself |
