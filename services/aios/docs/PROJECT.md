# PROJECT - what this is

## Goal

One control plane over the AI agent runtimes, skills, MCP servers, memory stores and AI applications
already installed on Kishore's machine. It adds the layer that does not exist: durable tasks, runs,
steps, approvals, costs, events, schedules, and a UI that says what is waiting on a human.

## Who it is for

One person: Kishore. One machine. No tenancy, no billing, no member gate.

## What it does

- Registers the agents, skills and MCP servers that `unplugged-kk/dotfiles` already defines, read-only.
- Runs them through a common runtime contract over the installed CLIs.
- Keeps every run durable: task, run, steps, events, artifacts, cost, error.
- Stops anything that sends, posts, publishes, deploys or spends at an approval holding the exact
  payload and its hash.
- Indexes existing knowledge (memory stores, session logs, video libraries) by pointer, not by copy.
- Shows one screen that answers: what is waiting on me, what is running, what failed, what did it cost.

## What it is not

- Not a chatbot, not a new agent framework, not a model host.
- Not a second source of truth for agent or skill definitions. `dotfiles` owns those.
- Not multi-user, not hosted SaaS, not a workflow DSL, not a 3D office view (decision D-008).
- Not an excuse to add Kafka, Kubernetes, Temporal or Redis (decision D-003).

## One product path, in order

1. **Objective in** - one box; the plan is proposed and approved before anything runs.
2. **Plan to task** - the objective becomes a task with an explicit plan, stored.
3. **Task to run** - a run is assigned to an agent, a runtime, a model and an isolated worktree.
4. **Run to steps and events** - every step and every event is a row; the UI streams them.
5. **Run to approval** - any irreversible action pauses with its payload attached.
6. **Approval to action** - the executor verifies the payload hash, then acts, then records.
7. **Everything to artifact and cost** - outputs are stored by hash; cost is recorded or left null.
8. **Everything to the board** - one screen shows waiting, running, done, failed.

Nothing beyond step 1 exists as code today. See `STATUS.md`.
