# Visual observations - "I Built The Ultimate AI Agent Operating System"

Source: https://www.youtube.com/watch?v=ekrhVD8M9QE (Jordan Rafealov), 1550.234 s, 1920x1080 av1,
60 fps CFR. Frames extracted at **2 FPS** (0.5 s interval): 3100 frames in `frames/`.
Sampling contract, timestamps and source-frame mapping: `frame-manifest.json`.
Evidence rows: `evidence-ledger.json`. Coverage and gaps: `quality-report.json`.

## How the frames were actually looked at

| Step | Tool | Artefact |
|---|---|---|
| Extraction at 2 FPS | `dotfiles/skills/video-knowledge/scripts/visual_sampler.py --fps 2` (extended this session) | `frames/frame_000001..003100.jpg`, `frame-manifest.json` |
| Text on every frame | macOS Vision `VNRecognizeTextRequest` (language correction off) | `ocr/frame_*.json`, `ocr-all.jsonl` |
| Keyframe selection | OCR token-diff (Jaccard < 0.75 or 20 s gap) | `ocr-keyframes.json` (372 of 3100 frames) |
| Description of every keyframe | vision model, headless `pi` + `deepseek/deepseek-flash` | `inspection/vision/batch-001..062.json` (372/372 ok, 0 failures) |
| Deck slides | one vision pass per slide | `inspection/slides/slide-NN.json` (29 slides) |
| The scrolled prompt | per-frame vision transcription, ordered by its own STEP headings | `prompt-verbatim.md`, `inspection/prompt-ordered.json` |
| Contact sheets | 25 frames per sheet, 5x5 | `frame-contact-sheets/sheet-0001..0124.jpg` + `sheet-manifest.json` |

The session model that orchestrated this work has **no image input**. Visual inspection was therefore
routed to a vision-capable model, and every product claim below is tied to a frame file that a human
can open plus the OCR text of that same frame. Nothing in this document comes from the transcript
alone; where a spoken name and the on-screen text disagree, the frame wins and the disagreement is
recorded.

## Screen-type mix across the 372 inspected keyframes

| Screen type | Frames |
|---|---|
| browser (the app under construction, served at `192.168.1.33:3230`) | 178 |
| app-ui (in-app screens, no browser chrome) | 108 |
| slide (deck) | 81 |
| terminal | 5 |

Pixel-diff scene detection found 353 visual scenes across the 3100 frames; that is why keyframe
selection keyed on OCR text change instead of pixels - text changes are the meaningful events here.

## Timeline of what is on screen

