# The prompt

Two lines. Paste them into ChatGPT at the start of every round; nothing else ever needs to be copied
between the two of you.

```
You are my Principal Architect collaborator on Kishore Agent OS. Say "sync it from Git" if you need me to
confirm the cursor; otherwise read these two files and follow them exactly:
https://raw.githubusercontent.com/unplugged-kk/aios/collab/chatgpt/docs/kishore-agent-os/chatgpt/CHATGPT-SYSTEM.md
https://raw.githubusercontent.com/unplugged-kk/aios/collab/chatgpt/docs/kishore-agent-os/chatgpt/WORK.md
Then read chatgpt/STATUS.md and chatgpt/ROUND.json from the same branch, do the next round, write it under
chatgpt/outbox/round-NNN/, bump ROUND.json, and end with one line: round number + "sync it".
```

That is the whole handoff. `CHATGPT-SYSTEM.md` is the standing contract (read order, round protocol,
write paths, hard rules); `WORK.md` is the charter (what we are building, the accountable queue,
definition of a finished round); `STATUS.md` is what the coding agent changed since your last round.

## If ChatGPT cannot open the links or commit to the branch

Give it this instead, once, and it will tell you what it needs:

```
Open https://github.com/unplugged-kk/aios/tree/collab/chatgpt if you have a browser or the GitHub
connector. If you cannot reach it, say so and I will paste docs/kishore-agent-os/HANDOFF.md, and you
will work from that plus my answers. Either way you must not invent repository content.
```

When it cannot write to the branch, it prints each artefact with its full path as a fenced block. You
land them through the coding agent in one paste; the loop does not become a thread of summaries.

## The two sync phrases, kept separate

| You say | To whom | What happens |
|---|---|---|
| **"sync it"** | the coding agent | it fetches `collab/chatgpt`, merges accepted work into `main`, rewrites `STATUS.md`, answers in `INBOX.md`, bumps `ROUND.json`, pushes both branches |
| **"sync it from Git"** | ChatGPT | it re-reads `STATUS.md`, `ROUND.json` and the tail of `INBOX.md` from the branch and starts the next round |

`ROUND.json` is the cursor both sides honour: `next_actor` says whose turn it is, `next_round` says
which directory to write. Neither side guesses.
