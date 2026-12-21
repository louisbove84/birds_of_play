# Birds of Play agent instructions

Read this file before changing the repository. Decisions and sequencing live in `PLAN.md`. How the system is built lives in `ARCHITECTURE.md`. Skills for the pull-request loop live in `.cursor/skills/`.

## Current mission

Start from the plan. Do not carry the archived codebase forward unless an issue explicitly asks for a specific archived file.

The long-term product is a local-first wildlife camera. Until a later issue says otherwise:

- Leave `archive/` untouched during MVP development. Its removal is a separate task after the MVP works.
- Leave the Vercel deployment files at the repository root unless the issue explicitly allows a change there.
- Prefer small pull requests that change one thing and name a verification command.

## Read order

1. `AGENTS.md`
2. `PLAN.md`
3. `ARCHITECTURE.md`
4. The GitHub issue or pull request that started the work

## Operating loop

1. Work starts from a GitHub issue that uses `.github/ISSUE_TEMPLATE/agent-task.md`.
2. A human labels the issue `agent-ready` when it is safe to hand off.
3. The agent implements only that issue, on a branch, and opens one pull request.
4. CI and review comments are the repair loop. Fix the branch; do not open a second PR for the same issue.
5. A human reviews product choices and merges.

Do not merge. Do not push to `main`. Do not start work from an unlabeled issue unless a human asked in chat.

## Scope rules

- One issue, one pull request.
- Stay inside the paths named by the issue. If the issue names no paths, change only what the done condition requires.
- Leave unrelated cleanup for a later issue.
- Ask before deleting functionality, restoring archived code, changing hardware assumptions, or adding a new runtime dependency.
- Do not claim accuracy, uptime, or hardware fitness without test data.
- Do not commit or push `PLAN.md` or other plan documents unless a human explicitly asks to push.

## Verification

Every pull request must say how it was checked.

- For timing changes, run `python3 -m unittest discover -s tests -v` and `python3 tools/replay.py tests/fixtures/activity.json`.
- For baseline comparisons, use the `benchmark-evaluate` skill and the issue's verification steps.
- Separate synthetic results from camera observations. Flag any checks that still require hardware.

Report the commands you ran and whether they actually passed. A green workflow result is not proof if the underlying command failed.

When a check fails, read the log, fix the cause, push, and re-run the same check.

## Code and docs

- Keep agent-facing instructions in `AGENTS.md` and `.cursor/skills/`.
- Keep confirmed decisions and sequencing in `PLAN.md` and system design in `ARCHITECTURE.md`.
- Keep task checklists, experiments, estimates and unresolved choices in GitHub Issues. Do not promote suggestions, cost estimates or replay values to requirements without owner approval.
- Update those files when the workflow or a recorded decision changes, and only push plan edits when a human asks.
- Do not add extra planning documents for ordinary feature work.

## Out of scope unless an issue says so

- Embedded firmware
- Species-model training
- Enclosure CAD
- Cloud services, subscriptions, or a required home server
- Reviving archived project code or the old multi-server UI
