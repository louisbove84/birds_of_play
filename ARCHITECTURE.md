# Birds of Play architecture

The [indoor MVP](PLAN.md#indoor-mvp) saves photos and event records locally.

- **Working today** — the desktop replay groups motion hits into events.
- **First tracking milestone** — the [occupancy tracker](#occupancy-tracker) counts feeder visits from images. This part still needs implementation and camera testing.

```mermaid
flowchart TD
    W["Timer or sensor wake"] --> C["Capture frame"]
    C --> D["Check feeder region"]
    D --> G["Group motion hits"]
    D --> O["Check feeder occupancy"]
    O --> V["Count visits"]
    V -.-> U["Later local review"]
    G --> B["Save burst and choose photo"]
    B --> S["Local event store"]
    S -.-> U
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

An **event** groups nearby motion hits. A **visit** lasts while the feeder stays occupied. The quiet interval closes an event even if a bird is still there.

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

## Occupancy tracker

**One visit spans a continuous period of feeder occupancy.** A second bird joining the first keeps the same visit open.

A motionless bird and an empty feeder can both produce zero motion hits. Check the image periodically while a visit is open. One approach is to compare the feeder crop with a known empty view.

```mermaid
flowchart TD
    Idle["No open visit"] -->|Motion| Check{"Presence confirmed?"}
    Check -->|No| Idle
    Check -->|Yes| Open["Assign a visit ID"]
    Open --> Burst["Link arrival burst if available"]
    Burst --> Sample["Check feeder on a timer"]
    Sample --> State{"Feeder state?"}
    State -->|Occupied or unclear| Keep["Keep the same visit ID"]
    Keep --> Sample
    State -->|Empty| Confirm{"Empty long enough?"}
    Confirm -->|No| Sample
    Confirm -->|Yes| Close["Close the visit"]
    Close --> Idle
```

- **Still occupied** — reset the empty timer and link new bursts to the same visit.
- **Unclear or missing frame** — keep the visit open. Discard any partial run of empty observations.
- **Apparently empty** — require consecutive clear observations of an empty feeder before closing. Tune this interval separately from the motion timeout using labeled footage.

### Visit, track and bird IDs

The [tracking sequence](PLAN.md#how-we-count-visits) starts with occupancy alone. Later, one visit can contain multiple tracks, each with its own first and last sighting.

| ID | What it represents | Assignment rule |
| --- | --- | --- |
| `visit_id` | One continuous period of feeder occupancy | Assign once at confirmed arrival. Reuse until the feeder clears. |
| `track_id` | One continuous path within a visit | Record first and last sightings per track. Start a new track for another bird or after losing continuity. |
| `bird_id` | An individual across visits | Leave unknown unless independent evidence links tracks to the same bird. Species alone is insufficient. |

One visit can span several motion events. Each event keeps its own `event_id`. The [replay example](DATA.md#events-and-visits) shows why motion alone cannot establish a visit count.

### Example with tracking enabled

Two birds overlap at the feeder. These times illustrate the design.

```mermaid
flowchart TD
    Visit["Visit V1"] --> First["Track T1"]
    Visit --> Second["Track T2"]
    First --> A["First seen at 0 s"]
    First --> B["Last seen at 15 s"]
    Second --> C["First seen at 8 s"]
    Second --> D["Last seen at 20 s"]
```

- **Occupancy alone** records one visit. When the first bird leaves at 15 s, the second is still present.
- **With tracking**, V1 contains two tracks. Both bird identities remain unknown.
- **After the last sighting**, V1 stays open until the camera confirms an empty feeder. A later arrival starts V2, even if the same bird returns.

**Counting limits** — a brief departure between samples can merge visits. An obstruction can split one bird’s path into multiple tracks. Report visits and tracks separately from unique birds.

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
