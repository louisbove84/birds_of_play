# Birds of Play architecture

The [indoor camera](PLAN.md#indoor-mvp) will photograph activity at a feeder and save the photos locally.

- **Working today** — the desktop replay groups motion hits into events.
- **Planned** — camera capture, local storage and tracking still need implementation and testing.

**One visit can include several photo bursts.** Motion detection and visit tracking use the same frames in parallel. A bird can stop moving while the feeder stays occupied.

**Solid arrows** show the indoor MVP design. **Dotted arrows** show planned additions.

```mermaid
flowchart TD
    subgraph camera["1. Image capture"]
        W["Wake and capture"] --> F["Feeder frames"]
    end
    subgraph motion["2. Motion events"]
        M["Motion detector"] --> E["Event manager"]
        E --> B["Photo burst"]
    end
    subgraph visits["3. Visit tracking"]
        O["Occupancy tracker"] -.-> V["Visit manager"]
        V -.-> T["Bird tracker"]
    end
    subgraph storage["4. Local storage"]
        S["JPEGs + event.json"]
        H["Visit links"]
    end
    subgraph review["5. Review and learning"]
        P["Species model"] -.-> L["Owner corrections"]
        R["Local gallery"] -.-> L
        L -.-> X["Training export"]
    end
    F --> M
    F -.-> O
    B --> S
    V -.-> H
    T -.-> H
    S -.-> P
    S -.-> R
    H -.-> R
```

| Part | Question it answers |
| --- | --- |
| [1. Image capture](#1-image-capture) | When should the camera take a frame? |
| [2. Motion events](#2-motion-events) | What triggers a photo burst? |
| [3. Visit tracking](#3-visit-tracking) | Is this still the same visit? |
| [4. Local storage](#4-local-storage) | What gets saved and how does it survive a restart? |
| [5. Review and learning](#5-review-and-learning) | How can the family review photos and correct labels? |

## 1. Image capture

### Wake, capture and detection

A **wake** schedules one frame. On its own, it counts as **zero events**.

- **Indoors** — sample on a timer. Use the configured feeder region to compare consecutive frames through the window.
- **Outdoors, later** — use a passive infrared (PIR) motion sensor to wake the solar unit. Fall back to camera frame differencing.

The motion detector and occupancy tracker both use the feeder region. While a visit is open, keep sampling even when the motion detector reports no hits.

## 2. Motion events

The **motion detector** compares frames. The **event manager** groups nearby hits and decides when to capture a burst.

### How to capture the arrival

1. **Detect motion.** A frame that passes the configured motion threshold counts as one activity hit.
2. **Keep the first photo.** Hold it in memory while waiting for confirmation so the burst can include the arrival.
3. **Capture a short burst** when a second hit arrives within the [confirmation window](#event-management).
4. **Choose a sharp, well-exposed crop** of the feeder region.

Size the image buffer using measured free memory. Log image failures separately.

### Event management

Group hits from **one device and one boot** using a monotonic clock. Each confirmed event gets its own `event_id` on the camera.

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

The [example timings](DATA.md#worked-example) apply only to the synthetic recording. Calibrate motion sensitivity, confirmation and quiet times against observations at the window.

### What an event tells you

The quiet interval closes an event even if a bird is still there. Test all three cases.

- A bird that pauses and moves again can trigger several events in one visit.
- Two birds can share one event.
- A squirrel or a reflection can trigger an event.

Group hits independently of species predictions and human review.

## 3. Visit tracking

**Count one visit from confirmed arrival until the feeder is confirmed empty.** A second bird joining the first keeps the same visit open.

- **Occupancy tracker** — check whether the feeder is occupied, empty or unclear.
- **Visit manager** — open and close visits and link any photo bursts to the current visit.
- **Bird tracker, later** — follow each visible bird through successive frames within that visit.

### Occupancy tracker

Motion prompts an arrival check. Open a visit only when the image confirms a bird is present. One way to assess occupancy is to compare the feeder crop with a known empty view.

```mermaid
flowchart TD
    Open["Confirmed arrival"] --> Visit["Assign visit ID"]
    Visit --> Sample["Check on a timer"]
    Sample --> State{"Clearly empty?"}
    State -->|No| Reset["Reset empty timer"]
    Reset --> Sample
    State -->|Yes| Confirm{"Long enough?"}
    Confirm -->|No| Sample
    Confirm -->|Yes| Close["Close the visit"]
```

- **Occupied** — reset the empty timer. Link the arrival burst, if available, and any new bursts to the same visit.
- **Unclear or missing frame** — keep the visit open. Discard any partial run of empty observations.
- **Empty** — require consecutive clear observations before closing. Tune the empty interval separately from the motion timeout using labeled footage.

### Visit, track and bird IDs

The [tracking sequence](PLAN.md#how-we-count-visits) starts with occupancy. The camera can count a visit before it can follow individual birds.

| ID | When to assign it |
| --- | --- |
| `visit_id` | Once at confirmed arrival. Reuse it until the feeder clears. |
| `track_id` | Later, once per continuous path within a visit. Record first and last sightings. Start a new track for another bird or after losing continuity. |
| `bird_id` | Optional research. Leave it unknown unless independent evidence links tracks across visits. A species match alone is insufficient. |

### Example with tracking enabled

Imagine two birds that overlap at the feeder. The event manager records two events. The camera sees at least one bird throughout the gap.

```mermaid
flowchart TD
    E1["Event E1"] --> V["Visit V1"]
    E2["Event E2"] --> V
    V --> A["Track T1"]
    V --> B["Track T2"]
    A --> X["Seen 0–15 s"]
    B --> Y["Seen 8–20 s"]
```

- **At 8 s**, the second bird arrives. The bird tracker starts T2 within V1.
- **At 15 s**, T1 ends. The second bird is still present, so V1 stays open.
- **After 20 s**, the camera must confirm an empty feeder before closing V1. The next arrival starts V2, even if the same bird returns.

**Result** — two motion events, one visit and two tracks. Both bird identities remain unknown. With only [hit times](DATA.md#events-and-visits), even the visit count is unknown.

### Counting limits

- A brief departure between samples can merge visits.
- An obstruction can split one bird’s path into multiple tracks.
- Report visits and tracks separately from unique birds.

## 4. Local storage

### Storage and recovery

- **Indoor MVP** — store each event’s JPEGs and one `event.json` manifest together on microSD.
- **Visit links** — later, associate bursts with their visit when known. The [version 1 event record](DATA.md#proposed-on-device-record) has no tracking fields.
- **Gallery** — show only successfully stored events.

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

- **Settings** — version the feeder region, sampling interval, sensitivity, confirmation window, quiet interval, burst size and retention settings. Reject invalid settings and keep the last working configuration.
- **Device status** — show free space, uptime, reset cause, clock state and firmware version locally.
- **Capture health** — show the last capture, dropped frames and failed writes.
- **Logs** — keep secrets and photo contents out.

## 5. Review and learning

These features follow the indoor capture MVP. Capture works offline even if nobody opens the gallery or trains a model.

### Serve and power

- **Local gallery** — show today’s events and the last observation. Let the family browse past visits and open the best photo from a burst.
- **Clock errors** — show events with unsynchronized timestamps separately.
- **Live view** — prioritize capture over streaming.

| Mode | Viewing and sync | Capture |
| --- | --- | --- |
| Indoor USB | Local access while powered, on-demand preview | Scheduled frames |
| Outdoor battery | Short scheduled or manually started sessions | Wake, inspect, save, sleep |
| Outdoor solar | Extend sessions only when measured energy allows | Same sleep policy with battery monitoring |

A sleeping camera cannot answer web requests.

- Show the last sync time and next planned session on the paired client.
- Allow manual wake for maintenance.
- Test rollback before unattended firmware or model updates.

### Access and feedback

- **Authenticated users** can view photos and live video.
- **Only the owner** can approve local pairing, correct labels, change settings and authorize exports.
- **The training computer** can pull approved data. It cannot write labels or install models.

Avoid public routes, shared default credentials and automatic uploads.

### Species identification

- **Prediction** — the species model suggests a label for a saved photo. Preserve the original model version, prediction and score.
- **Correction** — save [owner edits](DATA.md#later-review-and-identification) separately. A correction can arrive long after the event.
- **Counting** — species predictions and corrections never decide when a visit starts or ends.

### Optional training export

The owner can enable a daily **read-only pull**. The development computer trains and evaluates models on its own copy. The camera accepts no inbound pushes from that computer.

```mermaid
flowchart TD
    subgraph device["Camera"]
        Events["Saved events"] --> Data["Selected data"]
        Edits["Label edits"] --> Data
    end
    subgraph computer["Development computer"]
        Pull["Read-only pull"] --> Copy["Verify local copy"]
        Copy --> Cursor["Advance cursor"]
        Copy --> Train["Train and evaluate"]
    end
    Data --> Pull
```

1. While the camera is awake, copy the [selected data](DATA.md#optional-training-export), including new events and later label edits.
2. Verify the photos and save the copy to persistent storage.
3. Only then update the client's saved position in the change history (the change cursor).
4. After confirming the export, the owner can release pinned items.

If the client misses a window, retry without duplicating data.
