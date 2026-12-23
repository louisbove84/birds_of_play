---
name: benchmark-evaluate
description: Compare Birds of Play revisions on the same replay input or camera protocol. Use to quantify differences in event timing, detection quality or device performance.
---

# Compare revisions

1. Identify the baseline, candidate, issue criteria and input ID. Record the settings and, for camera tests, the device, lighting and observation time.
2. Run the issue's procedure on both revisions under matching conditions. If the baseline or equipment is unavailable, report any standalone results and mark the comparison pending.
3. Report each metric with its units, sample count, baseline, candidate and difference. Include failures, unexplained regressions and limitations. Keep observations in the issue.

Keep the inputs, thresholds and checks fixed unless one is the variable under test. Never adjust them just to make a comparison pass.

For a standalone report, [post a screenshot or plot](../../../AGENTS.md#show-the-result) of the actual results on the issue. Follow the [closure rules](../../../AGENTS.md#finish-or-hand-back). Hardware trials stay with the owner.

## Pick the evidence

- **Synthetic hits** — run the [replay commands](../../../README.md#try-the-activity-example) on the same hit log. Compare exact first and last hit times with the [worked example](../../../DATA.md#worked-example) when using the supplied fixture.
- **Timer bursts** — check that each completed record reopens with its JPEGs. Compare empty bursts, repeated views, missed arrivals, failed writes and bytes per burst. Count a visit as photographed only if a frame shows the bird.
- **Recorded frames** — use an independent reference recording or timed observer log. Replay frames in timestamp order with the same feeder region and settings. For optional motion grouping, compare hit times before comparing grouped events.

## Score observed visits

Use this comparison only when a tracker produces visit intervals. Several timer bursts can show the same visit.

1. Mark presence intervals independently. Include stationary birds, pairs, returns and possible false triggers such as glare, squirrels and moving branches.
2. Match each reference interval to the earliest unused overlapping predicted visit in chronological order. Use each interval and prediction once at most.
3. Count unmatched visits as misses. Flag merged visits. Separate split or duplicate detections from false activations. Recall is undefined with no reference visits.
4. Report observation hours, visit count, misses, usable photos and false triggers per hour. Retain failure cases for replay. Measure a baseline before proposing targets.

## Score returning individuals

- Use the same [verified references and test visits](../../../DATA.md#how-to-split-and-protect-the-data) for both encoders. Build each gallery with its own encoder. Lock thresholds on validation data.
- Score once per track. For enrolled individuals report correct links, wrong links and unknowns. For unseen animals report false matches over all unseen tracks. Include counts and mark missing denominators as undefined.
- Report identity switches and broken tracks separately. Without independent IDs, report candidate examples only. Never infer identity accuracy from occupancy or species.

## Hardware checks by feature

Use only the checks that apply to the issue.

- **Capture** — test interrupted saves, restarts, network loss, a full card, invalid settings and an unset clock. Confirm that earlier completed records remain readable.
- **Local review** — check the unsynchronized view. Measure dropped frames, capture latency and minimum free memory during viewing.
- **Training export** — retry a failed transfer and verify that label corrections survive.
- **Outdoor operation** — measure sleep and wake current, time to first usable photo and energy per event. Account for missed short visits, false wakes and viewing sessions.
