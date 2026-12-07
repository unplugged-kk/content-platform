# Agents discovered in the video

The video describes two different things that both look like "agents": the **agent objects a member
creates inside the app**, and the **author's own build crew** (Hermes, Fable, Grok Bot) that produced
the app. They are kept separate here.

## 1. The agent object inside the app

Observed on the Agents screens, 05:20 - 06:56. Frames: `frames/frame_000645.jpg` (list, `/agents`),
`frames/frame_000649.jpg` (new agent form, `/agents/new`), `frames/frame_000765.jpg` (agent detail + run panel).

| Field / behaviour | What the screen shows (verbatim) | Frame |
|---|---|---|
| Header | "Your own agents, in one place. Give each a name, a persona, a task and the tools it may use." / "Grok Bot runs it, and the router picks the model." | 05:22 `frames/frame_000645.jpg` |
| Identity | "Who it is" - Avatar, Name, Persona, and an "Upload soul.md" control | 05:44 `frames/frame_000689.jpg` |
| Task | "Say the whole job. Use then or and between parts, and each part can go to its own sub agent." Character counter "76 of 2,000" | 05:58 `frames/frame_000717.jpg` |
| Sub-agents | "Sub agents - The most it may spin up in one run. 0 means it always works alone." | 06:18 `frames/frame_000757.jpg` |
| Tools | Tool access checkboxes shown as "browser, email drafts, routines" in the narration while the form is on screen | 06:00-06:18 |
| Backend | "Runs on Grok Bot - Model set by your Bot", badge "Works alone" | 06:22 `frames/frame_000765.jpg` |
| Run | "Run it - Anything different this time?" with an override field, then a live run panel: "Working / Demo / Write the draft", "0 credits, a demo is free", "Stop", step log ("Load test 2's persona and task - Task loaded. This agent has no persona yet.") | 06:29 `frames/frame_000779.jpg` |
| Result | "Run agent - Latest run - Done / Demo / Finished. The result is below." | 06:32 `frames/frame_000785.jpg` |
| One-at-a-time rule | "One run at a time for each agent." | 06:29 `frames/frame_000779.jpg` |
| Starter agents named in the deck | "Lead Scout, Offer Writer and more" | deck 09 |

Two design decisions worth copying:

1. **Agent = persona + task + tool grants + sub-agent budget + engine binding.** The engine is bound to
   the agent, the *model* is chosen by the router under that engine. That is a two-level indirection
   (agent -> engine -> model) our registry should keep.
2. **A run is a first-class object with a step log, a credit cost, a demo mode and a stop button.**
   "0 credits, a demo is free" tells us cost accounting was designed into the run record from the
   start, not bolted on.

## 2. The author's own build crew

| Agent / model | Role as printed on screen | Frame | Notes |
|---|---|---|---|
| Grok Bot | "The boss. Great, but costly." | deck 10 at 07:03 `frames/frame_000847.jpg` | can also be an agent backend and an orchestrator |
| Hermes | "Runs the team." | same frame | described in speech as the orchestrator to be built into every dashboard next iteration |
| Fable | "Writes the code." | same frame | in speech, Fable builds and Grok Bot checks, feeding back to Fable then Claude |

The working loop described in speech (23:00-23:15) is multi-model adversarial iteration: one model
writes, another reviews, findings go back to the first. The video does not show that loop running; it
describes it over a slide. Treat it as a workflow claim, not a verified capability.

## 3. Orchestration hierarchy as drawn

```
Grok Bot (boss, costly)
   └── Hermes (runs the team)
          ├── Fable (writes the code)
          └── agent objects (persona + task + tools + sub-agent budget)
                 └── sub agents (spawned per run, capped by the form)
                        └── engines: Grok Bot / Claude / Gemini / Codex
```

Frame evidence: deck 10 (07:03) for the top three levels; the Agents screens (05:22-06:32) for the
agent and sub-agent levels; deck 05/07 for the engine list. The arrow directions in the diagram above
are the author's stated relationship, not an observed runtime call graph.

## 4. Agent observability that the app shows

- **Bot City** (`192.168.1.33:3230/city`): "Your agents and sub agents at work in one office." An
  isometric 3D office with desks and labelled rooms, plus per-engine waiting counts ("Grok Bot 2
  waiting", "Claude 2 waiting") and "Waiting on you 4". Frame `frames/frame_000787.jpg` (06:33).
- **Board / kanban**: real, not narration. The same screen has an `Office` / `Board` toggle; the Board
  shows four columns - "Waiting on you - Needs your OK before it goes on", "Pending - In line, not
  started yet", "Running - Being worked on right now", "Done - Finished, result kept" - with cards
  carrying agent, engine and model ("test 2 - Grok Bot - Set by your Bot"). Frames
  `frames/frame_000833.jpg` (06:56, counters "0 Waiting on you / 0 Pending / 0 Running / 18 Done /
  0 Failed"), `frames/frame_000843.jpg` (07:01, dark theme), `frames/frame_001001.jpg` (08:20).
- **Mission control**: a nav item in the app chrome at 05:21
  (`frames/frame_000645.jpg`) - the same concept this project is being built for.

## 5. What is not shown

- No evidence of agent-to-agent message passing beyond the "sub agents" cap in the form.
- No retry policy, no scheduling UI, no shared memory between agents other than the Brain repository.
- No agent versioning; the form has one `soul.md` upload and no history.
- The "Hermes as orchestrator in every dashboard" feature is explicitly described as next iteration
  ("that'll be the next iteration", 07:30-07:35 in speech), so it is a plan, not a shipped capability.
