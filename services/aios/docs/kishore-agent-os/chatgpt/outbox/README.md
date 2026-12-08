# outbox

One directory per round: `round-001/`, `round-002/`, and so on. ChatGPT writes here; the coding agent
reads here and never writes here.

Per round, expected contents:

```
round-001/
  SUMMARY.md                10 lines max: what you concluded, what the agent must do next, what you need
  proposals/001-slug.md     one file per proposal, from ../proposals/000-template.md
  proposals/002-slug.md
```

Rules: three artefacts per round at most; no media; no credentials; plain dashes only. Anything that
is only a question goes in `../INBOX.md` instead of a proposal.
