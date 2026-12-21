---
name: fix-ci
description: Repair failing checks on an existing Birds of Play pull request. Use when CI fails, a verify command fails, or asked to make a PR branch green.
---

# Fix CI

Repair the current pull request branch. Do not open a second pull request for the same failure.

## Steps

1. Read `AGENTS.md` and the pull request.
2. Identify the failing check and read its log. Do not guess from the check name alone.
3. Reproduce the failure locally with the same command when the environment allows it.
4. Fix the cause on the existing branch.
5. Re-run the same command.
6. Push the fix.
7. Summarize the failure, the fix, and the new result on the pull request.

## Stop conditions

Comment and stop, and add `needs-human` if you can, when:

- The failure is in frozen demo code the issue did not mention
- The current workflow reports success while the underlying command failed
- The same check still fails after two repair pushes
- The fix needs a product decision, secret, or hardware

## Current CI caveat

`.github/workflows/build-test.yml` still uses `|| echo` after configure, build, and test commands. A green result from that workflow is not proof. Prefer the issue verify command and the actual compiler or test output.
