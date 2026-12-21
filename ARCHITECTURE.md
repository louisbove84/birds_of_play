# Birds of Play architecture

This is the target design for the [roadmap](PLAN.md). Only the desktop timing reference currently runs. Keep these responsibilities separable without introducing a service per stage.

```mermaid
flowchart TD
    W["Timer or sensor wake"] --> C["Capture frame"]
    C --> D["Check feeder region"]
    D --> G["Group activity"]
    G --> B["Save burst and choose photo"]
    B --> S["Local event store"]
    S --> U["Local review"]
    B -.-> M["Later species model"]
    M -.-> S
    U -.-> L["Owner corrections"]
    L -.-> S
    S -.-> T["Optional training export"]
```

## Wake, capture and detection

Wake schedules a frame. Indoors, sample on a timer and compare frames inside a configurable feeder region. Outdoors, evaluate a low-power trigger such as PIR against periodic camera checks. Measure missed short appearances and false wakes before choosing. A wake by itself counts as zero events.

An activity hit means a frame passed the configured motion threshold. Keep the first candidate photo while waiting for confirmation so the burst can include the arrival. Bound the image buffer according to measured memory. When confirmed, collect a short burst and select a sharp, well-exposed crop of the feeder region. Log image failures separately.

## Event management

Group positive hits from one device and boot using a monotonic clock. The initial replay values are examples for testing, not field settings.

| State | Input | Action |
| --- | --- | --- |
| Idle | First hit | Remember its timestamp and enter candidate. |
| Candidate | Second hit within the confirmation window, inclusive | Open one event at the first hit. |
| Candidate | Confirmation window expires | Discard the candidate. The next hit starts a new candidate. |
| Active | Hit before the quiet interval has elapsed | Extend the same event and update its last hit. |
| Active | No new hit for the full quiet interval | Close at the last hit. Reconsider any hit at the deadline as a new candidate. |
| End of replay | Input ends | Flush a confirmed event and discard an isolated hit. |

On the camera a timer closes the event even if no further frame arrives. In a replay the next hit or end of input advances time. Only successfully stored events enter the gallery. See the [data contract](DATA.md).

An event measures activity, not occupancy. A stationary bird can be split across events. Two birds can share one event. A squirrel or reflection can trigger an event. Preserve these as evaluation cases. Species prediction and human confirmation are independent of grouping.

## Storage and recovery

- Prototype with photos and one JSON manifest per event on microSD. Consider a rebuildable SQLite index only if measured gallery latency justifies it.
- Write to a staging directory, close and flush images, then publish the completed manifest last. On boot, validate the manifest and listed files before showing them. Quarantine incomplete events and report their count.
- Keep a free-space reserve. Default to stopping new saves and showing a storage warning at the limit. Optional rotation removes the oldest completed, unprotected events first. Pin owner-selected photos and pending training exports. Never reclaim an active write.
- Keep recording locally through network failures. Retry camera and card initialization with bounded backoff. Show degraded status and last successful save if recovery fails. Use a watchdog for stalls.
- Version the region of interest, sampling interval, sensitivity, confirmation and quiet times, burst size and retention settings. Reject invalid values and retain the previous working configuration.
- Expose free space, uptime, reset cause, frame drops, failed writes, clock state, firmware version and last capture locally. Avoid storing secrets or photo contents in logs.

## Serve and power

The local interface shows today's events, the last observation and photo details. Keep a separate view for unsynchronized timestamps. Give capture priority over live view. Store photographs only in the first release.

| Mode | Viewing and sync | Capture |
| --- | --- | --- |
| Indoor USB | Local access while powered, on-demand preview | Scheduled frames |
| Outdoor battery | Short scheduled or manually started sessions | Wake, inspect, save, sleep |
| Outdoor solar | Extend sessions only when measured energy allows | Same sleep policy with battery monitoring |

A sleeping device cannot answer a web request. Show the last sync time and next planned session on a paired client. Support manual wake for maintenance. Test a known-good rollback path before unattended firmware or model updates.

## Access and feedback

Pair locally with owner approval. Require authenticated access for photos and live view, and owner permissions for corrections, configuration and export. Avoid public routes, default shared credentials and automatic uploads. Keep recordings away from the legacy demo.

For later training, the owner can enable a daily **read-only pull** from a development computer during an awake window. The training client cannot write labels or install models. The local owner interface records corrections separately from predictions.

Use a durable change cursor covering new events and later label edits. Copy the [selected data](DATA.md), verify photo contents and advance the client cursor only after a durable copy. Retry idempotently after a missed window. Owners release pinned items after confirming export. Capture and review work without this client.
