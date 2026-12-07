# Workflows discovered in the video

Each workflow lists the route observed in the browser chrome (which is the app's own URL), the
frames that prove it, and the state transitions visible on screen. Routes were read by OCR from the
address bar, so they are the real paths of the running app: `192.168.1.33:3230/<route>`.

Observed routes: `/`, `/agents`, `/agents/new`, `/agents/agt_<id>`, `/city`, `/library`,
`/thumbnails`, `/challenge`, `/suite`, `/suite/keys`, `/settings/subscriptions`,
`/tools/offer-builder`, `/tools/outputs/out_<id>`.

## W1. One ask box with engine routing

| Step | What happens on screen | Frames |
|---|---|---|
| 1 | User types into "Ask anything, or search 99 tools" and picks a mode: `Auto`, `Chat`, `Agent` (chips visible full size on the live Hub at `frames/frame_000001.jpg`; slide 05/35 embeds the same UI at 02:28) | `frames/frame_000001.jpg`, `frames/frame_000297.jpg` (slide) |
| 2 | With `Auto`, a plain question ("What is the best cat in the world?") is routed to Claude | `frames/frame_000347.jpg` (02:53) |
| 3 | An action request ("send an email to my VA saying your invoice is paid") produces a drafted email rather than a send | `frames/frame_000390.jpg` (03:14.5) |
| 4 | The draft is presented with an `Approve` control; only approval sends it | `frames/frame_000398.jpg` (03:18.5) |
| 5 | The deck states the routing rule: "Type the job. Auto sends it to the best engine and says why." | `frames/frame_000432.jpg` (03:35.5) |

The app's own selector is `Engine: Auto / Grok Bot / Claude / Gemini` plus `Model: Auto / Fast /
Balanced / Best` (`frames/frame_000001.jpg`). Do not confuse it with the browser chrome on the same
frame: "Ask Gemini" is Chrome's toolbar button and "Claude Code" is a bookmark. Codex exists as an
engine but is not in the frame-1 selector; it appears in the sidebar "Engines" footer, in the "Your
engines, wired in" cards, and in the router's fit list. Header badge: "0 of 4 plugged in, 4 demo"
(`frames/frame_000091.jpg`) - demo engines count as plugged in for the demo path.

The router's explanation is visible at `frames/frame_000398.jpg`: per-engine fit scores (Grok Bot 35,
Claude 100, Gemini 50, Codex 0), "Routed to Claude - Claude Sonnet", "Claude is your best fit for
writing". That is a `routing_reason` rendered as UI, and it is the cheapest observability idea in the
whole product.

## W2. Key vault: paste once, sealed, shared

| Step | Screen text | Frames |
|---|---|---|
| 1 | "Paste it once - In Connections." | `frames/frame_000570.jpg` (04:44.5) |
| 2 | "Sealed - Locked to you." / "Sealed" state after saving | `frames/frame_000541.jpg` (04:30) |
| 3 | "Shared behind the scenes - Every engine, every tool." | deck 08 `frames/frame_000570.jpg` (04:44.5) |
| 4 | A test action confirms the key works ("run a test and it'll tell me everything is running", speech at 04:37) | speech only |
| 5 | Only the last 4 characters are ever displayed | deck 08 + deck 31 "Only 4 show" |

The live `/connections` page (`frames/frame_000506.jpg`) reads "4 of 10 connected" and lists ten
services with a one-line purpose each: Apify, Instantly, Whop, Nano Banana (connected); AI Ark
("Finds checked emails for the people you picked."), Spaceship ("Domains for your sending inboxes."),
ScaledMail ("Inboxes for your outreach."), Higgsfield ("AI photos and video."), Clay ("Finds and
enriches leads."), Lovable (not connected).

`/suite/keys` (`frames/frame_000541.jpg`) adds three controls that matter for our design: "A key is
sealed the moment you save it. After that only its last 4 characters are ever shown.", a per-session
**spend cap** ("$0.00 counted this session of $10", options $5/$10/$25/$50/$100, "A step that would go
over the cap does not start. Each step shows what it is expected to cost before you run it."), a
Demo/Live toggle, and "If your Skool access ends, your saved keys are deleted from this machine." 

## W3. Agent create → run → observe

| Step | Screen | Frames |
|---|---|---|
| 1 | `/agents` list: "Your own agents, in one place..." with `+ New agent` | `frames/frame_000645.jpg` (05:22) |
| 2 | `/agents/new`: Who it is (avatar, name, persona, `Upload soul.md`) | `frames/frame_000649.jpg` (05:24), `frames/frame_000689.jpg` (05:44) |
| 3 | What it does: task text plus "Sub agents - the most it may spin up in one run. 0 means it always works alone." | `frames/frame_000717.jpg` (05:58), `frames/frame_000757.jpg` (06:18) |
| 4 | Tool grants (browser, email drafts, routines) and the backend: "Runs on Grok Bot, model set by your Bot", badge "Works alone" | `frames/frame_000765.jpg` (06:22) |
| 5 | Run: "Anything different this time?" override, then a live panel "Working / Demo / Write the draft", "0 credits, a demo is free", `Stop` | `frames/frame_000779.jpg` (06:29) |
| 6 | Result: "Latest run - Done - Demo - Finished. The result is below." | `frames/frame_000785.jpg` (06:32) |
| 7 | Observation: Bot City office view at `/city`; "0 Waiting on you" counter | `frames/frame_000787.jpg` (06:33), `frames/frame_000833.jpg` (06:56) |

Constraint visible on screen: "One run at a time for each agent."

## W4. The Brain (shared context repo)

| Step | Evidence |
|---|---|
| Problem framing: each AI starts from zero; the earlier fix was push/pull between two accounts through a GitHub repo | deck 13 `frames/frame_000909.jpg` (07:34) |
| Now: "The Brain - your central nervous system. Notes and memories about you and your work. Synced to GitHub." | deck 14 `frames/frame_000956.jpg` (07:57), `frames/frame_000991.jpg` (08:15) |
| Content visible on the live Brain page (`/brain?note=Context/About Jordan.md`): note list "100-Day First-Client Chall...", "About Jordan", "AI Systems Society", "Brand voice rules", "Business overview", "Ideal customer profile", "Offers and pricing ladder", "Tools stack"; header "From GitHub", "37 notes, 109 links". The demo host is `example.test/brain`, so no github.com page appears in any frame | `frames/frame_001060.jpg` (08:49.5) |
| Contract from the prompt: "the Brain is read before a run and written after" | prompt ACCEPTANCE CRITERIA, `prompt-verbatim.md` |

## W5. Tool page → result → reuse

| Step | Screen | Frames |
|---|---|---|
| 1 | Tools are routed to the engine that does the job best (Offer Builder on Claude, ICP research on Gemini, script writing on Grok Bot) | speech + deck 15 `frames/frame_001119.jpg` |
| 2 | `/tools/offer-builder`: structured form "Your answers - Who you want to sell to..." | `frames/frame_001175.jpg` (09:47) |
| 3 | Result page `/tools/outputs/out_<id>` with sections: What they get, Why it is worth it, Outcome, Price ladder, Risk reversal, Name ideas, Front end offer | `frames/frame_001208.jpg` (10:03.5), `frames/frame_001221.jpg` (10:10), `frames/frame_001240.jpg` (10:19.5) |
| 4 | Exports offered on the result page: Markdown, plain text, JSON, plus a download URL - `192.168.1.33:3230/api/tools/outputs/out_<id>/download?file=md` | `frames/frame_001240.jpg`, `frames/frame_001241.jpg` (10:20.5) |

Documented data model for tools (from the prompt, STEP 11): category, what it does, inputs, best
engine, services it touches, whether it sends anything, and a flag that can switch the tool off in
the database without a code change.

## W6. Subscriptions and spend

| Step | Screen | Frames |
|---|---|---|
| 1 | Deck 17/35 "What am I spending?" with an embedded screenshot of the subscriptions screen; the route itself is not visible on this frame | `frames/frame_001245.jpg` (10:22) |
| 2 | Totals: "Total a month $114.99", "$1,379.88 a year across 6 subscriptions"; rows Claude $20.00, Grok Bot $30.00, Gemini $19.99, Hermes box $12.00, xAI API $25.00, Northwind Notes $8.00; "Next 3 renewals" | same frame (`frames/frame_001251.jpg` at 10:25 is the live page) |
| 3 | `add subscription` affordance | `frames/frame_001345.jpg` (11:12) |
| 4 | Prompt adds overlap flags ("flags overlap") | prompt STEP 15 |

## W7. 100-Day Challenge tracker

| Step | Screen | Frames |
|---|---|---|
| 1 | `/challenge`: day 60 of 100, streak ring, 100-square grid, sent/replies/calls stats, daily log | `frames/frame_000037.jpg` (00:18), deck 18 `frames/frame_001391.jpg` |
| 2 | Action per day: tick the day, write one line, counters update | deck 18 card "THE DAILY TRACKER" |

## W8. Digital Product Suite (11 steps)

| Step | Screen | Frames |
|---|---|---|
| 1 | `/suite`: an 11-step flow, step 1 visible | `frames/frame_001894.jpg` (15:46.5) |
| 8 | Step 8 of 11 on the Airbnb variant: "SET YOUR PRICE", "Sell the full photo pack", "Real price check: 5 to 20 photos edited", "Whop takes a small fee" | `frames/frame_001927.jpg` (16:03), `frames/frame_002115.jpg` (17:37) |
| - | Seven steps for the ebook variant (idea, buyers, plan, ebook, images, creator voice, launch) | deck 19 card "Build it = Seven steps to a product." |

Two variants are visible: a digital product (ebook) flow and an Airbnb photo / ad remake flow. The
narration says the product flow is "hooked up to Opus" for text and Higgsfield for images; the
Higgsfield name never appears on screen.

## W9. AI Thumbnail Studio

| Step | Screen | Frames |
|---|---|---|
| 1 | `/thumbnails`: inspiration gallery, creator faces (Alex Hormozi, Iman Gadzhi, Iman Unscripted, Cole Gordon, Daniel Fazio), original thumbnail with title "Grok Bot Is Now Only $20 - Here Are 9 Wild Use Cases" | `frames/frame_002089.jpg` (17:24), `frames/frame_002132.jpg` (17:45.5) |
| 2 | Controls: choose face reference, number of renders, 2K/4K, model picker | same frames |
| 3 | Remix prompt (fully legible): "Replace the person with the man from my face reference photo, same position, pose, framing and lighting as the original person, looking at the camera. Change the main title text to: \"\". Keep everything else identical." Model picker shows "Nano Banana Pro - Higgsfield credits", Size 2K, "1 render - ~$0.10 each" | `frames/frame_002132.jpg`, see `prompts-extracted.md` |
| 4 | Result: "Original / v1 - generating from this", new render with the face swapped; cost line "1 render ~$0.10 each ~$0.10 total 30 to 90s" plus keyboard shortcuts | `frames/frame_002168.jpg` (18:03.5), `frames/frame_002147.jpg` (17:53) |

## W10. Skills library

| Step | Screen | Frames |
|---|---|---|
| 1 | `/library`: "450+ skills. One giant library any bot can pull from. Search skills and tools." | deck 25 `frames/frame_002220.jpg` (18:29.5), `frames/frame_000091.jpg` (00:45) |
| 2 | Category tiles: "The AI Sending Infrastructure System", "The AI Lead Generation System", "The AI Buying Signals System", "Money Model", "The AI Launch Email System", "The AI Lead Magnet System" | `frames/frame_000100.jpg` (00:49) |
| 3 | A skill (e.g. "Money Model") can be run with inputs (goal $5,000/month, price per client) instead of being copy-pasted | deck + narration 19:21-19:44 |
| 4 | Skills can be downloaded; full systems run inside the app | prompt ACCEPTANCE CRITERIA |

## W11. Membership gate

| Step | Screen | Frames |
|---|---|---|
| 1 | Enter the Skool email, receive a 6-digit code plus a one-time link | deck 28 `frames/frame_002472.jpg` (20:35.5) |
| 2 | Codes are hashed, single use, short-lived, rate-limited | prompt STEP 6 and STEP 17 |
| 3 | Access is checked on every request; churn removes access on the next request | prompt STEP 17, ACCEPTANCE |

## W12. Build loop (how the app itself was made)

From the prompt's STEP 19/20 and the narration: plan first, milestones, then a loop of harsh QA
(desktop + phone, light + dark, member + admin), a numbered P0/P1/P2 defect list, fix the highest
first, rerun all gates, revert a fix that fails twice, one engine editing the tree at a time, and a
scorecard proving improvement. The narration adds that two models were used adversarially (one
writes, one attacks, findings feed back). The video shows the loop's *rules* and one terminal mock-up
(`frames/frame_002691.jpg`, slide 32/35), not the loop in progress. That mock-up is worth reading
literally: "SECURITY ATTACK SUITE - 11 OF 11 PASSED" and "11 passed (39.2s)" for
`pnpm exec playwright test e2e/attack.spec.ts`. Eleven named attack tests (IDOR, brute force, CSRF,
XSS, SSRF, paid steps, kill switch, key leakage, admin escalation, session, security.txt) is what the
frame proves; the spoken "1,400 tests" is not supported by any frame.

## What no frame supports

- A scheduler or cron UI inside the app. Scheduling appears only in prompt STEP 18 as Vercel
  scheduled jobs for reconcile and cleanup.
- Webhooks arriving. The prompt requires idempotent webhook events; no live delivery is shown.
- Any cost data tied to a real run. The run panel shows "0 credits, a demo is free"; the $2,500 spend
  figure is speech with no screenshot.
- Multi-user isolation being exercised. Sample data is single-member ("Welcome back, Riley").
