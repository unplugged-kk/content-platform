# Technical architecture observed in the video

Two layers must be separated: what the **product is made of**, and what the **business model around
it** requires. Both are stated on screen; both matter if we reuse the design.

## 1. Stack, as printed on deck 29 and 30

| Layer | Choice | On-screen role (verbatim) | Frame |
|---|---|---|---|
| App framework | Next.js (App Router per prompt STEP 3) | "The app." | `frames/frame_002574.jpg` (21:26.5) |
| UI library | React | "The screens." | same |
| Language | TypeScript, strict mode | "Strict mode." | same |
| Styling | Tailwind CSS with design variables | "The styling." | same |
| Components | shadcn/ui, plus Radix parts restyled | "Free dashboard starter." | same + prompt STEP 3 |
| ORM | Drizzle | "Talks to the database." | same |
| Validation | Zod on the server | (prompt STEP 3) | `frames/frame_002805.jpg` |
| Tests | Vitest units, Playwright browser | (prompt STEP 3, terminal at 22:25) | `frames/frame_002691.jpg` |
| Package manager | pnpm | `pnpm exec playwright` | same |

Local build vs hosted build differ only by driver: prompt STEP 3 says "Drizzle ORM with SQLite for
the local build and Postgres for the hosted build (the schema must move with a driver swap, not a
rewrite)".

## 2. Hosting and services, as printed on deck 30

| Service | Role (verbatim) |
|---|---|
| Vercel Pro | "Hosting and cron jobs." |
| Neon | "The Postgres database." |
| Resend Pro | "Sign in codes by email." |
| Upstash Redis | "Rate limits." |
| Sentry | "Catches errors." |
| GitHub | "The code and the Brain." (the Brain itself is the app's own notes store at `example.test/brain`, "Synced to GitHub - Push and pull.") |

Frame: `frames/frame_002614.jpg` (21:46.5), `frames/frame_002615.jpg` (21:47).

## 3. Data model (from the prompt, STEP 4)

The prompt requires "one typed schema file, generated migrations, foreign keys on, times stored as
numbers" and names these tables at minimum:

- `members` (email, role, status, access ends at, misses)
- `sign in codes and links` (hashed, single use, short life)
- `sessions` (hashed, sliding life, a cap per member)
- `sync runs`
- `webhook events` (keyed for idempotency)
- `audit log`
- `engine connections` (sealed key, last 4 only)
- `engine preferences and routing`
- `tool flags`
- `runs` and `run steps`
- `approvals`
- `usage` (credits)

That list is the closest thing the video has to an ERD, and it maps almost one-to-one onto what a
mission-control plane needs: run, run step, approval, audit, usage, connection.

## 4. Security model, as printed on deck 31 and in prompt STEP 17

| Control | Stated | Evidence |
|---|---|---|
| Keys sealed | "AES 256, per member" | deck 31 `frames/frame_002635.jpg` |
| Key display | "The last 4 characters" only | deck 31 |
| Row level security | "Forced on every member table, so a member can only ever read their own rows, even if a query forgets the filter" | prompt STEP 17 |
| Headers | "A strict content security policy and headers that block framing and unknown scripts" | prompt STEP 17 |
| Session checks | "Sessions re checked on every request" | prompt STEP 17 |
| Spend confirmation | "Confirm codes for spend" | prompt STEP 17 |
| Error scrubbing | "Error reports scrub keys and emails before they leave the server" | prompt STEP 17 |
| Secret scan | "A secret scan runs before every commit" | prompt STEP 17 and gate list |
| Master key | "An encrypted Vercel secret" | deck 31 |
| Attack suite | "write an attack suite (other members' rows, replayed webhooks, forged sessions, script injection, brute force codes) and keep it in the tests" | prompt STEP 17 |
| Attack suite, as rendered | "SECURITY ATTACK SUITE - 11 OF 11 PASSED", "11 passed (39.2s)", `pnpm exec playwright test e2e/attack.spec.ts` | deck 32 `frames/frame_002691.jpg` |
| Per-session spend cap | "$0.00 counted this session of $10", options $5/$10/$25/$50/$100, "A step that would go over the cap does not start. Each step shows what it is expected to cost before you run it." | `frames/frame_000541.jpg` |
| Keys die with access | "If your Skool access ends, your saved keys are deleted from this machine." | `frames/frame_000541.jpg` |
| Churn | access removed on the next request | prompt ACCEPTANCE |

The narration adds "1,400 tests over multiple days, all passing" (22:30-22:40). The frame shows a
rendered attack-suite result of **11 tests**, not 1,400, and the terminal is a screenshot inside a
slide rather than a recording. Treat 1,400 as narration and 11 as the visible evidence.

## 5. Deployment and delivery model

- Preview first, production on explicit approval (prompt STEP 18: "Preview first, production only
  with my yes").
- A "real send lock" stays on until the owner lifts it.
- Every update ships to every member at once, nothing to download (prompt STEP 18 + deck 27/28).
- Scheduled jobs exist for reconcile and cleanup only.

## 6. How the app was built (process architecture)

The prompt prescribes a two-phase build: plan and get a yes, then milestones, then an endless
quality loop. The loop's mechanics, as printed:

1. QA every screen at desktop and phone, light and dark, as member and admin.
2. Write a QA report with a numbered defect list ranked P0, P1, P2.
3. Fix one thing at a time, highest first.
4. Rerun every gate after each fix.
5. A fix that fails twice is reverted and flagged.
6. "One engine edits the tree at a time."
7. End each loop with a scorecard that proves improvement; a regression becomes the next P0.
8. Stop on two consecutive green loops, on a deadline, or when a human decision is needed.

Frame evidence: `frames/frame_002814.jpg` (23:26.5) shows the gates slide; the rest is prompt text.
In speech the loop ran across multiple models, which the frames do not show.

## 7. Architectural properties worth noting, both good and bad

**Good**

- Agent -> engine -> model is a two-level indirection that survives provider churn.
- Runs carry steps, credits, a demo flag and a stop control from the first version.
- Approval is a first-class object with the exact draft attached.
- The Brain is a repository, not a database row, so context is diffable, portable and human-editable.
- Local and hosted differ by a driver swap, so "one command starts it with fake data" stays true.

**Weak or unproven**

- One run at a time per agent is a hard limit, not a queue; there is no visible scheduler, backoff or
  retry policy.
- The Brain is read/written per run with no versioning or lock shown.
- Credentials are encrypted with a single master key held as a platform secret: one compromise
  exposes every member's sealed keys.
- Rate limits depend on an external Redis; nothing shows what happens when it is down.
- No multi-tenant evidence: the sample member is one person, and the security claims are slides.
- The 3D Bot City is a rendering of agent state, not an interaction surface; the kanban board is the
  practical view.

## 8. What this implies for Kishore Agent OS

Reuse the shape, not the code:

1. Keep `agent -> engine -> model` with per-agent engine binding and router-level model choice.
2. Model the run record with steps, credits, demo mode, stop, and artifact links from day one.
3. Make approvals an object with the exact draft and the approver, not a prompt.
4. Keep context in a repository (this repo) with a read/write contract per run.
5. Do not copy the single-master-key design; scope credentials per run.
6. Prefer the Board over the 3D view as the primary surface; the 3D view is a demo delight, not an
   operating tool.
