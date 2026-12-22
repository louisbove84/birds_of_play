---
name: scope-issue
description: Shape a Birds of Play idea into a tracker, experiment or implementation issue. Use for backlog planning, splitting work or checking readiness before coding.
---

# Scope an issue

State the outcome in one sentence. Check existing issues for a match before drafting another one.

## Choose the right kind of work

| Goal | Issue type | Done when |
| --- | --- | --- |
| Coordinate several deliverables | A tracker (epic) with linked sub-issues | The combined outcome works |
| Learn from a measurement | An experiment with setup, observations and a decision rule | Recorded evidence supports a decision |
| Change one behavior | An [implementation task](../../../.github/ISSUE_TEMPLATE/agent-task.md) | A check demonstrates the requested behavior |

A tracker can contain both experiments and implementation tasks. Split work at independently verifiable outcomes. Keep unresolved product discussions as notes.

## Test the assumptions

1. Trace each requirement to an owner decision, the request or an existing contract. Check for conflicts with the current design. Keep unconfirmed assumptions out of acceptance criteria.
2. Separate the outcome from the proposed solution. For example, “save a readable photo through glass” leaves the choice of board open.
3. Identify prerequisites, including missing hardware or recordings. Record what can be tested now and what must wait.
4. If a choice changes scope or what counts as success, ask the smallest question that resolves it. Leave the affected task pending.

## Hand off the issue

- Recommend [who should finish](../../../AGENTS.md#who-needs-to-be-involved) and give the reason. Only the owner can opt in to agent completion. A recommendation does not grant permission.
- Link the parent and dependencies when applicable. State the blocker and what would unblock it.
- For implementation, fill the linked template. Pair each acceptance criterion with an input, an observable result and a verification step. Name allowed paths, exclusions and the screenshot or clip that will demonstrate success.
- For an experiment, specify what to record, including failures. A camera trial can finish with evidence in the issue and no code changes. Keep it open if evidence is incomplete.
