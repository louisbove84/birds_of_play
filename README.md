# Birds of Play

Birds of Play is a local-first computer vision project. The [first end-to-end demo](#offline-tracking-milestone) will track two subjects in one recorded clip and show where their paths break. Only the detector and settings should need to change for a new subject class.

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

## Offline tracking milestone

**One clip, one detector, one tracker.** Use saved frames from a short recording of two subjects of the same class. Pick a clip where one stops moving. Skip live capture and training.

| Step | What to demonstrate |
| --- | --- |
| 1. Test the tracker | Replay synthetic boxes from [#12](https://github.com/louisbove84/birds_of_play/issues/12) ([PR #24](https://github.com/louisbove84/birds_of_play/pull/24)). Flag ambiguous crossings and verify that restarting preserves paths and IDs without duplicate sightings ([#17](https://github.com/louisbove84/birds_of_play/issues/17), [#18](https://github.com/louisbove84/birds_of_play/issues/18)). |
| 2. Connect the frames | Keep the original frame order and coordinates. Trace any box back to its image. Distinguish a missing frame from a clear, empty one ([#19](https://github.com/louisbove84/birds_of_play/issues/19)). |
| 3. Measure on real footage | Run the same tracker twice on the same frames, first with hand-labeled boxes and then with one detector’s boxes. Separate detection misses from tracking errors ([#20](https://github.com/louisbove84/birds_of_play/issues/20)). |

### When to stop

Stop after a reviewer can reproduce the run and inspect both outputs.

- **One annotated clip** shows both paths and IDs, including the stationary subject. Mark breaks and uncertain matches. Share footage only with permission.
- **One comparison table** reports missed and false detections, ID switches, broken tracks, runtime and peak memory. Record the commands, input, model version, settings and hardware alongside it.

For a broken path, show the first failing frame. Record the cause as detection, tracking or unresolved. Review the baseline before tuning.

### Hand off the replay

Ask the reviewer what decision the clip needs to support. A useful starting question is “When did the stationary subject lose its track, and what should we check first?”

1. **Reproduce the result.** Give the reviewer the commands, code revision and approved inputs. See whether they can match the counts and locate the first difference without coaching.
2. **Trace the cause.** Check frame availability, then compare the reference and detector boxes before inspecting ID assignments. If the evidence is incomplete, leave the cause unresolved.
3. **Use the feedback.** Beside the comparison table, note time to first successful run and where the reviewer got stuck. For a blocker, record the smallest example, expected and actual results, and one fix the next reviewer could verify.

**Worked example with synthetic boxes.** Run [the offline replay](#try-offline-tracking). In a copy of the input, remove only the box `[174, 190, 282, 260]` at frame 7 and run it again. The stationary subject returns as ID 3 instead of ID 2 at frame 8. The first difference is the missing box at frame 7. This simulates a missed detection. No detector ran.

### What waits

After review, consider one follow-up at a time.

1. **Returning subjects** ([#21](https://github.com/louisbove84/birds_of_play/issues/21), [#22](https://github.com/louisbove84/birds_of_play/issues/22)). Compare DINOv2 and DINOv3 on verified returns and unseen subjects at a fixed false-match limit.
2. **Model updates** ([#15](https://github.com/louisbove84/birds_of_play/issues/15)). Use reviewed labels, compare against the baseline and demonstrate an owner-approved switch and rollback.
3. **Edge deployment**. Measure latency, memory and energy on a device. The [camera trial](https://github.com/louisbove84/birds_of_play/issues/6) stays independent.

**Scope rule.** If a task does not help produce or verify the clip and comparison, defer it. That includes behavior analysis, adaptive capture, resource scheduling, a product UI, custom hardware and new agent tooling.

## Project references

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

Read the [project instructions](AGENTS.md). Follow [#11](https://github.com/louisbove84/birds_of_play/issues/11) for tracking and [#13](https://github.com/louisbove84/birds_of_play/issues/13) for recorded frames and detection.

The owner selects the footage, approves dependencies and sets evaluation rules before measuring. Agents can implement and test one scoped issue at a time.

### Hand off work to an agent

Open the [task template](.github/ISSUE_TEMPLATE/agent-task.md) or use an existing PR. In Cursor or Codex, replace `N` with the issue or PR number and send one of these prompts.

- **I’ll review and merge** — “Take PR #N in `agent-ready` mode. Use its branch, address the requested changes, run the checks and post a screenshot or short video. Leave it open for me.”
- **The agent may finish** — “Take issue #N in `agent-finish` mode. Follow AGENTS.md. Post visual proof. Merge and verify closure only if the whole task qualifies. Otherwise tell me what needs my attention.”

Either prompt works for an issue or a PR. A handoff without a mode defaults to human review. The [eligibility guide](AGENTS.md#who-needs-to-be-involved) explains when the owner stays involved.

### Legacy demo

The [legacy web demo](https://birds-of-play.vercel.app/) shows results from an earlier desktop experiment.
