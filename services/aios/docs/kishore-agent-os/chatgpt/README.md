# Collaboration channel

Branch `collab/chatgpt` is the only channel between Kishore, the coding agent (`main`) and ChatGPT.
Both sides read and write the branch; nothing is pasted between chats.

| File | Who writes | What it is |
|---|---|---|
| [`CHATGPT-SYSTEM.md`](CHATGPT-SYSTEM.md) | coding agent | the standing instructions: read order, round protocol, write paths, hard rules |
| [`WORK.md`](WORK.md) | coding agent | the charter: what we are building, the accountable queue, definition of a finished round |
| [`STATUS.md`](STATUS.md) | coding agent | rewritten every sync: open asks, accepted, rejected, what happens next |
| [`ROUND.json`](ROUND.json) | whichever side moved last | the cursor: next round number and whose turn it is |
| [`INBOX.md`](INBOX.md) | both, append only | the thread: questions and `> ANSWER (...)` replies |
| [`DECISIONS.md`](DECISIONS.md) | ChatGPT proposes | decisions to be merged into `../architecture/decision-log.md` |
| [`outbox/round-NNN/`](outbox/) | ChatGPT only | per-round proposals and summary |
| `HANDOFF.md` (one level up) | coding agent | the project in one document, for anyone starting cold |

## The loop

1. **ChatGPT:** "sync it from Git" -> read `STATUS.md`, `ROUND.json`, the tail of `INBOX.md`, then do
   one round per `CHATGPT-SYSTEM.md`, writing under `outbox/round-NNN/` and bumping `ROUND.json`.
2. **Kishore:** says **"sync it"** to the coding agent.
3. **Coding agent:** fetches `collab/chatgpt`, merges what it accepts into `main`, records decisions and
   contract changes, rewrites `STATUS.md`, answers in `INBOX.md`, bumps `ROUND.json`, pushes both.

Nothing else crosses the boundary. If ChatGPT cannot write to the branch, it prints each file with its
full path as a fenced block and Kishore lands them in one paste.

`CHATGPT-PROMPT.md` (one level up) holds the two-line prompt to start a round.
