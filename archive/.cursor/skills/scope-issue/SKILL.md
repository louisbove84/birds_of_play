---
name: scope-issue
description: Turn a Birds of Play discussion or rough idea into one agent-ready GitHub issue. Use when asked to write an issue, split a large task, or prepare work for the agent-ready label.
---

# Scope issue

Write one issue that an agent can finish in one pull request.

## Steps

1. Read `AGENTS.md`, `docs/context/PRODUCT.md`, and `docs/context/CURRENT_STATE.md`.
2. Restate the requested outcome in one sentence.
3. Split anything that needs more than one pull request.
4. Fill the Agent task template fields: goal, done when, allowed paths, out of scope, verify.
5. Name the frozen areas the agent must leave alone.
6. Do not add the `agent-ready` label. A human applies that label.

## Issue quality bar

An issue is ready only when a stranger could tell:

- What success looks like
- Which files may change
- Which command proves it
- What must not be done

If the request is still a product discussion, keep it as discussion notes and do not create an implementation issue.
