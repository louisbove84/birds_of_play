# Birds of Play architecture

The [indoor MVP](PLAN.md#indoor-mvp) ends at local storage. The desktop replay implements event grouping. Camera behavior is still untested.

```mermaid
flowchart TD
    W["Timer or sensor wake"] --> C["Capture frame"]
    C --> D["Check feeder region"]
    D --> G["Group activity"]
    G --> B["Save burst and choose photo"]
    B --> S["Local event store"]
    S -.-> U["Later local review"]
    B -.-> M["Later species model"]
    M -.-> S
    U -.-> L["Owner corrections"]
    L -.-> S
    S -.-> T["Optional training export"]
```

## Wake, capture and detection

A **wake** schedules one frame. On its own, it counts as **zero events**.

### When to capture a frame

- **Indoor MVP** — sample on a timer. Compare consecutive frames in the configured feeder region to detect motion through the window.
- **Later outdoor solar unit** — prefer a passive infrared (PIR) motion sensor for wake. Use camera frame differencing as the fallback.

### How to capture the arrival

1. **Detect motion.** A frame that passes the configured motion threshold counts as one activity hit.
2. **Keep the first photo.** Hold it in memory while waiting for confirmation so the burst can include the arrival.
3. **Capture a short burst** when a second hit arrives within the [confirmation window](#event-management).
4. **Choose a sharp, well-exposed crop** of the feeder region.

Size the image buffer using measured free memory. Log image failures separately.

## Event management

Group hits from **one device and one boot** using a monotonic clock. The [example timings](DATA.md#worked-example) apply only to the synthetic recording. Calibrate motion sensitivity, confirmation and quiet times against observations at the window.

| State | Input | Action |
| --- | --- | --- |
| Idle | First hit | Remember its timestamp and enter candidate. |
| Candidate | Second hit within the confirmation window, inclusive | Open one event at the first hit. |
| Candidate | Confirmation window expires | Discard the candidate. The next hit starts a new candidate. |
| Active | Hit before the quiet interval has elapsed | Extend the same event and update its last hit. |
| Active | No new hit for the full quiet interval | Close at the last hit. Reconsider any hit at the deadline as a new candidate. |
| End of replay | Input ends | Flush a confirmed event and discard an isolated hit. |

### When events close

- **On the camera**, a timer closes the event even if no more frames arrive.
- **In replay**, the next hit or the end of the input advances time.

### What an event tells you

Event counts cannot tell you how many birds are present. Test all three cases.

- A bird that stays still can appear in several events.
- Two birds can share one event.
- A squirrel or a reflection can trigger an event.

Group hits independently of species predictions and human review.

## Storage and recovery

- Store each event’s JPEGs and one `event.json` manifest together on microSD.
- Show only [successfully stored events](DATA.md#proposed-on-device-record) in the gallery.

### Save and recover an event

1. Write photos to a staging directory.
2. Flush and close the image files. Publish the completed manifest last.
3. On boot, validate the manifest and every listed file before showing the event.
4. Quarantine incomplete events and report how many were found.

### When space runs low

- **By default**, stop saving new events and show a warning when free space reaches the reserve.
- **If rotation is enabled**, remove the oldest completed, unprotected events first.
- **Always** protect active writes from deletion. Pin owner-selected photos and pending training exports.

### When a component fails

- **Network outage.** Keep recording locally.
- **Camera or card initialization failure.** Retry with bounded backoff. If retries fail, show degraded status and the last successful save.
- **Stalls.** Use a watchdog.

### Configuration and diagnostics

- Version the feeder region, sampling interval, sensitivity, confirmation window, quiet interval, burst size and retention settings.
- Reject invalid settings and keep the last working configuration.
- Show free space, uptime, reset cause, frame drops, failed writes, clock state, firmware version and last capture locally.
- Keep secrets and photo contents out of logs.

## Serve and power

Local viewing and outdoor power management follow the capture MVP. The modes below describe the proposed viewing behavior.

- Show today's events, the last observation and photo details in the local interface.
- Give events with unsynchronized timestamps a separate view.
- Prioritize capture over live view.

| Mode | Viewing and sync | Capture |
| --- | --- | --- |
| Indoor USB | Local access while powered, on-demand preview | Scheduled frames |
| Outdoor battery | Short scheduled or manually started sessions | Wake, inspect, save, sleep |
| Outdoor solar | Extend sessions only when measured energy allows | Same sleep policy with battery monitoring |

A sleeping camera cannot answer web requests.

- Show the last sync time and next planned session on the paired client.
- Allow manual wake for maintenance.
- Test rollback before unattended firmware or model updates.

## Access and feedback

These controls apply to later local review and training features.

### Who can do what

- **Owner only** — approve local pairing, correct labels, change settings and authorize exports.
- **Authenticated users** — view photos and live video.
- **Training computer** — pull data only when the owner enables export. It cannot write labels or install models.

### Privacy and permissions

- Store owner corrections separately from predictions.
- Avoid public routes, shared default credentials and automatic uploads.

### Optional training export

The owner can enable a daily **read-only pull** for training. The camera accepts no inbound pushes from the development computer. Capture and review work without it.

1. While the camera is awake, copy the [selected data](DATA.md#optional-training-export), including new events and later label edits.
2. Verify the photos and save the copy to persistent storage.
3. Only then update the client's saved position in the change history (the change cursor).
4. After confirming the export, the owner can release pinned items.

If the client misses a window, retry without duplicating data.
