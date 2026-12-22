# Birds of Play architecture

**The first working camera should wake, take a burst and save it.** It can do all three before we add motion detection, bird recognition or tracking.

- **Working today** — the desktop replay groups synthetic motion hits into intervals. It does not capture photos.
- **Build first** — save a burst and reopen it after a restart. See the [indoor MVP](PLAN.md#indoor-mvp).
- **Add later** — check saved images for birds, count visits and follow individual birds.

**Solid arrows** show the first capture and storage path. **Dotted arrows** show later capabilities. The numbers match the sections below.

```mermaid
flowchart TD
    subgraph camera["1. Image capture"]
        W["Timer wake"] --> B["Photo burst"]
    end
    subgraph storage["2. Local storage"]
        J["Save JPEGs"] --> S["Publish event.json"]
    end
    subgraph analysis["3. Bird presence"]
        D["Check feeder region"]
    end
    subgraph visits["4. Visit tracking"]
        O["Occupancy tracker"] -.-> V["Visit manager"]
        V -.-> T["Bird tracker"]
    end
    subgraph review["5. Review and learning"]
        M["Species model"] -.-> R["Local gallery"]
        R -.-> L["Owner corrections"]
        L -.-> X["Training export"]
    end
    B --> J
    S -.-> D
    D -.-> O
    S -.-> M
    S -.-> R
```

| Part | Question it answers |
| --- | --- |
| [1. Image capture](#1-image-capture) | What starts a burst? |
| [2. Local storage](#2-local-storage) | Can we reopen the photos after a restart? |
| [3. Bird presence](#3-bird-presence) | Is a bird visible in the feeder region? |
| [4. Visit tracking](#4-visit-tracking) | Is this still the same visit? |
| [5. Review and learning](#5-review-and-learning) | How can the family review photos and correct labels? |

## 1. Image capture

### Wake, capture and detection

1. **Wake on the indoor timer.** Start a short burst immediately. Keep the first frame if usable.
2. **Collect the JPEGs.** Record capture failures separately. Size the buffer and burst using measured free memory.
3. **Save the burst locally.** Write one record for the burst. A wake with no usable photo produces no completed record.

A timer can fire at an empty feeder. A bird can also arrive and leave between bursts. Use the [window trial](https://github.com/louisbove84/birds_of_play/issues/7) to check the view, then compare photos with independent observations during the [daylight test](https://github.com/louisbove84/birds_of_play/issues/6).

### What to measure before adding a trigger

- **Image quality** — look for detail, glare and blur through the window.
- **Capture cost** — measure time to the first usable frame, time through file close, minimum free memory and bytes per burst.
- **Coverage** — count empty bursts, repeated views and missed arrivals. Try a different sampling interval if short visits fall between bursts.

If empty bursts use too much storage, compare a simple frame check against the timer baseline. Measure missed arrivals as well as writes avoided.

**Outdoors, later** — try a passive infrared (PIR) sensor to wake the camera for a burst. Camera detection remains the fallback.

## 2. Local storage

### Storage and recovery

- **Indoor MVP** — store each burst’s JPEGs and one [event.json](DATA.md#proposed-on-device-record) together on microSD. One saved burst gets one `event_id`.
- **Visit links** — later, associate bursts with their visit when known. Several bursts can belong to one visit.
- **Gallery** — show only successfully stored bursts. Start with a usable preview. Later, compare sharpness and exposure when choosing the best photo.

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

- **Settings** — version the sampling interval, burst size and retention settings. Version the feeder region and any detection thresholds when those features are enabled. Keep the last working configuration if a change is invalid.
- **Device status** — show free space, uptime, reset cause, clock state and firmware version locally.
- **Capture health** — show the last capture, dropped frames and failed writes.
- **Logs** — keep secrets and photo contents out.

## 3. Bird presence

Once storage works, inspect the saved frames in order. This can start on a development computer without changing how the camera captures a burst.

- **Present** — a bird is visible in the feeder region.
- **Empty** — the feeder is clearly visible and unoccupied.
- **Unclear** — the view is obstructed, missing or too poor to decide.

These observations feed the occupancy tracker. One burst may show a bird arriving or leaving. Keep the order of the observations within a burst.

### Optional motion grouping

A motion detector compares frames. An event manager can group nearby hits if repeated motion becomes a problem. Neither step is required to capture, save or inspect a burst.

- A bird can stay still while the feeder remains occupied.
- Two birds can share one interval of motion.
- A squirrel or a reflection can trigger motion without a bird.

### Event management

The existing desktop replay groups hits from **one device and one boot** using a monotonic clock. The [worked example](DATA.md#worked-example) uses synthetic timings. These rules apply only to motion replay.

<details>
<summary>How the replay opens and closes a motion event</summary>

| State | Input | Action |
| --- | --- | --- |
| Idle | First hit | Remember its timestamp and enter candidate. |
| Candidate | Second hit within the confirmation window, inclusive | Open one event at the first hit. |
| Candidate | Confirmation window expires | Discard the candidate. The next hit starts a new candidate. |
| Active | Hit before the quiet interval has elapsed | Extend the same event and update its last hit. |
| Active | No new hit for the full quiet interval | Close at the last hit. Reconsider any hit at the deadline as a new candidate. |
| End of replay | Input ends | Flush a confirmed event and discard an isolated hit. |

The next hit or the end of the input advances replay time. If grouping is later used on the device, a timer can close the interval even when no more hits arrive.

</details>

## 4. Visit tracking

**Count one visit from confirmed arrival until the feeder is confirmed empty.** A second bird joining the first keeps the same visit open.

- **Occupancy tracker** — check whether the feeder is occupied, empty or unclear.
- **Visit manager** — open and close visits and link any photo bursts to the current visit.
- **Bird tracker, later** — follow each visible bird through successive frames within that visit.

### Occupancy tracker

A confirmed sighting opens a visit. Continue checking images on a timer, even when the bird sits still. Time without an image provides no evidence that the feeder is empty.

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
- **Empty** — require consecutive clear observations before closing. Tune the empty interval using labeled footage independently of any motion timeout.

### Visit, track and bird IDs

The [tracking sequence](PLAN.md#how-we-count-visits) uses presence observations to count visits before it follows individual birds.

| ID | When to assign it |
| --- | --- |
| `visit_id` | Once at confirmed arrival. Reuse it until the feeder clears. |
| `track_id` | Later, once per continuous path within a visit. Record first and last sightings. Start a new track for another bird or after losing continuity. |
| `bird_id` | Optional research. Leave it unknown unless independent evidence links tracks across visits. A species match alone is insufficient. |

### Example with tracking enabled

Imagine two overlapping birds. The diagram shows two bursts from one visit. The tracker also saw a bird at each check between them. The times come from observations in this example.

```mermaid
flowchart TD
    E1["Burst E1"] --> V["Visit V1"]
    E2["Burst E2"] --> V
    V --> A["Track T1"]
    V --> B["Track T2"]
    A --> X["Seen 0–15 s"]
    B --> Y["Seen 8–20 s"]
```

- **At 8 s**, the second bird arrives. The bird tracker starts T2 within V1.
- **At 15 s**, T1 ends. The second bird is still present, so V1 stays open.
- **After 20 s**, the camera must confirm an empty feeder before closing V1. The next arrival starts V2, even if the same bird returns.

**Result** — one visit and two tracks. Both bird identities remain unknown. With only [motion hit times](DATA.md#events-and-visits), even the visit count is unknown.

### Counting limits

- A brief departure between samples can merge visits.
- An obstruction can split one bird’s path into multiple tracks.
- Report visits and tracks separately from unique birds.

## 5. Review and learning

These features follow the indoor capture MVP. Capture works offline even if nobody opens the gallery or trains a model.

### Serve and power

- **Local gallery** — browse saved bursts and open the best photo. Show the last observation and group bursts by visit once tracking is available.
- **Clock errors** — show events with unsynchronized timestamps separately.
- **Live view** — prioritize capture over streaming.

| Mode | Viewing and sync | Capture |
| --- | --- | --- |
| Indoor USB | Local access while powered, on-demand preview | Scheduled bursts |
| Outdoor battery | Short scheduled or manually started sessions | Wake, capture, save, sleep |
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
