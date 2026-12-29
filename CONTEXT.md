# Birds of Play · Project handoff

**29 December 2026 · Stage 1 · Detect and log.** We chose [standalone MediaMTX](PLAN.md#camera-recording) for camera recording and playback. The repository currently processes video files offline. Camera integration is planned. Tracking awaits [detection review #29](https://github.com/louisbove84/birds_of_play/issues/29).

## Start a new session

Read [AGENTS.md](AGENTS.md), the [plan](PLAN.md#build-first), [architecture](ARCHITECTURE.md#detection-review) and [data guide](DATA.md#detection-records). Check the current branch, [open PRs](https://github.com/louisbove84/birds_of_play/pulls) and #29 before choosing work. No previous chat or memory service is needed.

## What we want to learn

Which subjects return, what do they normally do, and what changed? The first use case covers [vehicles, people and dogs](https://github.com/louisbove84/birds_of_play/pull/41). Keep the pipeline general enough for other subjects.

The [offline baseline](README.md#detect-and-replay) runs YOLOX-S and redraws boxes from the saved log. Birds of Play will use those same observations for its own tracker, recognition and behavioral learning. Keep user preferences separate from learned behavior. Preserve earlier interpretations so reviewers can correct or roll back a match.

**Engineering goal.** Demonstrate a useful workflow end to end. For example, a future assistant answering “What changed overnight?” should cite observations, flag coverage gaps and let a reviewer challenge the result. Evaluate answers against reviewed examples before investing in more infrastructure.

## What the OpenNVR test established

- [Early component tests](https://github.com/louisbove84/birds_of_play/blob/82d5662451f4641359cd760c9bd098d1924a7538/CONTEXT.md#what-the-opennvr-test-established) showed that track IDs can repeat across sessions. Keep temporary IDs scoped to their camera and session.
- [Public footage](https://github.com/louisbove84/birds_of_play/issues/47#issuecomment-8160926505) showed that OpenNVR’s live events already contain tracks and can carry forward older boxes. Removing the IDs cannot recover every original detection. Our [camera input design](ARCHITECTURE.md#how-camera-recordings-enter-the-pipeline) keeps detection in Birds of Play.
- In the [paired recorder trial](https://github.com/louisbove84/birds_of_play/issues/47#issuecomment-8161253208), both recorders preserved all 300 synthetic frames. Standalone MediaMTX used less memory and CPU. A deliberate 50 ms offset selected the next frame on both systems. Keep the frame index and media timestamp together.
- [#47](https://github.com/louisbove84/birds_of_play/issues/47) remains open. A short simulated run cannot establish real-camera reliability, detection accuracy or training readiness.

## Next review

The [first Docker delivery](https://github.com/louisbove84/birds_of_play/actions/runs/52601405778) published a Linux x86-64 image and matching wheel. The PR preview shows saved predictions. [Fresh inference](README.md#ml-inspection-and-video-wheel) checks repeatability separately. See [#55](https://github.com/louisbove84/birds_of_play/issues/55) for [quality gate](README.md#what-ci-delivers) enforcement. Deployment remains undecided.

For [#29](https://github.com/louisbove84/birds_of_play/issues/29), agree on the classes and scoring rules, then independently label a fresh sample before viewing predictions. Include empty scenes, stationary subjects and overlapping objects. Compare the saved log and overlay with the original frames. The owner decides whether to improve detection or start [our tracker in #30](https://github.com/louisbove84/birds_of_play/issues/30).
