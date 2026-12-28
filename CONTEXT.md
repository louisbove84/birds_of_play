# Birds of Play · Project handoff

**28 December 2026 · Stage 1 · Detect and log.** The next decision is whether OpenNVR can supply reliable observations for learning behavior. We have tested individual components. We have not adopted a recorder or approved tracking.

## Start a new session

Read [AGENTS.md](AGENTS.md), the [plan](PLAN.md#build-first), [architecture](ARCHITECTURE.md#detection-review) and [data guide](DATA.md#detection-records). Check [open PRs](https://github.com/louisbove84/birds_of_play/pulls) and [detection review #29](https://github.com/louisbove84/birds_of_play/issues/29) against the current branch. These sources take precedence over this snapshot. No previous chat or memory service is needed.

## What we want to learn

Which subjects return, what do they normally do, and what changed? The first use case covers [vehicles, people and dogs](https://github.com/louisbove84/birds_of_play/pull/41). Keep the pipeline general enough for other subjects.

The [offline baseline](README.md#detect-and-replay) reads recorded video, runs YOLOX-S and redraws boxes from saved predictions. Keep it for independent comparison. Reuse camera infrastructure where it works. Add technology only when a measured need justifies it.

**Proposed split.** Let a recorder handle capture, storage, detection and short-lived tracks if it passes evaluation. Birds of Play would preserve evidence, link possible returns conservatively, learn routines and explain anomalies. Keep user preferences separate from learned behavior. Preserve earlier interpretations so reviewers can correct or roll back a match.

**Engineering goal.** Demonstrate a useful workflow end to end. For example, a future assistant answering “What changed overnight?” should cite observations, flag coverage gaps and let a reviewer challenge the result. Evaluate answers against reviewed examples before investing in more infrastructure.

## What the OpenNVR test established

Two offline runs used saved YOLOX-S predictions from the public [Ducks clip](https://commons.wikimedia.org/wiki/File:Ducks.ogv), OpenNVR [tracker](https://github.com/open-nvr/open-nvr/blob/b138dafd2d8a56797b54eed4f82ed7899c3a60a1/detect-pipeline/detect_pipeline/tracking.py) settings of 30 fps, an in-memory message callback and the SDK parser. Both runs agreed.

| Observation | Implication |
| --- | --- |
| 1,627 input frames produced 1,610 [messages](https://github.com/open-nvr/open-nvr/blob/b138dafd2d8a56797b54eed4f82ed7899c3a60a1/detect-pipeline/detect_pipeline/bus.py#L106-L126) by default and 1,627 with empty results enabled. | Silence alone cannot establish an empty scene. |
| 2,146 track entries had a fresh match. Another 471 carried an earlier box forward. | Separate carried boxes from detections. Review labels independently. |
| Two fresh trackers both assigned ID 1 in a synthetic test. | Scope IDs by camera and session. Verify [returns](DATA.md#identity-evidence) separately. |
| The [frame lookup helper](https://github.com/open-nvr/open-nvr/blob/b138dafd2d8a56797b54eed4f82ed7899c3a60a1/server/routers/recordings.py#L1286-L1333) matched 10/10 numbered frames at 5 fps. Adding 50 ms returned the next frame nine times and no image once. | Test alignment on a live recorder. The offset was deliberate. |

These measurements cover component behavior only. Live delivery, clock drift, detection accuracy and identity accuracy remain unmeasured.

## Proposed next experiment

Compare the same permitted recording through OpenNVR and the offline baseline. Independently label the evaluation frames **before** viewing predictions. Include empty scenes, stationary subjects and overlapping objects.

Check whether a reviewer can recover the exact source frame, box, model version and settings. Interrupt and restart the recorder. Measure lost or duplicate observations and verify that a reviewed training export can be rebuilt.

Recommend reuse only for the parts that preserve this evidence. Report gaps, a reproducible example and the smallest remedy in [#29](https://github.com/louisbove84/birds_of_play/issues/29). The owner decides whether to proceed to tracking.