| Time | What is visible | Evidence |
|---|---|---|
| 00:00 - 01:10 | The finished app: sidebar (Hub, Bot City, AI Tools, Library, Clients, Subscriptions, 100-Day Challenge, Digital Product Suite, AI Thumbnail Studio), an "Ask anything, or search 99 tools" box, an engine selector `Engine: Auto / Grok Bot / Claude / Gemini` with `Model: Auto / Fast / Balanced / Best`, a services column ("Higgsfield 1 run"), "Your engines, wired in" cards for all four engines, dark-light toggle | `frames/frame_000001.jpg`, OCR. Note: "Ask Gemini" on that frame is Chrome's own toolbar button and "Claude Code" is a bookmark - browser chrome, not app UI |
| 00:11 - 00:20 | Bot City: 3D office with agents moving, described on screen as agents walking around one office | `frames/frame_000024.jpg` |
| 00:41 - 01:10 | AI Systems Library with category tiles and tool cards | `frames/frame_000083.jpg` |
| 01:15 - 02:00 | Deck: title, plan, problem (7 accounts / 7 tabs) | `frames/frame_000152.jpg`, `frames/frame_000216.jpg`, `frames/frame_000247.jpg` |
| 02:28 - 03:30 | Deck slide 05/35 "One box. Every AI." with Auto/Chat/Agent chips inside its embedded screenshot (02:28); live Hub with a demo question (02:53); a drafted email with `Approve` / `Reject` and "Nothing has gone out." (03:18.5), where the router prints per-engine fit scores (Grok Bot 35, Claude 100, Gemini 50, Codex 0) and "Routed to Claude - Claude is your best fit for writing" | `frames/frame_000297.jpg` (slide), `frames/frame_000347.jpg`, `frames/frame_000398.jpg` |
| 03:33 - 04:00 | Deck 05/06: one box for every AI, and "It picks the right AI" | `frames/frame_000428.jpg`, `frames/frame_000432.jpg` |
| 04:30 - 04:55 | Vault: "Sealed", "Paste it once", app tiles Apify / Instantly / Whop / AI Ark / Lovable | `frames/frame_000541.jpg`, `frames/frame_000570.jpg` |
| 04:55 - 07:10 | Agents: deck 09 at 04:53.5, the `New agent` form at 05:24 (`/agents/new`), the agent detail and run panel at 06:22-06:32 (`/agents/agt_...`), Bot City at 06:33 (`/city`), then deck 10 "One agent runs the rest" at 07:03 | `frames/frame_000588.jpg`, `frames/frame_000649.jpg`, `frames/frame_000765.jpg`, `frames/frame_000799.jpg`, `frames/frame_000847.jpg` |
| 07:03 - 08:15 | Who controls who (Grok Bot = boss, Hermes = runs the team, Fable = writes code), then the Brain slides | slide 10 at 07:03 `frames/frame_000847.jpg`, slide 13 at 07:34 `frames/frame_000909.jpg`, slide 14 at 07:57 `frames/frame_000956.jpg` |
| 08:15 - 08:55 | The Brain: deck 14/35 "One brain for every AI" ("Connected to example.test/brain", "Synced to GitHub - Push and pull."), then the live Brain page showing the note list: "100-Day First-Client Chall...", "About Jordan", "AI Systems Society", "Brand voice rules", "Business overview", "Ideal customer profile", "Offers and pricing ladder", "Tools stack" | `frames/frame_000991.jpg`, `frames/frame_000997.jpg` (slide), `frames/frame_001060.jpg` (live list, 08:49.5) |
| 09:19 - 10:30 | Tools inside: offer builder, ICP research, script writing; each tool bound to the engine that does it best | `frames/frame_001119.jpg` (slide 15), `frames/frame_001175.jpg` (Offer Builder answers form, 09:47) |
| 10:22 - 11:35 | Subscriptions: deck 17/35 "What am I spending?" with an embedded screenshot reading "Total a month $114.99", "$1,379.88 a year across 6 subscriptions", rows Claude $20.00 / Grok Bot $30.00 / Gemini $19.99 / Hermes box $12.00 / xAI API $25.00 / Northwind Notes $8.00, "Next 3 renewals", "Add subscription" | `frames/frame_001245.jpg` (slide 17, 10:22), `frames/frame_001251.jpg` (10:25) |
| 11:35 - 14:40 | Skool classroom and the 100-Day Challenge dashboard inside the app (day 60 of 100, streak ring, 100-square grid) | `frames/frame_001391.jpg` (slide 18) |
| 14:18 - 17:30 | Digital Product Suite flow, two ways to get paid, personal brand numbers (22,000 subs, $5,500 AdSense) | `frames/frame_001717.jpg`, `frames/frame_001951.jpg`, `frames/frame_001992.jpg` |
| 17:24 - 18:30 | AI Thumbnail Studio: remix prompt box, choose face, render count, 2K/4K, model picker, result | `frames/frame_002089.jpg` (placeholder prompt), `frames/frame_002105.jpg` (slide 22), `frames/frame_002132.jpg` (remix prompt) |
| 18:29 - 19:50 | Skills library: 450+ skills, category filters, search | `frames/frame_002220.jpg` (slide 25) |
| 19:49 - 20:35 | The old way (zip in Skool) vs the new way (log in with Skool email, 6-digit code, `app.aisystemsociety.io`) | `frames/frame_002380.jpg`, `frames/frame_002470.jpg`, `frames/frame_002472.jpg` |
| 20:35 - 21:26 | Login and access flow on screen | `frames/frame_002472.jpg` |
| 21:26 - 22:25 | The stack: Next.js, React, TypeScript, Tailwind, shadcn/ui, Drizzle; then Vercel Pro, Neon, Resend Pro, Upstash Redis, Sentry, GitHub | `frames/frame_002574.jpg`, `frames/frame_002615.jpg` |
| 21:56 - 22:55 | Security model ("Keys sealed - AES 256, per member", "Only 4 show"), then deck 32/35 "I attacked my own app." whose terminal mock-up reads "SECURITY ATTACK SUITE - 11 OF 11 PASSED" and `pnpm exec playwright test e2e/attack.spec.ts` -> "11 passed (39.2s)" | `frames/frame_002633.jpg`, `frames/frame_002635.jpg` (slide 31), `frames/frame_002691.jpg` (slide 32) |
| 22:25 - 23:10 | Deck 32/35's terminal mock-up: `~/workspace/society-os (security-hardening) $ pnpm exec playwright test e2e/attack.spec.ts`, "11 passed (39.2s)". This is a rendered screenshot inside a slide, not a screen recording of a real session | `frames/frame_002691.jpg`, OCR |
| 23:10 - 23:52 | The full build prompt, scrolled inside the deck | 35 frames, 23:14-23:31; `frames/frame_002795.jpg`; see `prompt-verbatim.md` |
| 23:50 - 25:50 | Offer slide and "everything you get" list, then talking head to the end | `frames/frame_002867.jpg`, `frames/frame_002918.jpg` |

