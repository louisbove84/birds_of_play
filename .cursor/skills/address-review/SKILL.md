---
name: address-review
description: Respond to existing Birds of Play pull request feedback. Use for reviewer questions, requested revisions or unresolved inline comments.
---

# Address review feedback

Read each unresolved thread against the latest diff. Check whether a later commit already addressed it.

| Feedback | Response |
| --- | --- |
| Question | Answer with a file, test result or design decision. Leave the code alone unless the question reveals a defect. |
| In-scope defect | Reproduce the problem when possible, fix it and run the relevant check. |
| Already fixed | Point to the commit and the result that confirms the fix. |
| New scope | Explain what additional work it would require. Leave the decision with the owner. |
| Conflicting requests | Quote the conflicting requirements and ask the reviewer which applies. Pause only the disputed change. |

Group related fixes into one update. Push the fixes and check the revised PR. Never dismiss a failing check to satisfy a comment.

Reply once per addressed thread with the answer or change, the evidence and anything still pending. Leave unresolved decisions open.

After a revision, refresh the [visual proof](../../../AGENTS.md#show-the-result) and [recheck the handoff](../../../AGENTS.md#finish-or-hand-back). Resolving a thread does not authorize merging.
