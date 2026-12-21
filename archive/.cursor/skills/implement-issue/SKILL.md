---
name: implement-issue
description: Implement one GitHub issue for Birds of Play and open a single pull request. Use when an issue is labeled agent-ready, when asked to implement an issue, or when starting feature work from a scoped task.
---

# Implement issue

Turn one ready GitHub issue into one pull request.

## Before coding

1. Read `AGENTS.md`, `docs/context/WORKFLOW.md`, and `docs/context/DECISIONS.md`.
2. Read the issue body. If goal, done condition, or verify command is missing, comment on the issue, add `needs-human` if you can, and stop.
3. Confirm the issue is labeled `agent-ready`, unless a human asked in chat to implement it.
4. Check that the work fits one pull request. If it does not, stop and say how to split it.

## Implementation

1. Create a branch from the latest `main`.
2. Change only the allowed paths.
3. Keep the frozen desktop demo untouched unless the issue allows it.
4. Add or update tests when behavior changes.
5. Run the issue's verify command and any local check that proves the done condition.
6. Commit with a conventional subject of 50 characters or fewer.

## Pull request

Open one pull request against `main` that includes:

- The issue number
- What changed
- The verify command and result
- Anything left out of scope

Do not merge. If CI fails after the pull request opens, switch to the `fix-ci` skill and stay on the same branch.
