# Extracted prompt (verbatim, from the video frames)

Reconstructed from 70 frames captured at 2 FPS between 23:14 and 23:31.
Steps found: [1, 2, 3, 4, 6, 7, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20]. Steps never legible: [5, 8].
Repetitions caused by scrolling back and forth are collapsed; wording is unchanged.

## ROLE AND OPERATING RULES

You are my lead engineer, designer and QA lead in one. Build me a members only AI Agent OS: one private web app where a member plugs in the AIs they already pay for (Grok Bot, Claude, Gemini and Codex), shares one Brain between all of them and runs every tool, agent and money system from one screen. You own the code. I own every decision that sends, posts, publishes, deploys or spends.
Work rules: small steps, one local commit per working step, never push, never deploy, never spend without my written yes. Fake data only: every person is invented and every email ends in @example.test. Plain words a 10 year old can read on every screen. Tell me the truth about what really works and what is still a stand in. If you are unsure, ask one short question, then keep going on everything that does not depend on the answer.

## STEP 1: CHECK WHAT ALREADY EXISTS

Before you build anything, look for it. Search this folder, my old projects and well known open source starters for a piece that already does the job. Reuse, adapt or wrap it. Only build from scratch when nothing fits, and write one line saying what you checked and why you built it new.
Never throw away a screen I said I like. Fix the flaw I named, keep the rest.

## STEP 2: PLAN FIRST

Read this whole prompt twice. Then write PLAN.md with: the stack and why, the architecture as a simple diagram, the data model, the design system, every screen with its one key idea, the security model, the hosting plan and numbered milestones. Write a SCORECARD.md that scores each module from 1 to 10 against this prompt. Show me the plan and wait for my yes before you write app code.

## STEP 3: STACK

Next.js with the App Router, React, TypeScript in strict mode, Tailwind CSS with design variables, shadcn and Radix UI
parts restyled to match, a line icon set for interface glyphs only, Zod to check every input on the server, Drizzle ORM
with SQLite for the local build and Postgres for the hosted build (the schema must move with a driver swap, not a
rewrite), Vitest for unit tests, Playwright for browser tests, ESLint, pnpm.
One command installs everything, creates and seeds the database with fake data and starts the app. No Docker needed on
a laptop.

## STEP 4: DATA MODEL

One typed schema file, generated migrations, foreign keys on, times stored as numbers. Tables at minimum: members
(email, role, status, access ends at, misses), sign in codes and links (hashed, single use, short life), sessions
(hashed, sliding life, a cap per member), sync runs, webhook events (keyed for idempotency), audit log, engine
connections (sealed key, last 4 only), engine preferences and routing, tool flags, runs and run steps, approvals, usage
events in credits, agents, board tasks, brain notes, challenge enrolments and daily outreach logs, suite projects,
thumbnail renders and subscriptions.
Static catalogs (engines, services, tools, categories) live in code as typed registries, not tables.

## UNLABELLED SECTION: DESIGN SYSTEM (heading illegible; sits between STEP 4 and STEP 6)

orange for anything waiting on the member, red for errors only. No green anywhere except a small Connected dot. Real
brand logos for every engine and service, all the same size in the same tile, never redrawn, never recoloured. Self
hosted fonts, tabular numbers on stats. One signature motion moment, and reduced motion turns it off.
Every empty screen says what to do next. Every button says what it does.

## STEP 6: THE LOGIN AND THE MEMBER GATE

The only way in is the member's Skool email. No sign up form, no passwords. Email a 6 digit code and a one time link
that expire fast and burn on use. Unknown emails get the same neutral message, so the form cannot be used to check who
is a member.
Access follows membership. Listen to the community's webhooks (new member, cancelling, card declined, fully churned),
check every signature and ignore repeats. Cancelling keeps access until the paid period ends. A declined card keeps
access until the last retry plus a day. Fully churned means out at once: sessions and keys are deleted, work is kept
for a short grace period in case they rejoin, and they get a kind "your access ended, here is how to rejoin" email
(drafted, sent only once the send lock is lifted).
Backstop: a scheduled reconcile against the real member list. Never remove anyone after one miss. Stop and alert me if
one run would remove more than a small share of members, or if the list comes back empty or the totals do not match.
Every page and API route checks the session and the member row again on the server, at most a minute old. Admin pages
also need the admin role.

## STEP 7: ENGINES AND AUTO ROUTING

Four engines in a typed catalog: Grok Bot, Claude, Gemini, Codex, with room to add more. Each has its real logo, what
and tool reads from the vault, so a key is pasted once.
it is best at in plain words and a connect recipe. One adapter interface, so every engine streams the same way.
in logs or errors, and are wiped when a member leaves. Test each key on save with a clear pass or fail. Every engine

## STEP 9: AGENTS, BOT CITY AND THE BOARD

Members make agents with a name, a job, an engine and the skills it may use. Agents can start sub agents when the work
grows, within limits I set. Bot City is a living map: each engine has a district, each agent walks the streets based on
its real state, with bubbles for what it is doing and Approve or Reject right on the card. The Board shows the same
tasks as cards in columns. Both update live from the server, no polling.

## STEP 10: THE BRAIN

