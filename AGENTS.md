# Birds of Play agent instructions

Before editing, read the [plan](PLAN.md), [architecture](ARCHITECTURE.md) and the relevant request, issue or PR. The rules below apply across workflows.

## Choose the workflow

| Task | Skill | Result |
| --- | --- | --- |
| Turn an idea into a defined task | [scope-issue](.cursor/skills/scope-issue/SKILL.md) | A scoped issue or the decision needed to write it |
| Build an approved change | [implement-issue](.cursor/skills/implement-issue/SKILL.md) | A tested change on a PR branch |
| Compare revisions | [benchmark-evaluate](.cursor/skills/benchmark-evaluate/SKILL.md) | Measurements and limitations |
| Diagnose a failed check | [fix-ci](.cursor/skills/fix-ci/SKILL.md) | A verified repair or a specific blocker |
| Respond to PR feedback | [address-review](.cursor/skills/address-review/SKILL.md) | A fix or answer for each review thread |

## Keep decisions separate from proposals

- [PLAN.md](PLAN.md) records confirmed product decisions and sequence. Only commit or push plan edits when a human explicitly asks to push them.
- [ARCHITECTURE.md](ARCHITECTURE.md) describes the design. [DATA.md](DATA.md) defines replay inputs and the proposed event record.
- Keep task checklists, estimates, experiments and unresolved choices in GitHub Issues. Never turn a suggestion, cost estimate or fixture value into a requirement without owner approval.
- Update the relevant document when an approved decision changes. Keep shared instructions here and procedures in `.cursor/skills/`. Avoid extra planning files for ordinary changes.

## Writing readable Markdown

- Start with what the reader needs to know. Distinguish what works today from planned features and illustrative examples.
- Group related details under short, descriptive headings. In a long guide, name the major parts first and put each component under the part it belongs to.
- Use bullets for related points, numbered steps for actions in order and small tables for comparisons. Bold the few words that help a reader scan each item.
- In an architecture overview, group components in named Mermaid subgraphs. Match those names to the section headings so readers can jump from the diagram to the details.
- Keep labels short and check the layout at phone width. Move state transitions, examples and other detailed flows into their own sections when they crowd the overview.
- After reorganizing a guide, check that links from other files still land on the intended headings.

## Work within the request

- Only a human applies `agent-ready`. Start implementation when the issue has that label or a human directly requests the work in chat.
- Flag missing decisions on the issue and use `needs-human` if available. Continue independent work while a decision is pending.
- Keep one small PR per implementation issue. Use the existing branch for revisions, reviews and CI repairs. A human reviews and merges. Do not merge or push to `main`.
- Respect the allowed paths. If none are given, change only what the acceptance criteria require. Leave unrelated cleanup for another task.
- Ask before deleting functionality, restoring archived code, changing hardware assumptions or adding a runtime dependency.
- Leave `archive/` untouched during MVP development. Its removal is a separate task after the MVP works.
- Require explicit scope for root Vercel files, archived code, the legacy UI, embedded firmware, species training, enclosure CAD, hosted services, subscriptions or a required home server.

## Verify and report

- For timing changes, run both [replay and test commands](README.md#try-the-activity-example) from the repository root. For other changes, use the checks appropriate to the task.
- In every PR, report the actual command or procedure, expected and observed results, and any unrun checks with reasons. Check the underlying output even when CI is green.
- Separate synthetic results from camera observations. Leave hardware checks pending until measured. Only claim accuracy, uptime or hardware fitness from relevant data.
- Keep household recordings and credentials private. Use synthetic fixtures and sample IDs in the repository and issues.
