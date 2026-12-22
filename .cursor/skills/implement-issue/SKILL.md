---
name: implement-issue
description: Take a Birds of Play issue or existing PR through implementation, visual proof and the approved handoff. Use for a direct request to change or finish one item.
---

# Implement an issue or continue a PR

## Before editing

1. Read the [owner's handoff](../../../AGENTS.md#delegate-an-issue-or-pr), the item and its discussion. Record the mode, scope and planned proof. If the request covers a tracker or needs a decision, use [scope-issue](../scope-issue/SKILL.md) to isolate the next task.
2. Match each acceptance criterion to a check. If the goal, allowed paths or verification steps are unclear, report the gap and pause the affected work.
3. For an issue, look for a matching open PR before branching from `main`. For an existing PR, read the full diff, checks and review threads. Continue on its branch and preserve the author's work.

## Build and test

Make the smallest change that satisfies the criteria. Add or update tests for changed behavior. For a bug, reproduce the failure first when possible and rerun the same case after the fix.

Choose checks that match the change.

| Area | What to verify |
| --- | --- |
| Optional desktop replay | Test an isolated hit and hits just before, at and after each [timing boundary](../../../DATA.md#how-replay-groups-motion-hits). A hit at the confirmation deadline qualifies. A hit at the quiet deadline starts a new candidate. |
| Burst storage | Check the [record format](../../../DATA.md#proposed-on-device-record), missing photos and an interrupted save. Earlier completed bursts must remain readable. |
| Documentation | Check relative links, anchors and examples against the files or output they describe. |

If a hardware check is blocked, complete the independent software checks and leave the hardware criterion open.

## Deliver the change

- Review the diff against the criteria. Use a conventional commit subject of 50 characters or fewer.
- Push the branch and open or update the PR against `main` using the [PR template](../../../.github/PULL_REQUEST_TEMPLATE.md). Map each criterion to its result and flag remaining work.
- Route a failed check to [fix-ci](../fix-ci/SKILL.md). Use [address-review](../address-review/SKILL.md) for reviewer feedback.
- [Post visual proof](../../../AGENTS.md#show-the-result) for the final revision. Use a GitHub attachment or a direct link to the viewable media.
- Apply [finish or hand back](../../../AGENTS.md#finish-or-hand-back). Require the tested head at merge time. With GitHub CLI, use `--match-head-commit "$TESTED_SHA"`. If a guarded merge is unavailable, leave the PR open.

### Attach evidence with GitHub CLI

If `gh pr comment --help` lists `--attach`, set `PR` to the PR number and `REPORT` and `MEDIA` to the local file paths. Inspect the report and media for private data before posting.

```sh
gh pr comment "$PR" --body-file "$REPORT" --attach "$MEDIA"
```
