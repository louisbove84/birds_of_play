---
name: address-review
description: Address review comments on a Birds of Play pull request. Use when a review requests changes, when inline comments arrive, or when asked to respond to PR feedback.
---

# Address review

Stay on the existing pull request and resolve feedback that is in scope.

## Steps

1. Read `AGENTS.md`, `PLAN.md`, `ARCHITECTURE.md`, the pull request, and every unresolved review comment.
2. Separate comments into: must fix, question, and out of scope.
3. Fix must-fix comments on the same branch.
4. Answer questions in the review thread with the relevant file or result.
5. If a comment asks for out-of-scope work, say so and leave the thread for a human.
6. Push fixes and re-run the verify command.
7. Reply on each thread you addressed.

## Rules

- Do not dismiss a failing check to satisfy a comment.
- Do not expand the pull request into a new feature.
- Do not merge.
- If two comments conflict, stop and ask the human reviewer.
