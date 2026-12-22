# Birds of Play architecture

**Build first** — capture a burst on a timer and save it locally. Parts 1 and 2 cover the [indoor MVP](PLAN.md#indoor-mvp). Parts 3–5 come later.

## Overview

Select a part or use the arrows below to explore the design.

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
      <a href="#user-content-open-part-3">↓ <strong>3. Bird detection</strong><br>Boxes → species</a>
    </td>
    <td rowspan="2" align="center">
      <a href="#user-content-open-part-5">↓ <strong>5. Review and learning</strong><br>Review → train → test</a><br><br>
      <a href="#user-content-open-part-3">↩ Approved model to 3</a>
    </td>
  </tr>
  <tr>
    <td align="center">
      <a href="#user-content-open-part-4">↓ <strong>4. Visit tracking</strong><br>Count visits</a>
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
    subgraph analysis["3. Bird detection"]
        direction TB
        D["Active detector"] -.-> A["Bird boxes"]
        A -.-> P["Feeder presence"]
        A -.-> I["Species per crop"]
    end
    subgraph visits["4. Visit tracking"]
        direction TB
        O["Occupancy tracker"] -.-> V["Visit manager"]
        V -.-> T["Bird tracker"]
    end
    subgraph review["5. Review and learning"]
        direction TB
        H["Desktop teachers"] -.-> R["Review and label"]
        R -.-> C["Train one student"]
        C -.-> E["Compare models"]
        E -.->|Checks pass| G["Owner approval"]
    end
    camera --> storage
    storage -.-> analysis
    analysis -.-> visits
    visits -.-> review
    storage -.->|Saved photos| review
    analysis -.-> review
    review -.->|Approved model| analysis
    review ~~~ gap[" "] ~~~ margin[" "]
    style gap fill:none,stroke:none
    style margin fill:none,stroke:none
```

**Learning loop** — Review saved photos and predictions in **5**. Only an owner-approved detector or species classifier replaces its counterpart in **3**. The tracker uses bird boxes even when the species is unknown. [Compare the two models](#user-content-desktop-teachers-and-student-models).

[1. Image capture](#user-content-open-part-1) · [2. Local storage](#user-content-open-part-2) · [3. Bird detection](#user-content-open-part-3) · [4. Visit tracking](#user-content-open-part-4) · [5. Review and learning](#user-content-open-part-5)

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

## 3. Bird detection

<details>
<summary>Which birds are at the feeder, and what species are they?</summary>

<a id="open-part-3" name="user-content-open-part-3" href="#overview">↑ Back to overview</a>

**Two models, two jobs.** Start on the desktop with saved JPEGs. Capture continues even if inference fails.

1. **Detect birds.** Run the detector on each frame. Keep boxes labeled `bird` and their scores. Use the boxes in the feeder region to determine presence and, later, track individual birds.
2. **Identify species.** Crop each accepted bird box separately. Classify the clearest crops. Leave the species unknown when uncertain.

**Presence comes from the boxes.** Set both thresholds on validation data and [release them with the detector](#user-content-model-promotion).

| Observation | Evidence in the feeder region | Tracker action |
| --- | --- | --- |
| Present | Clear view with a bird box at or above the acceptance threshold | Confirm arrival or continue the visit. |
| Empty | Clear view and successful inference with no bird box above the rejection threshold | Count toward departure. |
| Unclear | Best score between thresholds, blocked view, missing frame or failed inference | Keep the visit open and reset the empty timer. |

**Example** — Two birds share the feeder. The detector finds both, but only one crop is clear enough to identify. That gives two boxes, one known species and one occupied feeder.

[↑ Back to overview](#overview)

</details>

## 4. Visit tracking

<details>
<summary>Occupancy tracker · When does a visit start and end?</summary>

<a id="open-part-4" name="user-content-open-part-4" href="#overview">↑ Back to overview</a>

**Count one visit from confirmed arrival until the feeder is confirmed empty.** A second bird joining the first keeps the same visit open.

- **Occupancy tracker** — combine successive presence decisions to confirm arrival and departure.
- **Visit manager** — open and close visits and link any photo bursts to the current visit.
- **Bird tracker, later** — link boxes across frames within one visit. Occupancy uses rules and needs no separate model.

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

### Visit, track and bird IDs

The [tracking sequence](PLAN.md#how-we-count-visits) uses presence observations to count visits before it follows individual birds.

| ID | When to assign it |
| --- | --- |
| `visit_id` | Once at confirmed arrival. Reuse it until the feeder clears. |
| `track_id` | Later, once per continuous path within a visit. Record first and last sightings. Start a new track for another bird or after losing continuity. |
| `bird_id` | Future re-identification may link tracks across visits. Keep it unknown without evidence beyond a species match. |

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

**Returning birds, later** — A future re-identification model could link T1 to a track in V2. Validate it against known individuals first. A confirmed return shares a `bird_id` across two visits. A species match alone leaves identity unknown.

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

**Continual learning starts with saved photos.** Desktop teachers suggest boxes and species for review. Each student learns one task. Teacher suggestions never change visits or install a model.

<a name="user-content-desktop-teachers-and-student-models"></a>

### Desktop teachers and student models

**RT-DETR R18 suggests bird boxes. BioCLIP 2 ranks species for each crop.** Both run on the desktop. The [XIAO ESP32-S3 Sense](https://www.seeedstudio.com/XIAO-ESP32S3-Sense-p-5639.html) proposed for [trial #7](https://github.com/louisbove84/birds_of_play/issues/7) has limited space.

- **8 MB flash** shared by firmware and models.
- **8 MB PSRAM** shared by [capture](https://github.com/espressif/esp32-camera) and inference, plus [512 KB internal SRAM](https://docs.espressif.com/projects/esp-idf/en/v5.0/esp32s3/hw-reference/chip-series-comparison.html).
- **[microSD slot](https://wiki.seeedstudio.com/xiao_esp32s3_sense_filesystem/)** supports a separate FAT32 card up to 32 GB. It adds no RAM.

| Model | File size | vs. total flash | Recommendation |
| --- | ---: | ---: | --- |
| [RT-DETR R18](https://huggingface.co/PekingU/rtdetr_r18vd) | [80.9 MB](https://huggingface.co/PekingU/rtdetr_r18vd/tree/main) | ≈10× | Desktop · bird boxes |
| [BioCLIP 2](https://huggingface.co/imageomics/bioclip-2) | [1.71 GB](https://huggingface.co/imageomics/bioclip-2/blob/main/open_clip_model.safetensors) | ≈200× | Desktop · top three local species |
| Detection student | Unmeasured | — | Test a small detector that outputs boxes |
| Species student · 224×224 | ≈1.0 MB | ≈12% | Estimate for an INT8 MobileNet V1 |

**Camera fit is unproven.** Measure both exported models while saving bursts.

<details>
<summary>How we estimated size and what to measure</summary>

- **Species estimate** — Compare file sizes with 8 MiB before [partitioning](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-guides/partition-tables.html). Expanding [ST's 982 KB classifier](https://github.com/STMicroelectronics/stm32ai-modelzoo/blob/v4.1.0/image_classification/mobilenetv1/ST_pretrainedmodel_public_dataset/tf_flowers/mobilenetv1_a050_224_fft/mobilenetv1_a050_224_fft_int8.tflite) from five outputs to an illustrative 50 species adds about 23 KB.
- **Training** — A smaller network and INT8 weights save space. [Distillation](#user-content-when-to-try-knowledge-distillation) tests whether teacher scores improve accuracy at that size.
- **Desktop compute** — [RT-DETR](https://github.com/lyuwenyu/RT-DETR) reports 60 GFLOPs at 640×640. The [BioCLIP 2 image encoder](https://huggingface.co/imageomics/bioclip-2/blob/main/open_clip_config.json) costs roughly 162 GFLOPs at 224×224.
- **Reference only** — [ST's 224×224 MobileNet V1 at half width](https://github.com/STMicroelectronics/stm32ai-modelzoo/blob/v4.1.0/image_classification/mobilenetv1/README.md) used 813 KiB of weight flash, 457 KiB of inference RAM and 478 ms per flower image on an STM32H7. Measure RAM, latency, energy and failed saves on the XIAO with inference off and on.

</details>

<details>
<summary>Can we ship these models in a paid product?</summary>

- **RT-DETR R18** — Yes, without retraining. Include [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0), keep applicable notices and mark modified files.
- **BioCLIP 2** — Yes, without retraining. Include the copyright notice and [MIT license](https://opensource.org/license/mit).
- **[BirdClass-NA](https://huggingface.co/houlette/birdclass-na)** — Benchmark only ([349 MB](https://huggingface.co/houlette/birdclass-na/tree/main), ≈40× flash). Its [CC BY-NC 4.0 weights](https://creativecommons.org/licenses/by-nc/4.0/legalcode.en) remain noncommercial after fine-tuning. Without separate rights, exclude its weights and predictions from the product and [student training](DATA.md#teacher-predictions).
- **Students** — Verify the starting weights, training data and runtime licenses before shipping.

</details>

#### How the students learn

Review the full frame before making crops. Correct missed, duplicate or misplaced boxes and check predicted empty frames.

```mermaid
flowchart TD
    F["Saved frame"] --> D["RT-DETR R18"]
    D --> R["Review boxes and misses"]
    R -->|Reviewed frames and boxes| P["Detection student"]
    R -->|One crop per bird| B["BioCLIP 2"]
    B --> S["Review top three"]
    S -->|Confirmed or corrected| C["Species student"]
    S -->|Unsure| U["Species unknown"]
```

- **Detection** — Train on [reviewed bird boxes and clear negatives](DATA.md#detection-labels). A confirmed box counts even if the species is unknown.
- **Species** — Use only identified crops for the baseline. Keep [teacher suggestions and owner corrections](DATA.md#teacher-predictions) separate.
- **Release** — The owner [approves each student](#user-content-model-promotion) independently.

[↑ Back to overview](#overview)

### From mistakes to a candidate

1. **Find mistakes.** Review uncertain frames. Sample confident detections and predicted empties to catch errors both detector versions share.
2. **Build a versioned dataset.** Begin with owner-reviewed examples. Keep each visit in one split. Test pseudo-labels separately after spot checks.
3. **Train a candidate.** Mix earlier and recent conditions. Tune thresholds on validation data. Freeze the model, preprocessing and thresholds together.
4. **Compare versions.** Replay the same [held-out sequences](DATA.md#how-to-split-and-protect-the-data) through both versions. Keep the occupancy rules fixed. Count visits missed between bursts separately from birds missed in saved frames.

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

- **Quality** — Set task-specific limits and require a measurable gain. For detection, check recall, false positives and unclear results.
- **Coverage** — require enough independent visits or recording days to support the comparison. Show errors by condition so gains in daylight cannot hide regressions in glare or winter light.
- **Device fit** — test the packaged model on the target hardware. Compare latency, peak memory, dropped frames and failed saves against the capture budget.
- **First release** — with no active model to beat, use the absolute quality and hardware limits. The owner reviews the results and approves the baseline.

#### How the model changes

1. **Approve the exact version.** The owner reviews the comparison and approves the tested package. A changed package or baseline requires a fresh comparison and approval.
2. **Install locally.** The owner transfers the package during local maintenance. Verify its digest against the approved record and test loading it. If either check fails, keep the current version. Switch between bursts once any open visit closes. Retain the last working package locally.
3. **Check live results.** Sample new predictions for mistakes and watch inference failures and capture delays. If inference breaks, report unclear observations and keep saving bursts.
4. **Roll back with approval.** Show the regression alongside the previous version's results. Restore that version only after the owner approves. Record the reason and return the failure cases to review.

#### Worked example

**Illustrative frame-level check.** Suppose the detector must reach 95% recall, gain at least 2 percentage points over the active model and flag at most 2% of clear empty frames. All three see the same 200 bird frames and 1,000 empty frames.

| Model | Bird frames found | False positives | Decision |
| --- | --- | --- | --- |
| Active v1 | 190/200 (95%) | 10/1,000 (1%) | Baseline |
| Candidate v2 | 198/200 (99%) | 31/1,000 (3.1%) | Reject. Too many false alarms. |
| Candidate v3 | 196/200 (98%) | 8/1,000 (0.8%) | Pass these three checks. Await remaining checks and owner approval. |

A positive frame marked unclear counts as a miss. Check the rate of unclear results on empty frames too, so a model cannot hide false alarms by withholding every decision. Set real limits from labeled footage and hardware measurements.

[↑ Back to overview](#overview)

### Separate model decisions

- **Detection** — compare box precision and recall against reviewed boxes. Also check missed, split and merged visits.
- **Species** — compare per-species results on identified birds. A species release updates only the species model.
- **Tracking, later** — check for switched or broken tracks when birds overlap.

<a name="user-content-species-identification"></a>

### Species identification

1. **Select the clearest views.** Favor sharp, well-exposed photos that show the bird's markings. Skip near-duplicates. Keep another view when it shows a different bird or a useful angle.
2. **Predict the species** for each selected bird crop. Keep the model version, prediction and confidence score together. Never apply one label to the whole burst.
3. **Check for disagreement.** If different views of the same bird yield conflicting predictions, send them to the owner together, even if the scores are high.

```mermaid
flowchart TD
    P["Species prediction"] -->|High, no conflict| C["Candidate pool"]
    P -->|Low or conflicting| Q["Review queue"]
    C -.->|Spot check| R["Owner review"]
    Q --> R
    R -->|Confirm or correct| H["Human label"]
    R -->|Unsure or no bird| U["No species label"]
```

**Example** — a burst has five similar photos of a finch and one clear side view. The model predicts house finch on the best of the five and purple finch on the side view. Show those two photos together and let the owner identify the bird or leave it unknown.

Species predictions and corrections never decide when a visit starts or ends.

### When a photo can enter species training

1. **Start with human labels.** Train the first baseline using only species labels the owner confirmed or corrected. Low-confidence photos wait for review. High-confidence guesses stay in a separate candidate pool.
2. **Spot-check the candidates.** Randomly sample across predicted species, lighting and model versions. Measure how often the owner agrees at each score range before choosing a confidence threshold. Keep unproven groups out of training.
3. **Test the added photos.** Train a second model with the same human labels plus eligible model-labeled candidates. Keep other training settings fixed. Compare both models on the same [held-out visits](DATA.md#how-to-split-and-protect-the-data). Check which species improve or regress before adopting a change.

<a name="user-content-when-to-try-knowledge-distillation"></a>

### When to try knowledge distillation

Test each student separately. For detection, match teacher and student boxes on the same frame before comparing their scores. For species, compare rankings on the same crop.

1. **Hold the baseline fixed.** Use the same reviewed data, student architecture, training settings and splits. [Record the teacher signal](DATA.md#teacher-predictions).
2. **Change one thing.** Add the teacher's scores to the human labels. Keep the experiment with extra model-labeled photos separate.
3. **Check the gain.** Compare box quality or per-species errors on the same held-out visits. The winner still needs release checks and owner approval.

[↑ Back to overview](#overview)

### Serve and power

- **Local gallery** — browse saved bursts and open the best photo. Show the last observation and group bursts by visit once tracking is available.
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
- **Only the owner** can approve local pairing, correct labels, change settings, authorize exports and install or restore a model.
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
