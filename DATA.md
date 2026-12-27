# Observation data

Start with recorded video and frame-level predictions. Keep the original recording, model output and [reviewed labels](#detection-labels) separate so a correction never erases what the detector saw.

## Detection records

For the [first review](ARCHITECTURE.md#detection-review), the proposed log has one record per frame. Each run links to the detector version, class list, thresholds and preprocessing settings. Each sequence links to the source recording.

**Synthetic example** — Two objects of the same class appear in one frame. Each has its own box. Neither needs a track ID.

```json
{
  "run_id": "run-01",
  "source_id": "camera-01",
  "sequence_id": "clip-01",
  "frame_index": 12,
  "timestamp_ms": 400,
  "width": 640,
  "height": 360,
  "status": "ok",
  "detections": [
    {"class": "car", "confidence": 0.94, "box": [40, 90, 180, 210]},
    {"class": "car", "confidence": 0.82, "box": [310, 80, 500, 230]}
  ]
}
```

- **Frame** — Count from zero in presentation order. Use elapsed media time when available. Leave it null when unknown.
- **Box** — Undo resizing and padding. Store `[left, top, right, bottom]` in original pixels from the top left, excluding the right and bottom edges.
- **Result** — With `status: "ok"`, an empty list means no boxes were selected. Only review can confirm an empty scene. For a missing or unusable frame or failed inference, record `status: "gap"`, a reason and `detections: null`.

For a real run, pick a log entry, open its source frame and redraw the saved boxes, classes and scores. They should match the overlay. Check accuracy separately against independent labels.

## Offline tracking observations

After the detection review, the tracker can read the saved frame records. The [first tracking test](ARCHITECTURE.md#first-offline-tracking-test) also uses the synthetic sequence below to isolate tracking errors.

Supply ordered frames with a source, sequence, frame index, optional timestamp and observation status. A usable frame contains zero or more selected bounding boxes in source coordinates. A missing frame supplies no evidence of presence or absence.

| Step | Synthetic input | Expected interpretation |
| --- | --- | --- |
| 1 | Two separated boxes | Start two tracks. |
| 2 | One box moves and the other stays in place | Continue both tracks. |
| 3 | The moving subject exits | Keep the stationary subject visible. |
| 4 | Frame unavailable | Record a gap. Do not infer vacancy. |
| 5 | Clear frames with no boxes | Close the optional visit once the configured vacancy rule is met. |

For this example, both subjects start inside the same region. Compare the resumed run with the uninterrupted run using the same source, sequence, settings and frame order. Keep expected identities in the test assertions, outside the tracker input.

See [tracking identifiers](#tracking-identifiers) for how later stages associate observations across frames and visits.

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

**Several bursts can belong to one visit.** A stationary subject can appear in several bursts without generating a single motion hit.

The same distinction applies to motion replay. In the [worked example](#worked-example), the gap from 3,200 to 6,200 ms closes the first event. The hit log alone cannot tell us whether the region emptied.

- If images show a subject stayed through the gap, both events belong to the same visit.
- If images confirm an empty region followed by a new arrival, a new visit begins.
- If only hit times are available, report the event count and leave the visit count unknown.

### Tracking identifiers

The [tracking design](ARCHITECTURE.md#user-content-open-part-4) keeps later observations separate from the version 1 burst record.

| Identifier | What it links | Example |
| --- | --- | --- |
| `event_id` | One saved burst and its photos | E1 and E2 are two bursts. |
| `visit_id` | Continuous occupancy of a region | Both bursts can belong to V1. |
| `track_id` | One continuous path in a sequence | T1 and T2 overlap in V1. |
| `profile_id` | A persistent grouping inferred from tracks | T1 and T3 can share P7 without enrollment. |
| `subject_id` | A verified individual across tracks | T1 and T3 in different visits can both link to A7. |

- Store first and last sightings from timed observations. The version 1 example lacks frame timestamps. Leave unmeasured gaps and durations unknown.
- A new arrival after confirmed vacancy starts a new visit when occupancy tracking is enabled. A lost path can start a new track within an open visit. Neither establishes a new subject.
- The timer record does not require an identity field. A track needs no visit, profile or verified subject ID.
- Leave an unresolved `subject_id` null. Count visits, tracks and verified individuals separately.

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

**Keep the original burst intact.** Save derived observations separately. Inferred links contribute to a profile’s behavioral history. Keep them distinguishable from independently verified evidence. Reconciliation must never overwrite source observations.

### Interpretation revisions

Keep a stable ID for each published interpretation and record its parent revision, observation cutoff, source observation IDs, review decisions, model versions and matching rules. Preserve the profile links and behavior summaries for that revision. Store ambiguous proposals separately from accepted links.

Record activation and rollback as history entries with the previous and selected revision IDs, time and reason. A later review creates a new decision without editing earlier evidence. A restored revision must reproduce its original profile memberships and summaries without rerunning inference.

### Behavior findings

For each finding, retain the interpretation revision, source tracks and observation window, coverage gaps, measured values and units. Identify whether the finding came from automatic discovery or a user rule. Preserve the baseline and comparison period or the rule definition and version so a reviewer can reconstruct the result. Distinguish insufficient evidence from a rule that did not match.

Keep a stable finding ID across revisions.

### Teacher predictions

| Record | What to keep |
| --- | --- |
| Frame and box | Device, event, photo, crop ID, source coordinates, region, class, score and detector revision. Distinguish zero detections from failed inference. |
| Track | Visit, track ID, timed sightings, source boxes and selected crops. Flag breaks or suspected switches. |
| Embedding | Crop ID, global vector, encoder revision and preprocessing version. For patch matching, retain grid dimensions, any mask and a pointer to the vectors or source crop. |
| Match proposal | Query track, gallery revision, shortlisted IDs, global and optional patch scores, final ranking, rule version and reason for fallback, review or abstention. |
| Profile history | Record each assignment, reconciliation or reversal with source track IDs, affected profile IDs, evidence, time, decision source and prior revision. Recompute summaries from active links. |
| Owner decision | Confirm, correct, enroll, withdraw or leave unknown. Preserve evidence, time and revision separately from the proposal. |
| Training | Label source, review revision and teacher signal used. Record matched boxes or crop pairs and loss settings for [distillation](ARCHITECTURE.md#user-content-when-to-try-knowledge-distillation). |

<a name="presence-labels"></a>

### Detection labels

Review the full frame. Box every visible target, including subjects outside the region of interest. Apply the region only when inferring occupancy.

| Evidence | Detector training | Individual recognition |
| --- | --- | --- |
| Two subjects, one verified individual | Keep both boxes. | Link only the verified track. |
| Confirmed clear frame with no target subjects | Use an empty box list. | No identity evidence. |
| Glare, incomplete boxes or unreviewed zero predictions | Hold for review. | Leave unresolved. |
| Missing image | Exclude as a capture failure. | Exclude. |

Keep original suggestions when a reviewer adds, removes or redraws boxes. Give new crops their own IDs and recheck links affected by a correction.

### Identity evidence

For [Re-ID](ARCHITECTURE.md#user-content-re-identification), distinguish a **known individual** with verified gallery references from a **possible match** in a new track.

- **Verified return** — independent evidence, such as a readable band, farm tag or trusted dataset ID, links two visits. Record the source. Hide visible identifiers from the model when testing appearance alone.
- **Training pairs** — a continuous track suggests two views show the same individual. Distinct subjects visible together supply different-individual examples. Check for duplicate boxes and track switches first.
- **Unknown** — weak scores, conflicting views, an unfamiliar appearance or a shared class never establish identity. Keep the original track and any valid boxes.

Start supervised training with verified pairs. Only owner-verified examples enter the evaluation reference gallery. The operational profile gallery can grow automatically. Version its membership. On correction or withdrawal, remove superseded links and affected references from active use. Preserve the audit trail and rebuild affected examples before the next run.

**Example** — T3’s nearest reference is A7. A clear match can update P7 automatically. Store A7 as a candidate with `subject_id = null` until verified. Confirmation links T3 to A7 without merging V2 into V1. Withdrawal removes the verified link and preserves V2 and T3.

<a name="species-labels"></a>

### Class labels

Store optional predictions per crop with the model version, class names and scores. Record corrections separately. Labels can guide review without excluding references or assigning IDs.

## Optional training export

The owner can enable a daily [read-only pull](ARCHITECTURE.md#user-content-open-part-5). A copied photo retains its review status.

### What to copy

- Copy selected examples, review changes and withdrawals. Include uncertain cases, confident matches and a random sample of ordinary bursts, including predicted empties.
- Record the sampling rule and retrieved IDs. Flag missing images. Keep household photos, embeddings, pairing data and logs outside Git.

### How to split and protect the data

1. **Group related views.** Keep a visit, its tracks, adjacent bursts and derived crops together. Remove near-duplicates across splits. Never split a burst at random.
2. **Separate training from evaluation.** Mix old and recent training conditions. Tune thresholds on validation data. Reserve held-out days for release checks and an untouched final test set. Label evaluation examples before revealing predictions.
3. **Test returns and newcomers.** For an open-set Re-ID test, hold evaluation individuals out of encoder training. Enroll some using a verified reference visit. Query them on different visits or days. Keep the remaining subjects entirely out of the gallery. Include similar-looking subjects of the same class.
4. **Record each run.** Freeze source IDs, labels, sampling and splits. Match encoder and preprocessing versions within each run. Keep pseudo-labels in a separate, spot-checked pool.

Score once per track, including fallbacks. Report how often the correct enrolled ID reaches the shortlist. [Patch matching](ARCHITECTURE.md#user-content-re-identification) can reorder that list but cannot recover an omitted ID.

Without verified identities, report examples and uncertainties. Leave individual recognition accuracy unmeasured.

## Model release record

For each [promotion decision](ARCHITECTURE.md#user-content-model-promotion), keep enough evidence to reproduce the comparison and restore the previous version. Store this history alongside the training runs, outside the camera's burst records.

| Record | What to keep |
| --- | --- |
| Models | Task, active and candidate versions, artifact digests, input format, preprocessing and decision thresholds |
| Run | Code, data and review revisions, split membership, training settings and target hardware |
| Re-ID gallery | Reference membership, encoder and preprocessing versions, search rules and gallery revision paired with each package |
| Comparison | Predefined limits, sample counts, box quality or correct, wrong and unknown decisions by enrollment status, condition, latency, memory and capture failures |
| Decision | Checks passed, failed or incomplete. Record the decision, time, reason and exact versions compared. Identify the approving owner or, if automatic deployment is enabled later, the authorized policy revision. |
| Installation | Target device, package actually loaded, activation result and time, last working version and any later rollback |

**Approval and activation are separate events.** Initially, the previous model stays active until the owner approves the comparison and the package loads successfully. A model rollback needs its own comparison and approval.

Retain rejected comparisons and link later corrections to the version that made the prediction. This lets the next training run target a known failure.
