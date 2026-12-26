# Birds of Play

Birds of Play is a local-first computer vision project. The goal is to follow multiple subjects through a sequence of images. Changing the subject should require a different detector or configuration, while the tracking logic stays the same.

**Working today** — the [Python example](#try-the-activity-example) groups synthetic motion hits into time intervals. It cannot infer how many subjects appeared or whether any returned.

**Next milestone** — [track two subjects offline](ARCHITECTURE.md#first-offline-tracking-test) from saved observations, then interrupt and resume the run. The paths and track IDs should match an uninterrupted run. This test needs no camera, trained model or network connection.

## Start here

- [Project plan](PLAN.md) — what to build first and what can wait.
- [Architecture](ARCHITECTURE.md#overview) — how observations become tracks, visits and profiles.
- [Data guide](DATA.md#offline-tracking-observations) — inputs and expected results for the proposed replay.
- [Indoor camera trial](PLAN.md#indoor-mvp) — a separate experiment for capture and storage.

## Try the activity example

The existing desktop replay tests [optional motion grouping](DATA.md#worked-example) without a camera. It reads hit times and produces intervals. It does not take or save photos.

Run these commands from the repository root with Python 3.10 or later. No extra packages are needed.

```sh
python3 tools/replay.py tests/fixtures/activity.json
python3 -m unittest discover -s tests -v
```

Expect two events, **1,000–3,200 ms** and **6,200–6,500 ms**. These are motion intervals. The input contains no images or subject locations.

## Contributing

Agents can [resume prior work](AGENTS.md#resume-work-with-optional-basic-memory) with optional local memory. The repository and linked issues are sufficient on their own.

Read the [project instructions](AGENTS.md). The [indoor MVP tracker](https://github.com/louisbove84/birds_of_play/issues/6) links the work and test results.

### Hand off work to an agent

Open the [task template](.github/ISSUE_TEMPLATE/agent-task.md) or use an existing PR. In Cursor or Codex, replace `N` with the issue or PR number and send one of these prompts.

- **I’ll review and merge** — “Take PR #N in `agent-ready` mode. Use its branch, address the requested changes, run the checks and post a screenshot or short video. Leave it open for me.”
- **The agent may finish** — “Take issue #N in `agent-finish` mode. Follow AGENTS.md. Post visual proof. Merge and verify closure only if the whole task qualifies. Otherwise tell me what needs my attention.”

Either prompt works for an issue or a PR. A handoff without a mode defaults to human review. The [eligibility guide](AGENTS.md#who-needs-to-be-involved) explains when the owner stays involved.

### Legacy demo

The [legacy web demo](https://birds-of-play.vercel.app/) shows results from an earlier desktop experiment.
