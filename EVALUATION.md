# Camera evaluation

**Current evidence** — The timing fixture is synthetic. No measurements are available yet for sensor performance, field accuracy, battery life or uptime.

## First five hours

Can the camera repeatedly capture a usable photo through the intended window?

### Set up the test

- Fix the USB-powered camera in place indoors. Use the candidate board and its actual lens.
- If no bird arrives, place a bird-sized printed target with fine markings at the feeder distance. Label these images as proxies.
- Keep photographs private. Never entice or disturb nesting birds.
- Defer the model, database, web app, printed case, battery and solar work.

### Run the trial

| Minutes | Work | Record |
| ---: | --- | --- |
| 60 | Identify board and sensor, power on and check focus | Part numbers, settings, cost and a baseline JPEG |
| 45 | Save a repeated series to the intended storage | Attempts, valid files and write failures |
| 60 | Compare the same target with and without glass where feasible | Markings visible, reflections, crop dimensions and representative failures |
| 45 | Vary distance, angle, room lighting and shade | Which change helps, with comparable images |
| 45 | Measure capture through file close for each attempt | Sample size, median and worst latency, minimum free memory and resets |
| 45 | Review the photographs and summarize evidence | Keep, adjust and repeat, or replace the candidate |

If lighting barely changes during the session, repeat the test under different lighting.

### Decide what to do next

- **Keep the board** if the intended view repeatedly resolves the markings, files reopen and the timing, memory and parts cost support the planned trial.
- **Adjust the setup** if it could reduce glare, then repeat the same comparison.
- **Replace the board** only if a documented limitation remains.
- **Mark missing evidence as pending** and repeat the relevant test before advancing.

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

### Check the timing rules

Run both commands from the repository root.

```sh
python3 tools/replay.py tests/fixtures/activity.json
python3 -m unittest discover -s tests -v
```

- **Replay** should return **1000–3200 ms** and **6200–6500 ms**. See the [worked example](DATA.md#worked-example).
- **Unit tests** check boundary cases, including hits exactly at the confirmation and quiet deadlines.
- **To compare revisions**, use identical inputs and settings. You can also export positive hit times from a recording in the [fixture format](DATA.md#timing-input).

### Check the images

Timing alone cannot tell you how many birds the camera missed.

1. Save an independent reference recording or keep a timed observer log.
2. Replay frames in timestamp order with a fixed feeder region and saved settings.
3. Compare hit timestamps first, then grouped events.

## Daylight and recovery checks

### Count missed visits and false triggers

1. Observe a full daylight period. Independently mark when birds are present, including stationary birds, pairs and returns.
2. Note potential false triggers such as squirrels, moving branches and glare.
3. Walk through reference intervals in chronological order. Match each to the earliest available overlapping event. Use each interval and event at most once.
4. Count unmatched visits as misses. Flag merged visits and separate duplicate or split detections from false activations.

Report observation hours, sample counts, misses, usable photos and false triggers per hour. **Recall is undefined** if there are no reference visits.

### Test recovery

- **Wi-Fi loss.** Disconnect during a burst. Verify that capture continues and each record appears once after reconnection.
- **Restart.** On a disposable test card, restart between image and manifest writes. Verify that completed events remain readable and incomplete events stay out of the gallery.
- **Full card.** Check the storage warning and exercise the retention policy.
- **Invalid configuration.** Verify that the last working settings remain active.
- **Unset clock.** Check the separate view for unsynchronized events.
- **Failed export.** Retry and verify that labels survive.

### Measure performance

- **During viewing**, measure dropped frames, capture latency and free memory.
- **Before outdoor use**, measure sleep and wake current, time to the first usable image and energy per event. Include false wakes and viewing sessions in the energy budget.

Compare equivalent runs before setting release thresholds. Retain failures for later replay. Mark checks that require unavailable hardware as untested.
