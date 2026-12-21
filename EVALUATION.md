# Camera evaluation

**Current evidence** · The timing fixture is synthetic. No sensor, field accuracy, battery life or uptime results are available yet.

## First five hours

Use a stationary USB-powered camera indoors. Test the candidate board with its actual lens through the intended pane. Use a bird-sized printed target with fine markings on the feeder plane if no bird arrives. Mark proxy images as such. Never entice or disturb nesting birds.

| Minutes | Work | Record |
| ---: | --- | --- |
| 60 | Identify board and sensor, power on and check focus | Part numbers, settings, cost and a baseline JPEG |
| 45 | Save a repeated series to the intended storage | Attempts, valid files and write failures |
| 60 | Compare the same target with and without glass where feasible | Markings visible, reflections, crop dimensions and representative failures |
| 45 | Vary distance, angle, room lighting and shade | Which change helps, with comparable images |
| 45 | Measure capture through file close for each attempt | Sample size, median and worst latency, minimum free memory and resets |
| 45 | Review the photographs and summarize evidence | Keep, adjust and repeat, or replace the candidate |

Repeat under another light condition if the five-hour session lacks variation. Keep photographs private. Defer the model, database, web app, printed case, battery and solar work.

**Decision rule** · Advance when the intended view repeatedly resolves the chosen markings, files reopen, and timing, memory and parts cost support the planned trial. If a setup change might fix glare, repeat that comparison. Replace the board only if a documented limitation remains. Report missing evidence as pending.

## Run record

Copy this table into the test issue. Include failures as well as successful samples.

| Field | Observation |
| --- | --- |
| Date, revision, board, sensor, lens, power and cost | Pending |
| Distance, pane, lighting, target, resolution and configuration | Pending |
| Attempted, readable, usable and failed images | Pending |
| Capture-to-close median and maximum in ms, minimum free bytes | Pending |
| Sample IDs, limitations and repeat conditions | Pending |
| Decision, reason and next change | Pending |

## Repeatable replay

Run `python3 tools/replay.py tests/fixtures/activity.json`. Expect intervals of **1000–3200 ms** and **6200–6500 ms**. Run `python3 -m unittest discover -s tests -v` for the boundary cases. The [fixture format](DATA.md) also accepts positive hit times exported from a recording. Use the same input and settings for both revisions.

For image-level tests, save an independent reference recording or keep a timed observer log. Replay frames in timestamp order with a fixed feeder region and saved settings. Compare hit timestamps first, then grouped events. Timing-only tests cannot measure missed birds.

## Daylight and recovery checks

1. Observe a full daylight period and label presence intervals independently, including stationary birds, pairs, returns, squirrels, moving branches and glare.
2. Match each reference interval to at most one overlapping event and vice versa. Use chronological order, earliest available overlap first. Count unmatched visits as misses and separate duplicate or split detections from false activations. Flag merged visits. Report observation hours, sample counts, misses, usable photos and false triggers per hour. An empty reference set has undefined recall.
3. Disconnect Wi-Fi during a burst. Capture must continue. Restore connectivity and verify that records appear once.
4. Restart between image and manifest writes using a disposable test card. Previously completed events must remain readable. Incomplete events must stay out of the gallery.
5. Test a full card, invalid configuration and an unset clock. Check the warning, last working settings and unsynchronized event view. Exercise retention and retry a failed export without losing labels.
6. During viewing, measure dropped frames, capture latency and free memory. Before outdoor use, measure sleep and wake current, time to first usable image and energy per event, including false wakes and viewing sessions.

Compare equivalent runs before setting release thresholds. Retain failures for later replay. Mark anything requiring unavailable hardware as untested.
