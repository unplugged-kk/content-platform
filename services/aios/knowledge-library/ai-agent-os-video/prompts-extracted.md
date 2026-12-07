# Prompts extracted from the video

Three kinds of prompt exist in this video, kept separate:

1. **The build prompt** - a 20-step prompt the author gives to Claude Code or Codex to build the
   whole app. Shown scrolled on deck slide 34, 23:14-23:31.
2. **In-app prompts** - text the product itself shows to the member (thumbnail remix, tool inputs).
3. **Agent task prompts** - example task text typed into the agent form.

Full machine-readable reconstruction: `prompt-verbatim.md` and `inspection/prompt-ordered.json`.
Method: 35 frames transcribed one by one, ordered by the prompt's own STEP headings. Where the
scroll moved faster than one 0.5 s window the text is reported missing, never invented.

## 1. The build prompt

### 1.1 Role and operating rules - verbatim

Source: frames `frames/frame_002795.jpg` (23:17) through `frames/frame_002816.jpg` (23:27.5).

```
ROLE AND OPERATING RULES
You are my lead engineer, designer and QA lead in one. Build me a members only AI Agent OS: one
private web app where a member plugs in the AIs they already pay for (Grok Bot, Claude, Gemini and
Codex), shares one Brain between all of them and runs every tool, agent and money system from one
screen. You own the code. I own every decision that sends, posts, publishes, deploys or spends.
Work rules: small steps, one local commit per working step, never push, never deploy, never spend
without my written yes. Fake data only: every person is invented and every email ends in
@example.test. Plain words a 10 year old can read on every screen. Tell me the truth about what
really works and what is still a stand in. If you are unsure, ask one short question, then keep
going on everything that does not depend on the answer.
```

Normalised: a single-role meta prompt that fixes (a) who owns code vs who owns irreversible actions,
(b) small-step commit discipline with no push/deploy, (c) fake-data-only seeding, (d) plain-language
UI copy, (e) an explicit honesty requirement, (f) one clarifying question then continue.

Why it matters for us: this is the operating contract the whole app was built under, and it is the
same shape a Mission Control "objective" template should take.

### 1.2 Every recovered step

| Step | Heading (verbatim) | What it demands | Lines recovered |
|---|---|---|---|
| 1 | CHECK WHAT ALREADY EXISTS | search the folder, old projects and open source starters before building; never drop a screen the owner liked | 2 |
| 2 | PLAN FIRST | read twice, write `PLAN.md` (stack, diagram, data model, design system, screens, security, hosting, milestones) and `SCORECARD.md`, wait for yes | 1 |
| 3 | STACK | Next.js App Router, React, TypeScript strict, Tailwind with design variables, shadcn + Radix restyled, Zod on the server, Drizzle with SQLite local and Postgres hosted, Vitest, Playwright, ESLint, pnpm, one-command install | 2 |
| 4 | DATA MODEL | one typed schema file, generated migrations, FKs on, times as numbers; tables listed | 1 |
| 5 | **heading illegible** | design system: colour rules, real brand logos, self-hosted fonts, tabular numbers, one motion moment, empty-state copy - the four body lines are recovered, the heading above them is cut off at the panel edge | 4 (fragments) |
| 6 | THE LOGIN AND THE MEMBER GATE | Skool email only, 6-digit code and one-time link, fast expiry, burn on use | 1 |
| 7 | ENGINES AND AUTO ROUTING | engine connections, routing with a stated reason | 1 |
| 8 | **not recovered** | referenced later as "Sealed keys as in step 8", so step 8 is the sealed-key vault | 0 |
| 9 | AGENTS, BOT CITY AND THE BOARD | agent objects and the office/board views | 1 |
| 10 | THE BRAIN | shared repo-backed context read before a run, written after | 1 |
| 11 | TOOLS AND SKILLS REGISTRY | typed registry: category, what it does, inputs, best engine, services touched, whether it sends anything; tool pages; tools switchable in the database | 2 |
| 12 | DIGITAL PRODUCT SUITE | product build + launch flow | 1 |
| 13 | THE 100 DAY CHALLENGE | tracker dashboard | 1 |
| 14 | THUMBNAIL STUDIO | thumbnail generation flow | 1 |
| 15 | SUBSCRIPTIONS, RUNS AND MISSION CONTROL | spend list with overlap flags; runs with steps, engine, credits, result; one glance view of engines, agents, approvals, runs | 3 |
| 16 | APPROVALS AND SETTINGS | anything that sends, posts, publishes or spends stops with the exact draft: edit, approve, reject | 1 |
| 17 | SECURITY | RLS on every member table, sealed keys, rate limits, CSP and headers, session recheck, confirm codes for spend, scrubbed error reports, secret scan, then an attack suite as tests | 6 |
| 18 | HOSTING | Vercel + Neon + Resend + Upstash + Sentry, scheduled reconcile/cleanup jobs, master key as encrypted secret, preview first, real send lock | 4 |
| 19 | THE 8 GATES | before every commit: typecheck, lint zero warnings, unit tests, copy check (no em/en dashes, "credits", no years, banned names), scope check, contrast check in both themes, secret scan, browser tests | 3 |
| 20 | THE BUILD LOOP | loop after milestones: QA every screen at desktop/phone, light/dark, member/admin; numbered P0/P1/P2 defect list; fix highest first; rerun gates; revert a fix that fails twice; one engine edits the tree at a time; scorecard must improve | 4 |
| - | ACCEPTANCE CRITERIA | one command starts it with fake data; sign-in, churn removal, all four engines streaming with a reason, key last-4 only, agents live in Bot City and Board, brain read/write, every tool on its own page, suite/challenge/studio/subscriptions consistent, nothing sends or spends without approval, 8 gates pass, attack suite passes, both themes clean, scorecard honest | 6 |

