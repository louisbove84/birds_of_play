# Agent pull-request workflow

The goal is a loop a human can start in a few minutes: issue, agent pull request, automated repair, human merge.

```text
Human writes issue
  -> human labels agent-ready
    -> agent implements and opens PR
      -> CI runs
        -> fail: agent fixes the same branch
        -> review comment: agent addresses it
      -> human reviews and merges
```

## Human steps

1. Open a GitHub issue from the **Agent task** template.
2. Fill in the goal, done condition, allowed paths, out of scope, and verify command.
3. Create these labels if they do not exist: `agent-ready`, `agent-blocked`, `needs-human`.
4. Add `agent-ready` only when the issue is small enough for one pull request.
5. Review the pull request for product behavior. Merge when the done condition is met.

Do not label an issue `agent-ready` if it asks for a repo-wide rewrite, a hardware purchase decision, or a product change that still needs discussion.

## Agent steps

Use the matching skill:

- New implementation: `.cursor/skills/implement-issue/SKILL.md`
- Failing checks: `.cursor/skills/fix-ci/SKILL.md`
- Review comments: `.cursor/skills/address-review/SKILL.md`
- Turning a discussion into an issue: `.cursor/skills/scope-issue/SKILL.md`

The agent should:

1. Read `AGENTS.md` and the issue.
2. Create a branch from `main`.
3. Change only the allowed scope.
4. Run the verify command from the issue.
5. Open one pull request that references the issue.
6. Stay on that pull request until checks pass or a human is required.

If the issue is ambiguous, comment on the issue, add `needs-human`, and stop.

## Automation setup

Repository files make the loop possible. Cursor Automations make it run without a chat prompt. Create these in the Agents Window or at the automations page, scoped to `louisbove84/birds_of_play`:

| Automation | Trigger | Agent job |
|---|---|---|
| Implement ready issue | GitHub issue label `agent-ready` added | Follow `implement-issue` and open a PR |
| Repair failing CI | GitHub CI completed, conclusion failure, on a pull request | Follow `fix-ci` on the PR branch |
| Address review | GitHub PR review submitted with changes requested, or a PR review comment | Follow `address-review` |

Keep pull-request creation enabled. Keep merge disabled.

You can also comment `@cursor` on an issue or pull request to start the same work by hand.

## Repair limits

Stop and add `needs-human` when:

- The failure is in frozen demo code the issue did not mention
- The fix needs a product decision
- The same check has failed after two repair pushes
- Secrets, hardware, or local camera access are required

## What this setup does not do yet

- It does not repair the current CI workflow
- It does not create the GitHub labels
- It does not turn on the Cursor Automations; those are account settings
- It does not move the desktop demo into `legacy/`
