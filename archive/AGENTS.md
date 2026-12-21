# Birds of Play agent instructions

Read this file before changing the repository. Project context lives in `docs/context/`. Skills for the pull-request loop live in `.cursor/skills/`.

## Current mission

Build the agent operating loop first, then the product.

The long-term product is a local-first wildlife camera. The current tree is still the earlier desktop demo. Until a later issue says otherwise:

- Treat `src/`, `web/`, `api/`, `public/`, and the Vercel files as the frozen desktop demo.
- Do not rewrite, archive, or delete that demo unless the issue explicitly allows it.
- Prefer small pull requests that change one thing and name a verification command.

## Read order

1. `AGENTS.md`
2. `docs/context/WORKFLOW.md`
3. `docs/context/CURRENT_STATE.md`
4. `docs/context/DECISIONS.md`
5. The GitHub issue or pull request that started the work

Read `docs/context/PRODUCT.md` when the change touches product behavior, hardware, or machine learning.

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
- Ask before deleting functionality, moving the demo, changing hardware assumptions, or adding a new runtime dependency.
- Do not claim accuracy, uptime, or hardware fitness without test data.

## Verification

Every pull request must say how it was checked.

Until CI is repaired, do not treat the current GitHub Actions result as proof. `.github/workflows/build-test.yml` still swallows configure, build, and test failures. Report the commands you ran and whether they actually passed.

When a check fails, read the log, fix the cause, push, and re-run the same check.

## Code and docs

- Follow `.cursorrules` for C++ style.
- Keep agent-facing instructions in `AGENTS.md`, `docs/context/`, `.cursor/rules/`, and `.cursor/skills/`.
- Update those files when the workflow changes.
- Do not add extra planning documents for ordinary feature work.

## Out of scope unless an issue says so

- Embedded firmware
- Species-model training
- Enclosure CAD
- Cloud services, subscriptions, or a required home server
- Reviving MongoDB, the Vercel demo, or the multi-server desktop UI