## Deck coverage: 29 of 36 slides appear

The deck numbers are visible on screen (`NN / 35`, later `NN / 36`). These 29 were legible and
transcribed verbatim in `inspection/slides/`:

`01, 03, 04, 05, 06, 07, 08, 09, 10, 13, 14, 15, 17, 18, 19, 20, 21, 22, 25, 27, 28, 29, 30, 31,
32, 33, 34, 35, 36`

Slides **2, 11, 12, 16, 23, 24, 26** never appear in any of the 3100 frames. OCR over every frame
also finds no `PART 05`, `PART 08`, `PART 13` or `PART 15` marker, which matches the missing slide
numbers, so entire deck parts were skipped (or shown before the recording started). They are
reported missing, not reconstructed. Note the deck's own numbering is inconsistent at the end
(`34 / 36` appears where earlier slides read `NN / 35`), which is visible in the frames at 23:22.

## What OCR contributes that vision alone missed

OCR read the browser address `192.168.1.33:3230` and the "Not Secure" warning on every app frame,
which proves the app was a **local Next.js dev server on the LAN**, not a hosted deployment, during
the screen recordings. It also read the terminal path
`.../workspace/society-os (security-hardening)` and the Playwright invocation, which no single
vision pass on a contact sheet would have caught.

OCR noise matters: it renders "Grok Bot" as "GrOK Bà" and "Grokbot", and "AI Agent OS" as
"Al Agent OS" (capital I for lowercase l). Every name in the deliverables is taken from the vision
pass and the deck cards, with the OCR line recorded as a cross-check, never as the source.

## Visual evidence limits

- A talking head is on screen for long stretches; those frames carry no product information and are
  counted as `talking-head` or as slide frames with an inset presenter.
- Between-keyframe content: a 0.5 s window can miss a screen shown for under half a second. Two
  prompt step headings (5 and 8) are not legible in any frame - step 5's is cut off at the panel edge
  although four of its body lines are recovered, and step 8 appears only as a forward reference from
  step 17. Both are reported as missing rather than guessed; see `prompts-extracted.md` section 1.
- The narration is auto-captioned; product names in speech are frequently garbled ("Grockbot",
  "Higsfield" for Higgsfield, "Ampify" for Apify, "Fable" for the Fable model). Slide text and OCR
  are authoritative for names.
- No claim here was verified by using the products; "verified" in this library means "visible in a
  frame and transcribed", plus an HTTP reachability check for the product's own website.