Recovered: 18 of 20 step headings are legible. Two are not: **step 5**, whose heading is cut off at the
panel edge with only glyph tops visible, and **step 8**, which is identifiable only from step 17's reference
to "Sealed keys as in step 8" (so it is the sealed-key vault). Step 5's four body lines are recovered and
sit in their own clearly-labelled section in `prompt-verbatim.md`.

A caution worth keeping: a second vision pass (`claude-sonnet-5-5`) *invented* the heading
"STEP 5: DESIGN SYSTEM" on `frames/frame_002805.jpg`. That string appears in no OCR of any of the 3100
frames, and a targeted independent re-read of that frame returned "STEP 3: STACK / STEP 4: DATA MODEL" plus
"A third STEP heading is cut off at the bottom edge - only glyph tops visible, illegible". The section is
therefore labelled by its content, not by a heading nobody read.

### 1.2b Unlabelled design-system fragment (step 5 body) - verbatim

```
orange for anything waiting on the member, red for errors only. No green anywhere except a small Connected dot. Real
brand logos for every engine and service, all the same size in the same tile, never redrawn, never recoloured. Self
hosted fonts, tabular numbers on stats. One signature motion moment, and reduced motion turns it off.
Every empty screen says what to do next. Every button says what it does.
```

Frames: `frames/frame_002795.jpg` (23:17) through `frames/frame_002807.jpg` (23:23). The first sentence begins
mid-word because the top of the panel is cut in every frame that shows it; the text visibly starts at "orange",
so the preceding clause is not recoverable and is not guessed.

### 1.3 The 8 gates, verbatim

```
Before every commit run all of these and stop on the first failure: typecheck, lint with zero
warnings, unit tests, a copy check (no em or en dashes, credits not the other word, no years, banned
names), a scope check (only files this step should touch), a no green check on every painted colour
in both themes, a secret scan and the browser tests.
```

This is directly reusable as our CI gate list; note "no green check on every painted colour in both
themes" - a contrast/green-shade ban rather than a contrast ratio, which is the author's own taste
rule, not a measured WCAG test.

### 1.4 Acceptance criteria, verbatim (first lines)

```
Done means: one command starts it with fake data; a test member can sign in with a code, gets
removed on churn and loses access on the next request; all four engines stream through Auto with a
reason shown; a key is pasted once and only its last 4 ever show; agents move in Bot City and the
Board live; the Brain is read before a run and written after; every tool runs from its own page; the
Suite, the Challenge, Thumbnail Studio and Subscriptions all work inside the same look; nothing
sends or spends without an approval; all 8 gates pass; the attack suite passes; every screen looks
right in both themes with no overflow; and the scorecard says what still needs work.
```

Use as a template for our own definition of done: every clause is testable.

## 2. In-app prompts

### 2.1 AI Thumbnail Studio - remix prompt (verbatim as shown in the input box)

Frame `frames/frame_002132.jpg` (17:45.5), verified by the independent reviewer as **fully legible**
(this corrected an earlier note that claimed the tail was cut):

