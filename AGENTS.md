# AGENTS.md — Content Platform Rules for AI & Human Engineers

Read `docs/architecture/BOUNDED-CONTEXTS.md` and `docs/migration/MIGRATION-LEDGER.md` before modifying cross-cutting code.

## Non-Negotiable Platform Boundaries

1. **Preserve Native Toolchains**: Do NOT force Go (`services/aios`), Node 20 (`apps/contentforge`), Node 22 (`apps/video-factory`), and Python (`apps/ceh`, `apps/reel-factory`, `apps/video-factory`) onto a single package manager or lockfile.
2. **Zero Shared Databases**: Never write cross-app SQL queries. Apps communicate exclusively through contracts defined in `schemas/`.
3. **AIOS Stays Generic**: `services/aios` must NEVER import, reference, or encode content-domain concepts (reels, campaigns, captions, social posts).
4. **CEH Catalog Is Untrusted Data Until Verified**: Consumers (`video-factory`, `reel-factory`) MUST verify the pinned SHA256 digest of `ceh-video-factory-catalog/2`, fail closed on violations, and NEVER execute catalog workflow steps as trusted code.
5. **Video Factory Out-of-Repo Media Rule**: Never write generated audio/video intermediates into the Git repository; honor `$VIDEO_FACTORY_WORKSPACE` and `$VIDEO_FACTORY_PUBLISH_DIR`. Never unpin `hyperframes@0.8.114` without an explicit upgrade test.
6. **ContentForge Standing Invariants**:
   - Chat UI (CopilotKit) is display-only; Postgres is the source of truth.
   - Keep legacy `posts`/`tweets` queue and new Story -> Artifact -> Publication pipeline separate side by side.
   - Human and automatic policy activations go through one shared activation path.
   - Never run the owner-only `NULL user_id` backfill from an agent session.
   - Never silently fall back between AI providers; Responses API requires probe confirmation.
7. **Safety & Evidence**:
   - Never commit secrets, `.env` files, or credentials.
   - Never claim unexecuted tests passed. Only mark tasks `VALIDATED` in `docs/migration/MIGRATION-LEDGER.md` with recorded command evidence.
   - Never publish to live social accounts or incur paid API spend without explicit human approval.