One shared Brain every engine reads before a run and writes to after it: who the member is, their business, notes,
memories, agents, runs and files, as linked notes in folders, with backlinks and search. Brain is its own page. Members
can sync it to a private GitHub repo (read before a run, one commit after), isolated per member. Test it against a
local fake of the GitHub API, never the real one. Export everything in one click. No AI should ever need the same
context twice.

## STEP 11: TOOLS AND SKILLS REGISTRY

A typed registry of every tool and skill: category, what it does, inputs, best engine, services it touches and whether
it sends anything. Searchable, grouped by category, one click away in the side panel, with a command palette across
tools, engines and pages. Each tool has its own page: pick an engine, run it, see recent runs, save the result. A tool
can be switched off in the database without a code change, and the app never breaks when one is missing. Skills can be
downloaded. Full systems run inside the app instead.
Build it, find buyers, launch: rebuilt natively inside the app with the same shell, look, key vault and approval queue.
No app inside an app, no iframes. A spend cap per project. Every outreach or publish step lands in Approvals first.

## STEP 12: DIGITAL PRODUCT SUITE

Build it, find buyers, launch: rebuilt natively inside the app with the same shell, look, key vault and approval queue.
No app inside an app, no iframes. A spend cap per project. Every outreach or publish step lands in Approvals first.

## STEP 13: THE 100 DAY CHALLENGE

A day counter from the member's start date, a daily outreach log by channel with 100 a day as the minimum, streaks, a
100 day grid, replies and calls booked, and short coaching: do it by hand first, let the engines do the heavy lifting,
automate once it works. No guarantee language.

## STEP 14: THUMBNAIL STUDIO

Real images with the member's own image key: generate, remix, edit an area, upscale, clone a style, upload their face
photos, test and compare. 1280x720 output, title overlay, full history, download. Show the cost in credits under the
button before every render. Clear errors, no silent fails. Ready tools are marked ready, the rest are marked coming
soon.

## STEP 15: SUBSCRIPTIONS, RUNS AND MISSION CONTROL

Subscriptions adds up every AI and app the member pays for each month and flags overlap. Runs lists every job with its
steps, engine, credits used and result. Mission control is the one glance view: engines plugged in, agents at work,
approvals waiting, runs today and anything that needs attention.

## STEP 16: APPROVALS AND SETTINGS

Anything that would send, post, publish or spend stops in Approvals with the exact draft: edit, approve or reject.
Nothing goes out without a yes. Big actions need a server side confirm code that expires, so a replayed request does
out everywhere.

## STEP 17: SECURITY

Row level security forced on every member table, so a member can only ever read their own rows, even if a query forgets
the filter. Sealed keys as in step 8. Rate limits on sign in, codes and every expensive route. A strict content
security policy and headers that block framing and unknown scripts. Sessions re checked on every request. Confirm codes
for spend. Error reports scrub keys and emails before they leave the server. A secret scan runs before every commit.
Then attack your own app: write an attack suite (other members' rows, replayed webhooks, forged sessions, script
injection, brute force codes) and keep it in the tests.

## STEP 18: HOSTING

Host on Vercel with Postgres on Neon, sign in emails through Resend, rate limits on Upstash Redis and errors on Sentry.
Scheduled jobs for the reconcile and the clean up. Keep the master key as an encrypted secret. Preview first,
production only with my yes. A real send lock stays on until I lift it. Every update ships to every member at once,
nothing to download.

## STEP 19: THE 8 GATES

Before every commit run all of these and stop on the first failure: typecheck, lint with zero warnings, unit tests, a
copy check (no em or en dashes, credits not the other word, no years, banned names), a scope check (only files this
step should touch), a no green check on every painted colour in both themes, a secret scan and the browser tests.

## STEP 20: THE BUILD LOOP

After the milestones, run loops until I say stop. Each loop: a harsh QA pass over every screen at desktop and phone
production only with my yes. A real send lock stays on until I lift it. Every update ships to every member at once,
nothing to download.
sizes, light and dark, as member and admin; a QA report with a numbered defect list, ranked P0, P1, P2; then fix one
thing at a time, highest first, and rerun every gate. If a fix fails twice, revert it and flag it for me. One engine
edits the tree at a time. End each loop with a scorecard that proves it is better than the last; a regression becomes
the next P0.
Stop when two loops in a row are green with nothing open, when you hit my deadline, or the moment something needs my

## ACCEPTANCE CRITERIA

Done means: one command starts it with fake data; a test member can sign in with a code, gets removed on churn and
loses access on the next request; all four engines stream through Auto with a reason shown; a key is pasted once and
only its last 4 ever show; agents move in Bot City and the Board live; the Brain is read before a run and written
after; every tool runs from its own page; the Suite, the Challenge, Thumbnail Studio and Subscriptions all work inside
the same look; nothing sends or spends without an approval; all 8 gates pass; the attack suite passes; every screen
looks right in both themes with no overflow; and the scorecard says what still needs work.
tools, engines and pages. Each tool has its own page: pick an engine, run it, see recent runs, save the result. A tool
can be switched off in the database without a code change, and the app never breaks when one is missing. Skills can be
downloaded. Full systems run inside the app instead.

