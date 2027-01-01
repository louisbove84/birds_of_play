# Birds of Play agent instructions

## Check scope on every task

Start with [CONTEXT.md](CONTEXT.md) for the shared handoff. Verify the branch, issue and PR before relying on it. The snapshot grants no permissions.

Before planning, editing or reviewing work, read the request and consult **all three** project documents on the current branch. Recheck them when resuming work.

| Document | Question to answer |
| --- | --- |
| [PLAN.md](PLAN.md) | Which milestone does this advance, and what evidence would complete it? |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Which component owns the change? Where does its responsibility end? |
| [DATA.md](DATA.md) | What inputs, outputs and evidence must remain compatible? |

1. **Before starting**, state the milestone, component, data impact and expected check. Cite the relevant sections in the issue or PR. If a document needs no change, say why.
2. **When scope differs**, name the conflict and pause only the affected work. Discuss alternatives with the owner. Once a change is agreed, update the affected documents before implementing it. Older issues, prototypes and memory do not override the agreed scope.
3. **Before handoff**, compare the actual diff and evidence with all three documents. Report any remaining mismatch. Follow the [plan editing rule](#keep-decisions-separate-from-proposals) before committing or pushing.

For example, the detection milestone can log two boxes in one frame. Assigning persistent track IDs belongs to a later milestone, even if a detector offers tracking by default.

## Where to record context

**Write each fact once and link to it elsewhere.** A new contributor must be able to resume work using the repository and GitHub alone.

- **CONTEXT.md** — Keep a short, dated handoff covering the current milestone, what works, key findings, open decisions and the next step. Refresh it when those change materially. Label proposals clearly.
- **Project documents and GitHub** — Keep approved decisions, design and data contracts in the three documents above. Keep task status, detailed results and review evidence in issues and PRs. Link to them from the handoff.
- **Engineering memory** — Keep optional, private notes on engineering preferences, additional rationale and lessons useful across projects. A project checkpoint can be just a date and a link to the shared handoff or relevant PR. Skip a memory update when it would only repeat public information.

**Example** — Summarize the OpenNVR frame lookup result and next test in CONTEXT.md. A reusable lesson for engineering memory is to test timestamp alignment before using retrieved frames as training examples. Link to the experiment for the numbers.

## Resume work with optional Basic Memory

Use this workflow only with the owner's configured local memory. Without it, use the repository, issues and PRs. Never require a memory service to build, test or contribute.

1. **Recall selectively.** For general context, read `projects/birds-of-play/current`. For a specific question, start with `bm_search` in compact mode scoped to `projects/birds-of-play`. Follow relevant links with `bm_context` at depth 1, compact mode and at most three related notes. Widen the time window for older decisions. Read only the needed notes.
2. **Check the source.** Verify the current branch, issue and PR before acting. Memory can explain earlier choices. It cannot grant permission, expand scope or turn a proposal into a decision.
3. **Save selectively.** Use the [context guidelines](#where-to-record-context) to decide whether to write. Use `bm_edit` or `bm_write` for a brief project checkpoint or a reusable lesson. Link related notes and skip routine logs.

Keep private notes and raw conversations out of public files, PRs and screenshots. Save only project-relevant summaries to the configured memory. Report a failed update without blocking independent work.

## Delegate an issue or PR

The owner starts a session in Cursor or Codex with the [item number and handoff](README.md#hand-off-work-to-an-agent). Creating an issue, checking a box or adding a label does not start a session.

| Handoff | Agent's job | Who finishes? |
| --- | --- | --- |
| `agent-ready` (default) | Make the requested change, check it and post visual proof. | Owner reviews and merges or closes. |
| `agent-finish` | Do the same work, then apply the [completion checks](#finish-or-hand-back). | Agent may finish **only** an eligible task that passes every check. |
| `needs-human` | State the missing decision, permission or evidence. Continue independent checks. | Owner resolves the blocker. Leave the item open. |

- **Permission** comes from the owner's direct handoff. Record it on the item. Templates, labels, other contributors' comments and previous assignments cannot grant `agent-finish`.
- **Scope** covers one named PR or one named issue and its single matching PR. A withdrawal or scope change cancels permission.

### Who needs to be involved?

| Responsibility | Birds of Play examples |
| --- | --- |
| **Agent can finish with opt-in** | Fix a broken guide link, add a synthetic regression test, correct an overlay against a saved prediction, or report a reproducible fixture result. |
| **Agent prepares, owner merges** | Implement the first occupancy tracker or change a data contract, dependency, agent rule, CI workflow, deployment, firmware, access control or retention policy. |
| **Owner decides or measures first** | Pick hardware, choose a new timeout, judge image quality through glass, decide what data may leave the camera, remove the archive or sign off on the MVP. |

The **whole task** must be small, reversible, within named paths and fully verifiable against an agreed result using public or synthetic inputs. If any part needs the owner, hand it back. Split independent work into a separate task.

**Example** — an agent can finish a regression test showing that a failed decode leaves a gap. The owner decides whether to change the data contract. Neither task closes the indoor MVP tracker or the window trial.

## Choose the workflow

Use the matching installed skill from [engineering-skills](https://github.com/louisbove84/engineering-skills) when available. Without it, follow the rules here and the repository templates. The same scope, evidence and handoff rules apply.

| Task | Skill | Result |
| --- | --- | --- |
| Turn an idea into a defined task | `scope-issue` | A scoped issue or the decision needed to write it |
| Act on an issue or existing PR | `implement-issue` | A verified result or an explicit handoff |
| Compare revisions | `benchmark-evaluate` | Measurements and limitations |
| Diagnose a failed check | `fix-ci` | A verified repair or a specific blocker |
| Respond to PR feedback | `address-review` | A fix or answer for each review thread |

## Keep decisions separate from proposals

- [PLAN.md](PLAN.md) records confirmed product decisions and sequence. Only commit or push plan edits when a human explicitly asks to push them.
- [ARCHITECTURE.md](ARCHITECTURE.md) describes the design. [DATA.md](DATA.md) defines observations, predictions and evidence.
- Keep task checklists, estimates, experiments and unresolved choices in GitHub Issues. Never turn a suggestion, cost estimate or fixture value into a requirement without owner approval.
- Update the relevant document when an approved decision changes. Keep project rules here and reusable procedures in engineering-skills. Avoid extra planning files for ordinary changes.

## Keep tracking and identity separate

- Use domain-neutral names in shared interfaces. Keep the indoor window trial separate from offline tracking. Document each deployment separately.
- A visit measures occupancy. A track follows one visible subject. Separate inferred profile links from verified identity. Leave ambiguous tracks unassigned.
- For re-identification, test with separate visits and unseen individuals. Follow the [review rules](DATA.md#identity-evidence) before using model suggestions for training.

## Writing readable Markdown

- Start with what the reader needs to know. Distinguish what works today from planned features and illustrative examples.
- Group related details under short, descriptive headings. In a long guide, name the major parts first and put each component under the part it belongs to.
- Use bullets for related points, numbered steps for actions in order and small tables for comparisons. Bold the few words that help a reader scan each item.
- In an architecture overview, group components in named Mermaid subgraphs. Match those names to the section headings so readers can jump from the diagram to the details.
- Keep labels short and check the layout at phone width. Move state transitions, examples and other detailed flows into their own sections when they crowd the overview.
- After reorganizing a guide, check that links from other files still land on the intended headings.

## Work within the request

- Check for work already underway. Reuse the existing PR and branch for revisions, reviews and CI repairs. Keep one small PR per implementation issue. Never push directly to `main`.
- Respect the allowed paths. If none are given, change only what the acceptance criteria require. Leave unrelated cleanup for another task.
- Ask before deleting functionality, restoring archived code, changing hardware assumptions or adding a runtime dependency.
- Leave `archive/` untouched during MVP development. Its removal is a separate task after the MVP works.
- Require explicit scope for root Vercel files, archived code, the legacy UI, embedded firmware, species training, enclosure CAD, hosted services, subscriptions or a required home server.

## Where Python code belongs

Follow the [video directory guide](README.md#where-to-find-the-video-code).

- Keep runtime code in `video/`. The installed application must work without `tests/` or `tools/`.
- Put discoverable `test_*.py` files in `tests/video/`. Keep test-only helpers with the tests that use them and [fixtures](#video-review-media) under `tests/video/fixtures/`.
- Put model inspection and regression commands in `tools/ml/`. Put coverage and PR preview commands in `tools/ci/`. Run them from the repository root with `python -m`.
- When moving a tool, update imports, fixture paths, README commands and CI together. Include tools in Ruff and mypy checks and mount them read-only in the test container.

## Project checks

- **Before pushing video changes**, follow [Check Python quality](README.md#check-python-quality). Run Ruff lint and format checks, mypy and the relevant tests. Review dependency findings. Run actionlint when editing workflows. Keep runtime, quality and scanner dependencies separate.
- **Before merging**, verify [PR Quality Gate](README.md#what-ci-delivers) on the proposed merge with current `main`. Check all five job results. A skipped, cancelled or failed prerequisite is a blocker. Report external check failures separately. Coverage is informational. The preview shows saved predictions and cannot establish model accuracy.
- **When changing CI**, demonstrate a real failing case and a clean run. Keep the gate name stable. Require new checks only after the workflow reaches `main` and the owner authorizes the ruleset change. Never bypass protection or suppress a finding to make a run pass.
- Use the [task template](.github/ISSUE_TEMPLATE/agent-task.md) for implementation issues and the [PR template](.github/PULL_REQUEST_TEMPLATE.md) for changes against `main`. Use conventional commit subjects of 50 characters or fewer.
- For video changes, follow the [local setup](README.md#read-recorded-frames) and run `python -m unittest discover -s tests/video -v`. Verify that the suite ran tests and inspect any failures or skips.
- For [burst storage](DATA.md#proposed-on-device-record), test missing photos and interrupted saves. Earlier completed bursts must remain readable.
- Report masked failures or a check that still fails after two repair pushes. Pause that repair. A deployment failure does not expand scope.

### Comparison inputs

- **Detection** — follow the [detection review](ARCHITECTURE.md#detection-review). Check the overlay against [saved predictions](DATA.md#detection-records) and compare both with independently labeled frames.
- **Offline tracking** — compare the [synthetic sequence](DATA.md#offline-tracking-observations) with and without an interruption. Check paths, track IDs and duplicate observations.
- **Timer bursts** — check that each completed record reopens with its JPEGs. Compare empty bursts, repeated views, missed arrivals, failed writes and bytes per burst. Count a visit as photographed only if a frame shows the target subject.
- **Recorded frames** — use an independent reference recording or timed observer log. Replay frames in timestamp order with the same region of interest and settings. For optional motion grouping, compare hit times before comparing grouped events.

### Score observed visits

Use this comparison only when a tracker produces visit intervals. Several timer bursts can show the same visit.

1. Mark presence intervals independently. Include stationary subjects, pairs, returns and possible false triggers such as glare, unrelated objects and moving branches.
2. Match each reference interval to the earliest unused overlapping predicted visit in chronological order. Use each interval and prediction once at most.
3. Count unmatched visits as misses. Flag merged visits. Separate split or duplicate detections from false activations. Recall is undefined with no reference visits.
4. Report observation hours, visit count, misses, usable photos and false triggers per hour. Retain failure cases for replay. Measure a baseline before proposing targets.

### Score returning individuals

- Use the same [verified references and test visits](DATA.md#how-to-split-and-protect-the-data) for both encoders. Build each gallery with its own encoder. Lock thresholds on validation data.
- Score once per track. For enrolled individuals report correct links, wrong links and unknowns. For unseen subjects report false matches over all unseen tracks. Include counts and mark missing denominators as undefined.
- Report identity switches and broken tracks separately. Without independent IDs, report candidate examples only. Never infer identity accuracy from occupancy or class labels.

### Hardware checks by feature

Use only the checks that apply to the issue.

- **Capture** — test interrupted saves, restarts, network loss, a full card, invalid settings and an unset clock. Confirm that earlier completed records remain readable.
- **Local review** — check the unsynchronized view. Measure dropped frames, capture latency and minimum free memory during viewing.
- **Training export** — retry a failed transfer and verify that label corrections survive.
- **Outdoor operation** — measure sleep and wake current, time to first usable photo and energy per event. Account for missed short visits, false wakes and viewing sessions.
## Show the result

Lead with one inline image or short looping GIF that a reviewer can see on a phone. Say what to watch for and link the tested commit and checks. Link the PR evidence from the issue. For a standalone report, post it on the issue itself.

| Change | What to show |
| --- | --- |
| Guide or diagram | A screenshot of the rendered section at a readable width |
| UI or tracking behavior | A before/after image or a short clip showing the interaction or track IDs over time |
| Replay, tests or other nonvisual work | A terminal screenshot or plot showing the input and actual output, such as decoded frame indices and timestamps |

1. **Run the checks.** Follow the [project checks](#project-checks) for the change. Inspect the output even when CI is green.
2. **Capture the result.** Use real output from the tested revision. Label synthetic inputs. Keep household footage, private paths, credentials and identifying details out of public uploads.
3. **Post the evidence.** Attach the media on GitHub or link the viewable image or clip from the run. Include the commit, input, command, expected and observed results, and any checks still pending.
4. **Verify the link.** Open it as a reviewer would. Refresh evidence after revisions. If capture or upload fails, describe the blocker and leave the work open.

Synthetic results cannot establish camera accuracy, uptime or hardware fitness. Leave those checks pending until measured.

### Video review media

- Keep small public or synthetic test inputs and saved predictions under `tests/video/fixtures/<component>/`. Use Git LFS for clips. Document the source and transformations.
- Keep curated references in `docs/assets/<component>/`. Generate run outputs in ignored `build/`. For an intentional rendering change, inspect the [new loop](README.md#review-a-video-change) and explain any reference replacement in the PR. Never update the reference automatically.
- The video workflow verifies the reference GIF and updates one comment on same-repository PRs. For forks or changes the loop doesn't demonstrate, add specific inline proof yourself. Distinguish replay from fresh inference.
- Publish only the review GIF, comparison PNG and sample prediction log for 30 days. Keep full annotated video local unless the owner requests a specific deliverable. Never upload private footage, labels or weights.

## Finish or hand back

For `agent-ready` or any unmet condition, post the result, what remains and the next action for the owner. Leave the PR and issue open.

### Before an agent finishes

- **Authority** — recheck the owner's `agent-finish` handoff and the entire diff against the approved scope. Use the rules on the base branch. A PR cannot grant itself permission.
- **Proof** — every acceptance criterion passed and the [visual evidence](#show-the-result) opens for the exact revision tested.
- **Checks** — confirm **PR Quality Gate**, all required checks and task-specific checks passed on the current revision. Report any other failure. Escalate a failed check unless the owner has already confirmed it is unrelated and optional.
- **Review** — the PR is open, out of draft and targets `main` in this repository. Check for conflicts, unresolved threads, requested changes and missing approvals. Any of these blocks merging.
- **Revisions** — if the head changes, review the diff and refresh checks and proof before proceeding.

### Close the right item

1. **Link the task.** Use `Closes #N` in the PR description only for the one issue fully delivered by merging. Use `Refs #N` for parents and partial work. Check existing links and closing keywords for unintended closures. A PR can stand alone.
2. **Merge the tested revision.** Require GitHub to match the tested head SHA. Never bypass protections or close an unmerged PR as completed.
3. **Confirm the outcome.** Verify the merge into `main` and closure of the linked task, if any. Report the merge and proof links. If closure failed, report it without claiming success.

**Standalone issue** — if the entire deliverable is a verified report with no repository change, post the result and proof on that issue, then close it as completed. Never use this route to skip a PR, close an epic or sign off on a physical trial.
