---
name: implement-issue
description: Implement a scoped Birds of Play code or documentation change and prepare its pull request. Use for a ready implementation task or a direct request to make a specific change.
---

# Implement an issue

## Before editing

1. Identify the requested behavior, allowed paths and how to verify success. If the request covers a whole tracker or still needs a product decision, use [scope-issue](../scope-issue/SKILL.md) to isolate the next task.
2. Match each acceptance criterion to a check. If the goal, completion criteria or verification procedure are missing, report the gap and pause the affected work.
3. Find the existing implementation and tests. Check for an open PR for this task. Create a branch from the latest `main` only for new work.

## Build and test

Make the smallest change that satisfies the criteria. Add or update tests for changed behavior. For a bug, reproduce the failure first when possible and rerun the same case after the fix.

Choose checks that match the change.

| Area | What to verify |
| --- | --- |
| Event grouping | Test an isolated hit and hits just before, at and after each [timing boundary](../../../ARCHITECTURE.md#event-management). A hit at the confirmation deadline qualifies. A hit at the quiet deadline starts a new candidate. |
| Event storage | Check the [record format](../../../DATA.md#proposed-on-device-record), missing photos and an interrupted save. Earlier completed events must remain readable. |
| Documentation | Check relative links, anchors and examples against the files or output they describe. |

If a hardware check is blocked, complete the independent software checks and leave the hardware criterion open.

## Deliver the change

- Review the diff against the criteria. Use a conventional commit subject of 50 characters or fewer.
- Push the branch and open or update the PR against `main` using the [PR template](../../../.github/PULL_REQUEST_TEMPLATE.md). Link the issue or summarize the direct request. Map each criterion to its result and flag remaining work.
- Route a failed check to [fix-ci](../fix-ci/SKILL.md). Use [address-review](../address-review/SKILL.md) for reviewer feedback.
