# Activity data

The indoor camera will save **one set of JPEGs and one JSON record per burst**. The record can describe an empty feeder. Counting visits requires further observations.

| Term | How to read it |
| --- | --- |
| **Saved event** | One completed photo burst, identified by `event_id` |
| **Motion event** | A group of nearby motion hits in the optional [desktop replay](#optional-desktop-replay) |
| **Visit** | Continuous feeder occupancy, inferred later from images |

## Proposed on-device record

- Write `events/<device_id>/<event_id>/event.json` alongside the JPEGs.
- Keep event IDs unique across boots, even when the clock is unset.
- List photos in capture order using relative filenames within the event directory.

### Synthetic example of a completed event

A timer triggered this burst. No motion detector ran, so the detector and motion timestamps are `null`. The example uses the first usable photo for the preview. It requires no image ranking model.

```json
{
  "schema_version": 1,
  "device_id": "window-01",
  "event_id": "boot17-0042",
  "boot_id": "boot17",
  "first_hit_ms": null,
  "last_hit_ms": null,
  "start_utc": null,
  "clock_status": "unsynced",
  "trigger": "timer",
  "detector": null,
  "config_version": "window-v1",
  "firmware_version": "prototype-1",
  "photos": ["0001.jpg", "0002.jpg"],
  "best_photo": "0001.jpg",
  "model_version": null,
  "prediction": null,
  "review": null
}
```

### Validate the record

- **Time.** Use UTC with a `Z` suffix when synchronized. Otherwise leave `start_utc` null. Use the boot and event IDs to distinguish unsynchronized bursts.
- **Motion.** Populate `first_hit_ms` and `last_hit_ms` only for observed motion hits. Never substitute wake or photo times.
- **Photos.** Require at least one valid image. Check that `best_photo` appears in `photos`. Derive the image count from that list.
- **Configuration.** Keep a copy of the settings for each recorded version.
- **Schema.** Keep version 1 readable as fields evolve. Flag unsupported major versions and leave their files intact.

## Events and visits

**Several bursts can belong to one visit.** A motionless bird can appear in several bursts without generating a single motion hit.

The same distinction applies to motion replay. In the [worked example](#worked-example), the gap from 3,200 to 6,200 ms closes the first event. The hit log alone cannot tell us whether the feeder emptied.

- If images show a bird stayed through the gap, both events belong to the same visit.
- If images confirm an empty feeder followed by a new arrival, a new visit begins.
- If only hit times are available, report the event count and leave the visit count unknown.

### Tracking identifiers

The [tracking design](ARCHITECTURE.md#user-content-visit-track-and-bird-ids) adds identifiers in stages. The proposed version 1 record has no tracking fields.

| Identifier | What it links | Availability |
| --- | --- | --- |
| `event_id` | One saved burst and its photos | Version 1 event record |
| `visit_id` | Activity during one continuous period of occupancy | First tracking milestone |
| `track_id` | Sightings along one bird’s path within a visit | Later tracking milestone |
| `bird_id` | Tracks attributed to the same individual across visits | Future research, optional |

- A track’s first and last sightings can differ from the burst boundaries and any motion timestamps.
- The example record has no frame timestamps. Measure elapsed time from timed observations when adding tracking. Leave gaps and durations unknown if the timestamps are missing.
- Treat missing tracking IDs as unknown. Never substitute `event_id` for `visit_id` or count distinct tracks as unique birds.

## Optional desktop replay

The [replay tool](tools/replay.py) reads a log of motion hits and groups them into time intervals. It runs on a computer and has no role in triggering or saving camera bursts.

### Timing input

- Supply one JSON object per recording, covering **one device and one boot**.
- Start a new recording after each reset.
- Use **elapsed milliseconds** throughout. Never use frame numbers or wall time.

| Field | Meaning | Required value |
| --- | --- | --- |
| `hits_ms` | Times when frames passed the motion threshold | List of strictly increasing, nonnegative integers |
| `confirm_ms` | Maximum gap between the first two hits | Positive integer |
| `quiet_ms` | Time without another hit before an event closes | Positive integer |

### How replay groups motion hits

The next hit or the end of the input advances replay time. The confirmation and quiet windows apply only to this log.

| State | Rule |
| --- | --- |
| First hit | Keep it as a candidate. |
| Waiting for confirmation | A second hit at or before the confirmation deadline starts a motion interval at the first hit. A later hit replaces the candidate. |
| Active interval | A hit before the quiet deadline extends the interval and resets that deadline. |
| Quiet deadline reached | Close at the last hit. A hit at or after the deadline becomes a new candidate. |
| End of input | Return confirmed intervals and discard any isolated hit. |

### Worked example

The [synthetic recording](tests/fixtures/activity.json) uses a **500 ms** confirmation window and a **3,000 ms** quiet interval.

- **0 ms** — the first hit expires before another arrives.
- **1,000 and 1,300 ms** — two hits 300 ms apart confirm the first event.
- **3,200 ms** — another hit extends the same event.
- **6,200 ms** — the full quiet interval has elapsed. The first event ends at 3,200 ms. This hit starts a new candidate.
- **6,500 ms** — the second event is confirmed.
- **11,000 ms** — replay discards this isolated hit.

**Replay output** — two motion intervals, **1,000–3,200 ms** and **6,200–6,500 ms**, including both endpoints. These times tell us nothing about how many bursts the camera saved.

## Later review and identification

Keep [presence inference](ARCHITECTURE.md#user-content-open-part-3) and [species review](ARCHITECTURE.md#user-content-species-identification) separate. Both happen after capture and leave the version 1 burst record unchanged.

- **Source** — identify the device, event and photo filename. If a frame contains several birds, identify the crop for each prediction or leave the species unresolved.
- **Prediction** — record the task, model role and version, crop and preprocessing settings, raw score, decision rule, result and reason for review. Keep outputs from different versions separate so the same photo can be scored again.
- **Owner review** — record each confirmation, correction or withdrawal as a revision. Use the latest decision in the next dataset. Keep the original prediction for comparison.

### Teacher predictions

Store [desktop suggestions](ARCHITECTURE.md#user-content-desktop-teachers-and-student-models) on the development computer. Link each suggestion to the source image and keep it separate from the owner's decision. Leave the camera's original record intact.

| Stage | What to keep |
| --- | --- |
| Detection | RT-DETR revision, feeder region, original image coordinates for each box, scores and filter settings. Distinguish zero boxes from a failed run. |
| Correction | Link each accepted, removed or redrawn box to the original suggestion. Give a manually added box its own crop ID. |
| Species | Crop ID, BioCLIP 2 revision, exact species list, prompt and scores. Allow corrections outside the top three or an unknown result. |
| Training | Label source, review revision and whether the student used teacher scores for this example. |

- **For [distillation](ARCHITECTURE.md#user-content-when-to-try-knowledge-distillation)**, keep the full score vector, class order, temperature and loss weights. Skip the teacher signal if the correct species is missing from the list or the classes cannot be aligned.
- **For the noncommercial comparison**, keep BirdClass-NA results separate. Exclude its weights, labels and scores from student training and deployment. Compare both classifiers on the same crops, with species names aligned. Record which species each model can cover.

### Presence labels

| What the owner sees | Presence training | Species training |
| --- | --- | --- |
| Bird visible, species known | Positive | Use the reviewed species for that bird. |
| Bird visible, species unknown | Positive | Leave the species unresolved. |
| Clear view with no bird, including a squirrel alone | Negative | Exclude. |
| Glare or obstruction prevents a decision | Keep for uncertainty checks. | Exclude. |

Record a missing frame as a capture failure. A detector returning zero boxes cannot establish an empty feeder. Keep missing files and unreviewed predictions out of the human-labeled set.

### Species labels

| Current status | Use for species training |
| --- | --- |
| Awaiting owner review | Exclude until confirmed or corrected. |
| High-confidence model candidate | Reserve for a separate experiment after spot checks. Keep the label source visible. |
| Owner-confirmed or corrected species | Eligible for human-labeled training unless held out. Remove any duplicate model candidate. |
| Unknown species, no bird or withdrawn label | Exclude from species training. Keep any valid presence observation. |

## Optional training export

The same read-only export supports presence learning first and species learning later.

### What to copy

- When export is enabled, pull metadata and label changes daily.
- Copy selected views, review revisions and model candidates. Include errors, unusual sightings and a random sample of ordinary bursts **including predicted empties**. A gallery of detected birds alone would hide misses.
- Record the sampling rule and which images were retrieved.
- Mark each missing image explicitly and exclude it from training.

### How to split and protect the data

- Keep each burst, its crops and adjacent bursts together. Once visits are available, keep the entire visit in one split. Remove near-duplicates across splits.
- Mix earlier and recent conditions in training so new observations do not crowd out prior examples. Keep a separate validation split for choosing decision thresholds.
- Compare versions on the same recordings from held-out days and, when available, other sites. Label evaluation examples before revealing model suggestions. Include recent conditions and older cases such as backlit birds. Keep this release set separate from the error samples selected for training.
- Refresh the release set as new days are reviewed. Reserve a separate final test set for independent evaluation. Keep the final test set out of spot checks, threshold selection and training.
- For each training run, record the examples, label sources and review revisions used. Count a corrected photo once under its updated label.
- Keep raw household images, pairing information and device logs outside Git. Use synthetic fixtures for review.

## Model release record

For each [promotion decision](ARCHITECTURE.md#user-content-model-promotion), keep enough evidence to reproduce the comparison and restore the previous version. Store this history alongside the training runs, outside the camera's burst records.

| Record | What to keep |
| --- | --- |
| Models | Task, active and candidate versions, artifact digests, input format, preprocessing and decision thresholds |
| Run | Code revision, data and label versions, split membership, training settings and target hardware |
| Comparison | Limits set before testing, sample counts, missed birds, false alarms, unclear results, errors by condition, latency, memory and capture failures for both versions |
| Decision | Checks passed, failed or incomplete. Record the owner's decision, time and reason against the exact versions compared. |
| Installation | Target device, package actually loaded, activation result and time, last working version and any later rollback |

**Approval and activation are separate events.** Until the owner approves the comparison and the package loads successfully, the previous model stays active. A rollback needs its own comparison and approval.

Retain rejected comparisons and link later corrections to the version that made the prediction. This lets the next training run target a known failure.
