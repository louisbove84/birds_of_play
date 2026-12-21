---
name: benchmark-evaluate
description: Compare Birds of Play revisions against the same replay inputs or camera protocol and report changes in quality and resource use.
---

# Benchmark and evaluate

1. Read the issue's test procedure and acceptance criteria. Identify the baseline and candidate revisions.
2. Record the input ID, configuration, device, lighting and observation time where applicable. Keep household recordings private.
3. Run the documented checks against both revisions with the same data and settings. If a baseline or physical device is unavailable, label the comparison pending. Report the checks that did run.
4. Compare event boundaries, missed visits, false triggers and usable images. Report latency, minimum free memory and energy only where measured. Include sample counts, units and individual failures.
5. Summarize the command or procedure, baseline, candidate, difference and limitations. Separate synthetic timing results from field observations. Flag unexplained regressions for review. Never change a fixture, threshold or check merely to make the comparison pass.

## Comparing recordings

- Use the [replay commands](../../../README.md#try-the-activity-example) and the same hit log for both revisions. Synthetic hit times can verify grouping only.
- For camera results, use an independent recording or timed observer log. Replay frames in timestamp order with the same feeder region and settings. Compare hits before grouping.
- Mark presence intervals independently. Include stationary birds, pairs, returns and potential false triggers such as glare, squirrels and moving branches.
- Match each reference interval to the earliest unused overlapping event in chronological order. Each interval and event can be used once.
- Count unmatched visits as misses. Flag merged visits and separate split or duplicate detections from false activations. Recall is undefined with no reference visits.
- Report observation hours, sample counts, misses, usable photos and false triggers per hour. Keep failures for replay. Set targets only after measuring a baseline.

## Hardware checks by feature

Use the checks that apply to the issue. Keep observations and pass criteria in that issue.

- **Capture** — test interrupted saves, restarts, network loss, a full card, invalid settings and an unset clock. Confirm that earlier completed records remain readable.
- **Local review** — check the unsynchronized view and measure dropped frames, capture latency and free memory during viewing.
- **Training export** — retry a failed transfer and verify that label corrections survive.
- **Outdoor operation** — measure sleep and wake current, time to first usable photo and energy per event. Account for missed short visits, false wakes and viewing sessions.