```
Replace the person with the man from my face reference photo, same position, pose, framing and
lighting as the original person, looking at the camera. Change the main title text to: "". Keep
everything else identical.
```

The empty quotes are the original: the title placeholder is left blank. Adjacent controls on the same
frame: model picker "Nano Banana Pro - Higgsfield credits, best likeness, che...", "Size: 2K",
"1 render", "1 render - ~$0.10 each - ~$0.10 total 30 to 90s".

Normalised: image-edit prompt template = {subject swap from reference photo} + {preserve pose,
framing, lighting} + {preserve eye contact} + {one adjustable element}.

Use in our Prompt Registry: a parameterised, versioned template with the invariant clauses separated
from the variable ones - exactly the pattern a prompt registry should store.

### 2.2 Placeholder prompts that define the product's affordances

| Frame | Placeholder (verbatim) | What it reveals |
|---|---|---|
| `frames/frame_001175.jpg` (09:47) | "Your answers" / "Who you want to sell to" / character counter | Offer Builder is a structured form, not a free prompt |
| `frames/frame_002089.jpg` (17:24) | "What do you want to change in this image? e.g. swap the face, change the title text, reight[?] the scene..." | the studio is a remix tool over saved originals |
| `frames/frame_000001.jpg` (00:00) | "Ask anything, or search 99 tools" | one input drives both chat and tool search |
| `frames/frame_000717.jpg` (05:58) | "Say the whole job. Use then or and between parts, and each part can go to its own sub agent." | task prompting grammar: `then`/`and` splits work across sub-agents |

### 2.3 Copy rules visible inside tool output

Frames 08:52-10:19 (`frames/frame_001065.jpg` .. `frames/frame_001240.jpg`) show the Offer Builder
output annotated with its own quality rules: "No long dashes", "Work until it is right", "Risk
reversal", "Price ladder", "Why it is worth it", "Outcome: Say the result in their words". The first
one matches this machine's own global instruction to avoid em dashes - the same rule enforced in
generated copy.

## 3. Agent task prompts shown in the product

| Frame | Verbatim | Notes |
|---|---|---|
| `frames/frame_000717.jpg` (05:58) | "Every morning, your task is to read my emails and reply to the urgent ones." | example agent task in the create form |
| `frames/frame_000779.jpg` (06:29) | "Only companies with under 50 people" | per-run override field ("Anything different this time?") |
| `frames/frame_000609.jpg` (05:04) | "Your own agents, in one place..." | agent list header, not a prompt |

The run panel also shows a step log ("Load test 2's persona and task - Task loaded. This agent has no
persona yet."), which is the run's own prompt trace: persona load, task load, write step. That is the
observability level a run record should carry.

## 4. What is not extractable

- The heading and the opening clause of step 5's design-system rules.
- The full text of step 8, inferable only from the phrase "Sealed keys as in step 8".
- The exact wording of the system personas behind each engine; the video only shows the product's
  own prompt surfaces.
- Any prompt used to generate the slide deck or the thumbnail of this video itself.

## 5. Cross-model verification of the deck transcriptions

Every deck slide was transcribed twice: first with `deepseek/deepseek-flash`, then independently with
`anthropic/claude-sonnet-5-5` after the user re-authenticated anthropic. Both passes are kept -
`inspection/slides/` is the promoted primary (sonnet), `inspection/slides-deepseek/` is the first pass.
Disagreement was 1 of 29 headings and 7 of 29 card lists; in every case but one the second pass read
strictly more of the same pixels: the full title ("I built the ultimate AI agent operating system."), numbered card
prefixes ("1 - Paste it once"), card labels instead of bare numbers ("22,000 YOUTUBE SUBSCRIBERS",
"$5,500 PAID BY GOOGLE"), slide 34's five cards (PLAN / ENGINES / VAULT / BRAIN / LOOP) and slide 35's four
steps (Enter your email / Get a code / Log in / Auto updates). No slide claim was contradicted; the second pass added
detail and corrected two first-pass errors (slide 1's truncated heading, slide 34's empty card list). The
one exception is the prompt pass, where the second model invented a heading - see section 1.2 - which is why
every heading claim in this library is now checked against the OCR index before it ships. The prompt-window pass was **not** re-run, so the recovered prompt still comes from the
first (deepseek) pass plus the OCR cross-check.
