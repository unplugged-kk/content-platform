# CONSTRAINTS - protected behaviour and who may change it

## Protected

| Rule | Why | Who may change it |
|---|---|---|
| `unplugged-kk/dotfiles` is the single source of truth for agent, skill, MCP and pstack definitions | it declares itself "not a scheduler, a task store, or a worker supervisor" (`dotfiles/docs/agent-os/README.md:40-42`); two sources of truth for definitions is the failure mode | Kishore |
| This repo stores runtime state only; it never edits definitions | same | Kishore |
| Approvals carry the exact payload and a `payload_hash`; the executor verifies the hash before acting | an approval of an intent can be reused for different content | Kishore; the hash check may never be removed |
| Nothing that sends, posts, publishes, deploys or spends runs unattended | machine already has repo-wide trust and unattended shell (`audit/security-audit.md` S-01, S-02) | Kishore |
| No Kafka, Kubernetes, Temporal or Redis without a written decision | D-003 | Kishore, via `decision-log.md` |
| The legacy video sampler keeps its 12-frame / 5 s-floor behaviour | backwards compatibility, pinned by 36 tests | Kishore |
| `main` is never force-pushed | shared history | nobody |
| ChatGPT writes only inside `docs/kishore-agent-os/chatgpt/` | channel isolation, evidence integrity | nobody |

## Git rules

- Never force-push `main` or `collab/chatgpt`.
- Check `git status` and the staged diff before committing; state the full SHA in the handover.
- Do not commit generated media: `frames/`, `ocr/`, `frame-contact-sheets/`, `source/`, `*.mp4`,
  `*.json3` are git-ignored on purpose.
- Do not revert uncommitted work you did not write. `dotfiles` carries a pre-existing user edit to
  `home/.pi/agent/settings.json`.

## Secrets

- No tokens, keys, cookies or account identifiers in docs, commits, or the collaboration branch. The
  repo is public.
- The audit names credential *locations* by path only; it must never gain values.
- `~/.codex/config.toml` holds a literal API key that the repo's own rule forbids in its manifest.
  It is recorded as a finding, not copied anywhere.

## Databases and destructive operations

- No database exists for this project yet. When one does: never run migrations against a live database
  without an approval record; local only for now.
- Never run `terraform apply`, `kubectl apply`, publishing commands or spend commands from an agent
  run without an approval.
- Do not delete `knowledge-library/**/frames|ocr|source`; regenerating costs a full re-download and
  several hours.
