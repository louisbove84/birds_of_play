# Birds of Play

Birds of Play is a local-first computer vision project. The goal is to follow multiple subjects through a sequence of images. Changing the subject should require a different detector or configuration, while the tracking logic stays the same.

**Working today** — replay synthetic bounding boxes offline and follow two objects across frames. The separate [motion example](#try-the-activity-example) groups timestamps into intervals. Neither example runs a detector.

## Try offline tracking

Run from the repository root with Python 3.10 or later. No packages, camera or network access are needed.

```sh
python3 tools/track.py tests/fixtures/tracking.json
```

![Synthetic replay with two boxes moving in opposite directions. ID 2 stops while ID 1 exits.](docs/offline-tracking.gif)

The output contains 14 frames. ID 1 has 10 sightings and ID 2 has 11. Frame 11 is missing. Frames 12 and 13 are observed empty.

**Try interruption and recovery** using a fresh directory for the checkpoint.

```sh
work=$(mktemp -d)
python3 tools/track.py tests/fixtures/tracking.json --checkpoint "$work/state.json" --stop-after 5
python3 tools/track.py tests/fixtures/tracking.json --checkpoint "$work/state.json" > "$work/resumed.json"
python3 tools/track.py tests/fixtures/tracking.json > "$work/full.json"
cmp "$work/full.json" "$work/resumed.json"
```

A successful comparison prints nothing. This small replay follows only unambiguous overlaps between boxes. Real-world accuracy, occlusion recovery and recognition across recordings remain untested.

## Start here

- [Project plan](PLAN.md) — what to build first and what can wait.
- [Architecture](ARCHITECTURE.md#overview) — how observations become tracks, visits and profiles.
- [Data guide](DATA.md#offline-tracking-observations) — box format, track IDs and checkpoint behavior.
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
