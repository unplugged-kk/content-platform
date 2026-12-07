# Recommendations for Kishore Agent OS, from this video

Ground rule: this video is one person's product, not a specification. Every recommendation states
what the evidence was and how it maps onto Kishore's actual stack (see
`/Users/kishore/git/aios/docs/kishore-agent-os/audit/`).

## 1. Adopt: the shape of the product, not the product

| Idea from the video | Evidence | How we apply it |
|---|---|---|
| One ask box with `Auto / Chat / Agent` modes | `frames/frame_000297.jpg` | Mission Control gets a single objective box; mode is explicit and visible, never implicit |
| Router explains why it chose an engine | deck 06 `frames/frame_000432.jpg` | every run record stores `routing_reason`; the UI shows it |
| Agent = persona + task + tool grants + sub-agent budget + engine binding | `frames/frame_000649.jpg`, `frames/frame_000757.jpg` | agent registry schema; engine binding per agent, model choice per router |
| Run = steps + credits + demo flag + stop + result | `frames/frame_000779.jpg`, `frames/frame_000785.jpg` | run and run_step tables plus SSE stream; cost in the same row |
| Approvals carry the exact draft | prompt STEP 16 | approval object references the rendered payload, not a summary |
| Brain is a git repo, read before a run and written after | deck 14, prompt ACCEPTANCE | this repo plus the dotfiles repo are the Brain; a run records the commit it read |
| Tool page with typed inputs, saved outputs, replay | `frames/frame_001175.jpg`, `frames/frame_001240.jpg` | tool/skill registry with typed I/O and stored artifacts |
| Subscription ledger | `frames/frame_001245.jpg` | cost table fed by run usage, plus manual subscriptions |
| "0 Waiting on you" attention counter | `frames/frame_000833.jpg` | the dashboard's primary number is waiting approvals, not token counts |
| Copy rules embedded in generated output ("No long dashes") | `frames/frame_001065.jpg` | prompt templates carry house style as data, matching our own em-dash rule |

## 2. Reject or adapt: parts that do not survive contact with this machine

| Video choice | Why not for us | Instead |
|---|---|---|
| Single master key encrypting every member's vault (deck 31) | one compromise exposes everything; the security audit already flags blast radius (`audit/security-audit.md` S-02, S-05) | per-run scoped credentials, short-lived, resolved from a secret store, never stored in the control plane |
| `~/git`-wide trust + unattended shell as default | already true here and already a finding (`audit/security-audit.md` S-01) | approvals on shell, publish, spend; deny-by-default for destructive commands |
| Member gate via a Skool email list | Kishore runs for one human; membership logic is overhead | single-user auth with device tokens; the gate becomes an access policy, not a billing funnel |
| Vercel cron for reconcile/cleanup | we have no reason to run on Vercel | launchd or a local scheduler with the same job semantics, backed by Postgres rows |
| 3D Bot City as primary observability | it is a delight surface, and it hides state | Board/table first; any 3D view reads the same run events if we ever build one |
| "One run at a time per agent" | it is a limit, not a design | an explicit queue with concurrency limits per agent |
| Building it as one Next.js app with SQLite/Postgres swap | the brief asks for a Go control plane | keep the domain model, split the API from the UI |

## 3. Adopt as-is: the prompt's own operating rules

The prompt's role block and gates are the most reusable artefact in the video, and they already
agree with this machine's house rules:

- owner of irreversible actions is stated up front ("I own every decision that sends, posts,
  publishes, deploys or spends");
- small steps, one local commit per step, no push, no deploy;
- fake data with `@example.test` addresses;
- plain language on every screen;
- "tell me the truth about what really works and what is still a stand in";
- 8 gates before every commit, including a copy check that bans em and en dashes - the same rule as
  `~/.pi/agent/AGENTS.md`.

Recommendation: make these a **mission template** in the control plane, and make the gates a CI
target in the new repo, so an agent cannot claim done without them.

## 4. What the video proves about the market, and what it does not

Proves (visually): a single-window control plane over four engines, a sealed key vault, agent objects
with sub-agents and tool grants, run history with credits, an approval gate, a repo-backed memory, a
skills library with search, a spend ledger, and a member gate - all shipped in one app built by one
person plus AI models.

Does not prove: multi-tenant isolation, the 1,400-test claim, real cost data, scheduler behaviour
under failure, or that the orchestrator (Hermes) was ever wired in - the narration calls that "next
iteration".

## 5. Concrete next steps this evidence supports

1. **Run/approval/cost schema first.** The video's data model is good and small; adopt its nouns
   (`run`, `run_step`, `approval`, `usage`, `connection`, `tool_flag`, `audit_log`).
2. **Routing reason as a required field.** It is the single cheapest observability win in the video.
3. **Registry entries carry engine + model + fallbacks.** Our audit found provider credentials dying
   mid-session; the ability to state "this agent prefers X, falls back to Y, and X was unusable at
   14:02" is worth more than any dashboard widget.
4. **Approval payload rendering.** Store the exact outbound draft as an artifact and show it in the
   approval; this is the control that makes unattended agents acceptable.
5. **Brain read/write contract.** Each run records the repo commit it read and the note it wrote.
6. **Do not build a 3D office.** Build the table, the queue and the waiting counter.

## 6. Video-ingestion tooling recommendation (separate decision)

The local `skills/video-knowledge` now supports explicit 2 FPS sampling, a PTS-based frame manifest,
contact sheets and a sheet manifest, and it keeps its 36 passing tests. The upstream
`bradautomates/claude-video` skill was assessed separately (`docs/kishore-agent-os/audit/video-ingestion-assessment.md`);
its one genuinely better component is its scene/keyframe detection, which is worth porting rather
than installing the whole skill. Nothing in this video's analysis depended on it.
