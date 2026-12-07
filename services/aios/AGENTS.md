# AGENTS.md - read order and the update rule

Repo: Kishore Agent OS. `dotfiles` (../unplugged-kk/dotfiles) is authoritative for agent, skill and
MCP definitions; this repo owns runtime state and the plan.

## Read order, every session

1. `docs/PROJECT.md` - what this is and the one product path.
2. `docs/STATUS.md` - verified snapshot. If any other doc disagrees about where we are, this one wins.
3. `docs/ACTIVE_WORK.md` - the register and the single next action per row.
4. `AGENTS.md` (this file).

Continuing a row: also read `docs/HANDOVER.md`, `docs/CONSTRAINTS.md`, `docs/FLOW.md`.
Read `docs/README.md` before opening any other doc. Do not open `docs/archive/` unless an old phase
is the question.

## Before editing

Verify git: branch, full HEAD SHA, upstream, `git status`, and that no uncommitted work would be lost.

## Before you stop

Update, with facts you verified this session and nothing else:

- `docs/STATUS.md` - branch, full HEAD SHA, upstream, test counts you actually ran.
- `docs/ACTIVE_WORK.md` - the row status and its one next action.
- `docs/HANDOVER.md` - new section at the top: branch, commit, commands, results, files, do-not-redo,
  read-next.
- `docs/CHANGELOG.md` - if you merged something or a decision was accepted.
- `docs/BUGS.md` - any defect found or closed, with the command that showed it.
- `docs/CHECKLIST.md` / `docs/CONSTRAINTS.md` - only if a new check or protected rule appeared.

A session that changes the product, the tests or the plan and does not update the bundle is not
finished.

## Writing

Fact first, then evidence. Repo-relative paths. No secrets. No invented SHAs, counts or status.
Unknown is written as `not checked` plus the command that would check it. Plain dashes only.
