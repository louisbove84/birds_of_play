# Activity data

## Timing input

- Supply one JSON object per recording, covering **one device and one boot**.
- Start a new recording after each reset.
- Use **elapsed milliseconds** throughout. Never use frame numbers or wall time.

| Field | Meaning | Required value |
| --- | --- | --- |
| `hits_ms` | Times when frames passed the motion threshold | List of strictly increasing, nonnegative integers |
| `confirm_ms` | Maximum gap between the first two hits | Positive integer |
| `quiet_ms` | Time without another hit before an event closes | Positive integer |

### Worked example

The [synthetic recording](tests/fixtures/activity.json) uses a **500 ms** confirmation window and a **3,000 ms** quiet interval.

- **0 ms** — the first hit expires before another arrives.
- **1,000 and 1,300 ms** — two hits 300 ms apart confirm the first event.
- **3,200 ms** — another hit extends the same event.
- **6,200 ms** — the full quiet interval has elapsed. The first event ends at 3,200 ms. This hit starts a new candidate.
- **6,500 ms** — the second event is confirmed.
- **11,000 ms** — replay discards this isolated hit.

The [grouping rules](ARCHITECTURE.md#event-management) yield **1,000–3,200 ms** and **6,200–6,500 ms**, including both endpoints. Replay returns only times, with no photos or species labels.

## Events and visits

**Two motion events can belong to one feeder visit.** In the [worked example](#worked-example), the gap from 3,200 to 6,200 ms closes the first event. The hit log alone cannot tell us whether the feeder emptied.

- If images show a bird stayed through the gap, both events belong to the same visit.
- If images confirm an empty feeder followed by a new arrival, a new visit begins.
- If only hit times are available, report the event count and leave the visit count unknown.

### Tracking identifiers

The [tracking design](ARCHITECTURE.md#visit-track-and-bird-ids) adds identifiers in stages. The version 1 event record below remains unchanged.

| Identifier | What it links | Availability |
| --- | --- | --- |
| `event_id` | One motion event and its saved photos | Version 1 event record |
| `visit_id` | Activity during one continuous period of occupancy | First tracking milestone |
| `track_id` | Sightings along one bird’s path within a visit | Later tracking milestone |
| `bird_id` | Tracks attributed to the same individual across visits | Future research, optional |

- Keep `first_hit_ms` and `last_hit_ms` tied to motion. A track’s first and last sightings can differ from these times.
- Treat missing tracking IDs as unknown. Never substitute `event_id` for `visit_id` or count distinct tracks as unique birds.

## Proposed on-device record

- Write `events/<device_id>/<event_id>/event.json` alongside the JPEGs.
- Keep event IDs unique across boots, even when the clock is unset.
- Use relative filenames within the event directory.

### Synthetic example of a completed event

```json
{
  "schema_version": 1,
  "device_id": "window-01",
  "event_id": "boot17-0042",
  "boot_id": "boot17",
  "first_hit_ms": 12000,
  "last_hit_ms": 14600,
  "start_utc": null,
  "clock_status": "unsynced",
  "trigger": "timer",
  "detector": "frame_difference",
  "config_version": "window-v1",
  "firmware_version": "prototype-1",
  "photos": ["0001.jpg", "0002.jpg"],
  "best_photo": "0002.jpg",
  "model_version": null,
  "prediction": null,
  "review": null
}
```

### Validate the record

- **Time.** Use UTC with a `Z` suffix when synchronized. Otherwise leave `start_utc` null. Derive elapsed time from monotonic hits even if the clock changes.
- **Photos.** Require at least one valid image. Check that `best_photo` appears in `photos`. Derive the image count from that list.
- **Configuration.** Keep a copy of the settings for each recorded version.
- **Schema.** Keep version 1 readable as fields evolve. Flag unsupported major versions and leave their files intact.

### Later review and identification

- Preserve the original model version, prediction and score.
- Save owner edits as revisions keyed by device and event.
- Distinguish unreviewed, bird present, non-bird and uncertain. A species label is optional.

## Optional training export

This section applies when species identification is introduced.

### What to copy

- When export is enabled, pull metadata and label changes daily.
- Promptly copy photos from corrected, uncertain, novel and false-trigger events. Include a random sample of ordinary events.
- Record the sampling rule and which images were retrieved.
- Mark each missing image explicitly and exclude it from training.

### How to split and protect the data

- Keep all images from the same event and adjacent bursts in one split.
- Hold out whole days and, when available, other sites.
- Keep raw household images, pairing information and device logs outside Git. Use synthetic fixtures for review.
