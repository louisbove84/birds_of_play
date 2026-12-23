# Birds of Play architecture

**Build first** — capture a burst on a timer and save it locally. Parts 1 and 2 cover the [indoor MVP](PLAN.md#indoor-mvp). Parts 3–5 use saved photos to find returning individuals.

## Overview

Select a part or expand the full diagram.

<!-- GitHub prefixes anchor IDs with "user-content-". A direct link to the rendered ID
opens the disclosure. The matching name also works in plain HTML previews. -->
<table>
  <tr>
    <td colspan="2" align="center">
      <a href="#user-content-open-part-1"><strong>1. Image capture</strong><br>Timer → photo burst</a>
    </td>
  </tr>
  <tr>
    <td colspan="2" align="center">
      <a href="#user-content-open-part-2">↓ <strong>2. Local storage</strong><br>JPEGs + event.json</a>
    </td>
  </tr>
  <tr>
    <td align="center">
      <a href="#user-content-open-part-3">↓ <strong>3. Animal detection</strong><br>Boxes → presence</a>
    </td>
    <td rowspan="2" align="center">
      <a href="#user-content-open-part-5">↓ <strong>5. Review and learning</strong><br>Review → train → test</a><br><br>
      <a href="#user-content-open-part-3">↩ Detector</a> · <a href="#user-content-open-part-4">↩ Re-ID</a>
    </td>
  </tr>
  <tr>
    <td align="center">
      <a href="#user-content-open-part-4">↓ <strong>4. Tracking and identity</strong><br>Tracks → returns</a>
    </td>
  </tr>
</table>

<details>
<summary><strong>Full architecture diagram</strong> · See the components and feedback loop</summary>

<a id="full-diagram" name="user-content-full-diagram" href="#overview">↑ Back to overview</a>

Read **left to right**. Solid arrows show the indoor MVP. Dotted arrows show later capabilities.

<!-- The invisible gap and margin keep GitHub's zoom controls clear of owner approval. -->

```mermaid
flowchart LR
    subgraph camera["1. Image capture"]
        direction TB
        W["Timer wake"] --> B["Photo burst"]
    end
    subgraph storage["2. Local storage"]
        direction TB
        J["Save JPEGs"] --> S["Publish event.json"]
    end
    subgraph analysis["3. Animal detection"]
        direction TB
        D["Detector"] -.-> A["Animal boxes"]
        A -.-> P["Region presence"]
    end
    subgraph visits["4. Tracking and identity"]
        direction TB
        O["Occupancy tracker"] -.-> V["Visit manager"]
        T["Individual tracker"] -.-> I["Re-ID encoder"]
        I -.-> M["Gallery search"]
    end
    subgraph review["5. Review and learning"]
        direction TB
        R["Verify examples"] -.-> C["Train one student"]
        C -.-> E["Compare models"]
        E -.->|Checks pass| G["Owner approval"]
    end
    camera --> storage
    storage -.-> analysis
    analysis -.-> visits
    visits -.-> review
    storage -.->|Saved photos| review
    review -.->|Detector| analysis
    review -.->|Encoder| visits
    review ~~~ gap[" "] ~~~ margin[" "]
    style gap fill:none,stroke:none
    style margin fill:none,stroke:none
```

**Two models.** The detector in **3** locates animals. In **4**, the occupancy tracker counts visits while the individual tracker follows each animal. The re-identification (Re-ID) encoder helps match tracks across visits. **5** compares [one model at a time](#user-content-desktop-teachers-and-student-models). Each replacement needs owner approval.

[1. Image capture](#user-content-open-part-1) · [2. Local storage](#user-content-open-part-2) · [3. Animal detection](#user-content-open-part-3) · [4. Tracking and identity](#user-content-open-part-4) · [5. Review and learning](#user-content-open-part-5)

[↑ Back to overview](#overview)

</details>

**Working today** — the [desktop replay](DATA.md#optional-desktop-replay) groups synthetic motion hits separately from camera capture.

## 1. Image capture

<details>
<summary>What starts a burst?</summary>

<a id="open-part-1" name="user-content-open-part-1" href="#overview">↑ Back to overview</a>

### Timer-triggered bursts

**The timer is the only trigger for the indoor MVP.** The camera takes photos even if the feeder is empty or a bird sits still.

1. **Start a burst** when the timer expires. Keep the first frame if usable.
2. **Collect the JPEGs.** Record capture failures separately. Size the buffer and burst using measured free memory.
3. **Save the burst locally.** Write one record for the burst. A wake with no usable photo produces no completed record.

Two intervals describe the timing.

- **Burst interval** — time from the start of one burst to the start of the next.
- **Frame interval** — time between successive photos in the same burst.

### What to measure during timer capture

Use the [window trial](https://github.com/louisbove84/birds_of_play/issues/7) to check the view, then compare photos with independent observations during the [daylight test](https://github.com/louisbove84/birds_of_play/issues/6).

- **Image quality** — look for detail, glare and blur through the window.
- **Capture cost** — measure time to the first usable frame, time through file close, minimum free memory and bytes per burst.
- **Coverage** — count empty bursts, repeated views and missed arrivals. If short visits fall between bursts, try a shorter burst interval.

### Later options

- **Optional motion filter** — if empty bursts use too much storage, compare a frame check against timer capture. Measure missed arrivals as well as writes avoided.
- **Outdoor camera** — try a passive infrared (PIR) sensor to wake the camera for a burst. Camera detection remains the fallback.

[↑ Back to overview](#overview)

</details>

## 2. Local storage

<details>
<summary>How do we save a burst and recover it after a restart?</summary>

<a id="open-part-2" name="user-content-open-part-2" href="#overview">↑ Back to overview</a>

### Storage and recovery

- **Indoor MVP** — store each burst’s JPEGs and one [event.json](DATA.md#proposed-on-device-record) together on microSD. Here, `event_id` identifies one saved burst, even if the photos show no motion.
- **Visit links** — later, associate bursts with their visit when known. Several bursts can belong to one visit.
- **Gallery** — show only successfully stored bursts. Start with a usable preview. Later, compare sharpness and exposure when choosing the best photo.

### Save and recover a burst

1. Write photos to a staging directory.
2. Flush and close the image files. Publish the completed manifest last.
3. On boot, validate the manifest and every listed file before showing the burst.
4. Quarantine incomplete bursts and report how many were found.

### When space runs low

- **By default**, stop saving new bursts and show a warning when free space reaches the reserve.
- **If rotation is enabled**, remove the oldest completed, unprotected bursts first.
- **Always** protect active writes from deletion. Pin owner-selected photos and pending training exports.

### When a component fails

- **Network outage.** Keep recording locally.
- **Camera or card initialization failure.** Retry with bounded backoff. If retries fail, show degraded status and the last successful save.
- **Stalls.** Use a watchdog.

[↑ Back to overview](#overview)

### Configuration and diagnostics

- **Settings** — version the burst interval, burst size and retention settings. Version the feeder region and any detection thresholds when those features are enabled. Keep the last working configuration if a change is invalid.
- **Device status** — show free space, uptime, reset cause, clock state and firmware version locally.
- **Capture health** — show the last capture, dropped frames and failed writes.
- **Logs** — keep secrets and photo contents out.

[↑ Back to overview](#overview)

</details>

<a name="3-bird-presence"></a>
<a name="3-bird-detection"></a>

## 3. Animal detection

<details>
<summary>Where are the animals? Is the feeder occupied?</summary>

<a id="open-part-3" name="user-content-open-part-3" href="#overview">↑ Back to overview</a>

**Start on the desktop.** The detector returns a box, class and score for each candidate. For the feeder, keep the `bird` class. Use the same boxes for both tasks.

- **Occupancy** — use boxes in the feeder region. Set the rejection threshold below acceptance on validation data. [Release both with the detector](#user-content-model-promotion).
- **Tracking** — pass each accepted animal box and its crop to the [individual tracker](#user-content-open-part-4). Identity can remain unknown.

| Observation | Evidence in the feeder region | Tracker action |
| --- | --- | --- |
| Present | Clear view with a bird box at or above the acceptance threshold | Confirm arrival or continue the visit. |
| Empty | Clear view and successful inference with no bird box above the rejection threshold | Count toward departure. |
| Unclear | Best score between thresholds, blocked view, missing frame or failed inference | Keep the visit open and reset the empty timer. |

**Example** — Two birds share a feeder. Both boxes count toward one occupied region even when neither individual can be recognized.

[↑ Back to overview](#overview)

</details>

<a name="4-visit-tracking"></a>

## 4. Tracking and identity

<details>
<summary>When does a visit end? How do we recognize a returning animal?</summary>

<a id="open-part-4" name="user-content-open-part-4" href="#overview">↑ Back to overview</a>

**Count one visit from confirmed arrival until the region is confirmed empty.** Follow each visible animal separately. A second bird can join or leave without changing the visit.

- The **visit manager** links saved bursts to the open visit.
- The **individual tracker** links boxes across frames while the path remains clear. Losing sight of one animal can break its track while the region stays occupied.

<a name="user-content-occupancy-tracker"></a>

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
- **Empty** — require consecutive clear observations before closing. Use labeled footage to tune how long the feeder must remain visibly empty.

[↑ Back to overview](#overview)

<a name="user-content-visit-track-and-bird-ids"></a>

### Visit, track and animal IDs

| ID | What it means |
| --- | --- |
| `visit_id` | One continuous period of occupancy. |
| `track_id` | One animal’s continuous path within a visit. Start a fresh track after losing continuity. |
| `animal_id` | One verified individual across tracks. Leave it unset when evidence is insufficient. |

### Example with tracking enabled

Two birds overlap in V1. After the feeder clears, one returns in V2. The times below come from [timed observations](DATA.md#tracking-identifiers).

```mermaid
flowchart TD
    V1["Visit V1"] --> A["T1 · 0–15 s"]
    V1 --> B["T2 · 8–20 s"]
    V2["Visit V2"] --> C["T3 · later"]
    A --> K["Animal A7"]
    C -->|Verified return| K
    B --> U["Unknown"]
```

**Result** — Two visits, three tracks and one verified identity. T2 stays unknown. Confirming A7’s return never merges the visits.

<a name="user-content-re-identification"></a>

### Re-identification

**Has this animal visited before?** Start with a local gallery of verified views. Use a frozen encoder to compare new sightings without changing the model.

1. **Select views.** Keep sharp, distinct crops from a reliable track. Skip occlusions and mixed tracks. An empty gallery leaves the animal unknown.
2. **Encode each crop.** Turn it into an embedding, a vector of visual features. Compare it with references from the same encoder using [cosine similarity](https://wildlifedatasets.github.io/wildlife-tools/inference/).
3. **Rank individuals.** Check for a strong match across views and a clear lead over other individuals, when available. Tune both cutoffs on validation visits. Similarity scores are not probabilities.
4. **Review the match.** Show the candidate and reference crops together. Weak or conflicting matches stay unknown. Flag any proposal that assigns one ID to two animals visible together.

```mermaid
flowchart TD
    T["Track crops"] --> E["Re-ID encoder"]
    E --> S["Compare embeddings"]
    G["Verified gallery"] --> S
    S --> Q{"Consistent match?"}
    Q -->|Yes| R["Review candidate"]
    Q -->|No| U["Unknown"]
    R -->|Verified| L["Link track to animal"]
    R -->|Unresolved| U
```

**Enrollment** — With [independent evidence](DATA.md#identity-evidence), the owner can register a new animal or add a reference without retraining. Keep predictions separate from confirmed history.

**Other animals** — In a future cattle trial, ear tags could verify which cow returned. The same workflow would need its own references, validation and thresholds for that herd.

### Counting limits

- A brief departure between samples can merge visits.
- An obstruction can split one bird’s path into multiple tracks.
- Report visits and tracks separately from unique birds. [Motion hits](DATA.md#events-and-visits) alone cannot establish a visit.

[↑ Back to overview](#overview)

</details>

## 5. Review and learning

<details>
<summary>How do reviewed photos improve the next model?</summary>

<a id="open-part-5" name="user-content-open-part-5" href="#overview">↑ Back to overview</a>

**Evaluate each model independently.** Use a development computer for learning while the camera keeps saving bursts.

<a name="user-content-desktop-teachers-and-student-models"></a>

### Desktop teachers and student models

**Start with frozen weights.** Use RT-DETR R18 for boxes and try DINOv2 Small for embeddings. Test recognition across visits before training a smaller model.

The [XIAO ESP32-S3 Sense](https://www.seeedstudio.com/XIAO-ESP32S3-Sense-p-5639.html) is a candidate for [trial #7](https://github.com/louisbove84/birds_of_play/issues/7).

- **8 MB flash** shared by firmware and models.
- **8 MB PSRAM** shared by [capture](https://github.com/espressif/esp32-camera) and inference, plus [512 KB internal SRAM](https://docs.espressif.com/projects/esp-idf/en/v5.0/esp32s3/hw-reference/chip-series-comparison.html).
- **[microSD slot](https://wiki.seeedstudio.com/xiao_esp32s3_sense_filesystem/)** supports a separate FAT32 card up to 32 GB. It adds no RAM.

| Model | Weights | vs. total flash | Purpose |
| --- | ---: | ---: | --- |
| [RT-DETR R18](https://huggingface.co/PekingU/rtdetr_r18vd) | [80.9 MB](https://huggingface.co/PekingU/rtdetr_r18vd/tree/main) | ≈10× | Desktop detection |
| [DINOv2 Small](https://huggingface.co/facebook/dinov2-small) | [88.2 MB](https://huggingface.co/facebook/dinov2-small/tree/main) | ≈11× | Desktop Re-ID baseline |
| Detector student | Unmeasured | — | Boxes and scores |
| Re-ID student | Unmeasured | — | Compact embeddings |

**Neither desktop checkpoint fits in flash.** A gallery also needs space. A [384-value](https://huggingface.co/facebook/dinov2-small/blob/main/config.json) FP32 embedding uses 1.5 KiB per view before metadata. Measure student size, peak RAM, latency, energy and missed saves with capture running.

<details>
<summary>Model licenses and optional species labels</summary>

- [RT-DETR R18](https://huggingface.co/PekingU/rtdetr_r18vd/tree/main) and [DINOv2 Small](https://huggingface.co/facebook/dinov2-small/tree/main) list [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0). Commercial redistribution can use the original weights. Include the license, retain applicable notices and mark changes.
- [BioCLIP 2](https://huggingface.co/imageomics/bioclip-2) can suggest species on a desktop. Retain the copyright and MIT license notices.
- Keep [BirdClass-NA](https://huggingface.co/houlette/birdclass-na) and its outputs outside product training and deployment unless separate rights cover them. Its weights use [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/legalcode.en).
- Check each student’s starting weights, training data and runtime licenses before distribution.

</details>

#### How the students learn

```mermaid
flowchart TD
    F["Saved frames"] --> B["Review boxes and misses"]
    B --> D["Train detector"]
    B --> T["Check tracks"]
    T --> P["Verify same or different"]
    P --> I["Train Re-ID encoder"]
    T -->|Unsure| U["Hold for review"]
```

- **Detection** — Review whole frames, including predicted empties. Keep every [verified box](DATA.md#detection-labels), even when identity is unknown.
- **Re-ID** — Use [verified pairs](DATA.md#identity-evidence). Metric learning brings views of the same individual closer and separates different animals. A triplet can pair two verified views of A7 with a similar-looking, different bird.
- **Continual learning** — Review uncertain matches and sample confident predictions. Mix earlier and recent examples. Freeze the [evaluation sets](DATA.md#how-to-split-and-protect-the-data) before comparing candidates.

<a name="user-content-when-to-try-knowledge-distillation"></a>

### When to try knowledge distillation

Compare each experiment against the same supervised student. Hold architecture, training budget and evaluation data fixed.

| Run | What changes |
| --- | --- |
| Supervised baseline | Use only independently reviewed boxes or verified relationships. |
| Pseudo-labeling | Add model suggestions from a separate, spot-checked pool. Keep inferred pairs out of the verified gallery. |
| Distillation | Keep baseline examples. Match teacher scores on aligned boxes or teacher similarities between the same pairs of crops. |

Test pseudo-labels and distillation separately. [Adding a reference](#user-content-re-identification) requires no weight update.

[↑ Back to overview](#overview)

<a name="user-content-model-promotion"></a>

### Model promotion

**Every replacement needs owner approval.** Set the [release criteria](DATA.md#model-release-record) before testing. A passing candidate goes to the owner for comparison with the active version. Failed checks, missing evidence or a pending decision leave the active version in place.

```mermaid
flowchart TD
    E["Test both versions"] --> G{"All checks pass?"}
    G -->|No| K["Keep active version"]
    G -->|Yes| R["Review comparison"]
    R --> O{"Owner approves?"}
    O -->|No or pending| K
    O -->|Yes| A["Install approved model"]
    A --> M["Monitor results"]
    M -->|Regression| B["Request rollback"]
    M -->|New examples| N["Return to review"]
```

#### What the owner compares

| Task | Compare on the same held-out recordings |
| --- | --- |
| Detection | Box precision and recall, missed birds, false alarms and unclear frames. Separate missed captures from detection errors. |
| Tracking | Missed, split or merged visits. Count broken tracks and identity switches separately. |
| Re-ID | Correct returns, wrong matches and abstentions for known animals. Measure false matches on animals absent from the gallery. |

Use enough independent visits and days to show errors by lighting and viewpoint. Tune thresholds on validation data. Check the target device against the capture budget. For a first release, apply absolute limits. For replacements, also require a measurable gain.

#### How the model changes

1. **Rebuild references.** For a new encoder, regenerate gallery vectors from verified crops. Compare both encoders on the same reference images and queries. Pair each encoder with its own gallery and thresholds.
2. **Approve and install.** The owner approves the exact comparison and package. Verify the digest and test loading locally. A mismatch or failed load keeps the current version. Switch between bursts after any open visit closes.
3. **Monitor and recover.** Detector failure gives an unclear observation. Re-ID failure leaves identity unknown. Capture continues. Retain the previous package and its matching gallery. Rollback needs a fresh comparison and owner approval.

<a name="user-content-worked-example"></a>

#### Worked example

**Illustrative Re-ID comparison.** Score proposals before owner review. Both encoders see 20 tracks from enrolled animals and 20 from animals absent from the gallery. Suppose the owner allows at most one false match among those 20 unseen tracks.

| Encoder | Correct returns | Wrong ID | Missed returns | False matches on newcomers |
| --- | ---: | ---: | ---: | ---: |
| Active | 15 | 1 | 4 | 1 |
| Candidate | 18 | 0 | 2 | 3 |

**Keep the active encoder.** The candidate recognizes three more returns but proposes false matches for three newcomers. This limit is hypothetical.

<a name="user-content-species-identification"></a>

### Species identification

**Optional** — Suggest a species for each clear crop. Let the owner confirm, correct or leave it unknown. Show conflicting views together. A species label never assigns an individual or changes a visit.

[↑ Back to overview](#overview)

### Serve and power

- **Photo gallery** — open the best photo, browse bursts by visit and see confirmed returns. Keep unverified suggestions in the review queue.
- **Clock errors** — show bursts with unsynchronized timestamps separately.
- **Live view** — prioritize capture over streaming.

| Mode | Viewing and sync | Capture |
| --- | --- | --- |
| Indoor USB | Local access while powered, on-demand preview | Scheduled bursts |
| Outdoor battery | Short scheduled or manually started sessions | Wake, capture, save, sleep |
| Outdoor solar | Extend sessions only when measured energy allows | Same sleep policy with battery monitoring |

A sleeping camera cannot answer web requests.

- Show the last sync time and next planned session on the paired client.
- Allow manual wake for maintenance.
- Test firmware rollback and recovery from interrupted model transfers.

### Access and feedback

- **Authenticated users** can view photos and live video.
- **Only the owner** can approve pairing, verify identities, correct labels, change settings, authorize exports and install or restore a model.
- **The training computer** can pull approved data. It cannot write labels or install models.

Avoid public routes, shared default credentials and automatic uploads.

### Optional training export

The owner can enable a daily **read-only pull**. Copying a photo leaves its review status unchanged. The development computer selects eligible examples from its own copy for later training runs. The camera accepts no inbound pushes from that computer.

```mermaid
flowchart TD
    subgraph device["Camera"]
        Events["Saved bursts"] --> Data["Selected data"]
        Edits["Label edits"] --> Data
    end
    subgraph computer["Development computer"]
        Pull["Read-only pull"] --> Copy["Verify local copy"]
        Copy --> Cursor["Advance cursor"]
        Copy --> Select["Check eligibility"]
        Select --> Train["Train and evaluate"]
    end
    Data --> Pull
```

1. While the camera is awake, copy the [selected data](DATA.md#optional-training-export), including new bursts and later label edits.
2. Verify the photos and save the copy to persistent storage.
3. Only then update the client's saved position in the change history (the change cursor).
4. After confirming the export, the owner can release pinned items.

If the client misses a window, retry without duplicating data.

[↑ Back to overview](#overview)

</details>
