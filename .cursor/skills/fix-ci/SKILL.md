---
name: fix-ci
description: Diagnose and repair a failed Birds of Play verification command or PR check. Use to distinguish a regression from an unrelated deployment failure.
---

# Repair a failed check

1. **Locate the failure.** Match the run to the PR commit. Read the log and identify the first failing command, exit status and relevant error.
2. **Check the cause.** Compare the failure with the base revision. Reproduce the command with the same input and environment when possible. Report missing logs or uncertain causes.
3. **Repair the cause.** Change only the code or configuration responsible for an in-scope failure. Never weaken a test, skip a check or hide its exit status to get a green run.
4. **Verify the repair.** Rerun the failing command, push the fix and inspect the new run. Report the failing step, cause, fix and final result on the PR. Refresh the [proof](../../../AGENTS.md#show-the-result) and [recheck eligibility](../../../AGENTS.md#finish-or-hand-back) before finishing.

## When to stop

Pause the affected repair and report the blocker on the PR in any of these cases.

- The fix requires out-of-scope files, hardware, a secret or a product decision.
- The workflow reports success even though its underlying command failed.
- The same check still fails after two repair pushes.

For example, a failed Vercel deployment and a passing activity replay are separate results. A documentation change alone does not authorize deployment repairs.
