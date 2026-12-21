# Activity data

## Timing input

The desktop reference consumes a JSON object for one recording, one device and one boot. Supply strictly increasing, nonnegative integer `hits_ms` for positive detections, plus positive integer `confirm_ms` and `quiet_ms`. Use elapsed milliseconds, never frame numbers or wall time. Keep recordings separate across resets.

[The fixture](tests/fixtures/activity.json) uses a 500 ms confirmation window and a 3,000 ms quiet interval. The output is a list of inclusive first and last hit times. These intervals exercise the [grouping rules](ARCHITECTURE.md#event-management). They contain no photographs or species labels.

## Proposed on-device record

Write `events/<device_id>/<event_id>/event.json` alongside the JPEGs. Generate unique event IDs across boots even when the clock is unset. Use relative filenames within the same event directory. This is a synthetic example of a completed record.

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

- Use UTC with a `Z` suffix when synchronized. Otherwise leave UTC null. Derive elapsed time from monotonic hits even if the clock changes.
- Require one or more valid images. The best photo must be listed. Derive image count from the list. Keep a copy of the configuration for each recorded version.
- Preserve the original model version, prediction and score. Store later owner edits as revisions keyed by device and event. Distinguish unreviewed, bird present, non-bird and uncertain. Species is optional.
- Keep version 1 readable as fields evolve. Flag unsupported major versions and leave their files intact.

## Optional training export

Pull metadata and label changes daily when enabled. Copy images promptly for corrected, uncertain, novel and false-trigger examples, plus a random sample of ordinary events. Record the sampling rule and which images were retrieved. Mark a missing image explicitly and exclude it from training.

Keep images from the same event and adjacent bursts together in one split. Hold out whole days and, once available, other sites. Store raw household images, pairing information and device logs outside Git. Use synthetic fixtures for review.
