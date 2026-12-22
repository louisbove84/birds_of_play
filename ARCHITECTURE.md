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
      <a href="#user-content-open-part-3">↓ <strong>3. Bird presence</strong><br>Score each frame</a>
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
    subgraph analysis["3. Bird presence"]
        direction TB
        D["Feeder crop"] -.-> A["Run active model"]
        A -.-> P["Bird, empty or unclear"]
    end
    subgraph visits["4. Visit tracking"]
        direction TB
        O["Occupancy tracker"] -.-> V["Visit manager"]
        V -.-> T["Bird tracker"]
    end
    subgraph review["5. Review and learning"]
        direction TB
        H["RT-DETR boxes"] -.-> R["Review and label"]
        R -.-> C["Train presence model"]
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

**Learning loop** — Start with saved photos from **2**. Use predictions from **3** and visits from **4** as they become available. Only an owner-approved model returns from **5** to **3**. See [desktop teachers and student models](#user-content-desktop-teachers-and-student-models) for species identification.

[1. Image capture](#user-content-open-part-1) · [2. Local storage](#user-content-open-part-2) · [3. Bird presence](#user-content-open-part-3) · [4. Visit tracking](#user-content-open-part-4) · [5. Review and learning](#user-content-open-part-5)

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

## 3. Bird presence

<details>
<summary>How does the model decide whether a bird is present?</summary>

<a id="open-part-3" name="user-content-open-part-3" href="#overview">↑ Back to overview</a>

**Is a bird visible in the feeder region?** The active presence model answers this for each frame. Start by replaying saved images on the development computer. Move inference onto the camera only after measuring speed, memory use and the effect on capture.

1. **Prepare the input.** Read the saved JPEGs in capture order. Crop the feeder region, resize and normalize it using the active model's settings.
2. **Run inference.** The classifier returns a bird score. On a clear image, compare it with two thresholds chosen on validation data.
3. **Route the result.** Send the observation to the occupancy tracker. Log the [model version, score and decision](DATA.md#later-review-and-identification) for review. Only the active model updates visit state.

| Observation | Evidence | Tracker action |
| --- | --- | --- |
| Present | Clear view, score at or above the upper threshold | Confirm arrival or continue a visit. |
| Empty | Clear view, score at or below the lower threshold | Accumulate evidence of departure. |
| Unclear | Score between thresholds, blocked view, missing frame or inference failure | Keep any open visit and reset the empty timer. |

The timer keeps capturing even if inference fails. A bird can be present without a species label. A presence score alone cannot tell two birds apart.

The [promotion process](#user-content-model-promotion) replaces the active classifier and its settings together. The next inference uses the new version without changing the camera timer or the tracker rules.

[↑ Back to overview](#overview)

</details>

## 4. Visit tracking

<details>
<summary>Occupancy tracker · When does a visit start and end?</summary>

<a id="open-part-4" name="user-content-open-part-4" href="#overview">↑ Back to overview</a>

**Count one visit from confirmed arrival until the feeder is confirmed empty.** A second bird joining the first keeps the same visit open.

- **Occupancy tracker** — combine successive presence decisions to confirm arrival and departure.
- **Visit manager** — open and close visits and link any photo bursts to the current visit.
- **Bird tracker, later** — use individual bird locations across frames to follow separate paths. The first occupancy tracker uses rules and has no model weights to replace.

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

[↑ Back to overview](#overview)

</details>

## 5. Review and learning

<details>
<summary>How do reviewed photos improve the next model?</summary>

<a id="open-part-5" name="user-content-open-part-5" href="#overview">↑ Back to overview</a>

**Continual learning starts with saved photos.** The development computer can suggest labels before the camera has a model. Once a presence model is active, compare its decisions with those suggestions to find mistakes. Capture never waits for the computer.

<a name="user-content-desktop-teachers-and-student-models"></a>

### Desktop teachers and student models

Keep the **teachers** on the development computer. They suggest labels for the owner to check. Start with a small **student** trained on confirmed examples for just one task. Test presence on the camera first. Species can stay on the computer.

| Desktop model | Job | Weight file | Compute per image | Ship in a product? |
| --- | --- | --- | --- | --- |
| [RT-DETR R18](https://huggingface.co/PekingU/rtdetr_r18vd) | Draw bird boxes on the full frame. | [80.9 MB](https://huggingface.co/PekingU/rtdetr_r18vd/tree/main) | [60 GFLOPs](https://github.com/lyuwenyu/RT-DETR) at 640×640 | **Yes** · [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0) |
| [BioCLIP 2](https://huggingface.co/imageomics/bioclip-2) | Rank local species for each crop. Show the top three. | [1.71 GB](https://huggingface.co/imageomics/bioclip-2/blob/main/open_clip_model.safetensors) | ≈162 GFLOPs at 224×224 | **Yes** · [MIT](https://opensource.org/license/mit) |
| [BirdClass-NA](https://huggingface.co/houlette/birdclass-na) | Separate noncommercial comparison only. | [349 MB](https://huggingface.co/houlette/birdclass-na/tree/main) | ≈46 GFLOPs at 224×224 | **No** · [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/legalcode.en) |

**Apache 2.0 and MIT allow commercial use without retraining.** Train a smaller model when the camera needs to use less memory or power.

<details>
<summary>What to include when shipping a model</summary>

- **Apache 2.0** — Include the license, retain applicable attribution and NOTICE text, and mark modified files prominently.
- **MIT** — Include the copyright notice and full MIT license.
- **CC BY-NC 4.0** — BirdClass-NA's training code is Apache 2.0. Its weights are noncommercial. Fine-tuning or quantizing them keeps that restriction. Without separate commercial rights, keep its weights, predictions and scores out of product development, including [student training](DATA.md#teacher-predictions).
- **Before release** — Check the exact weights, training data rights, runtime and dependencies separately. Record their versions and licenses, including any student starting weights.

</details>

#### How much smaller could a student be?

[ST's MobileNet V1 measurements](https://github.com/STMicroelectronics/stm32ai-modelzoo/blob/v4.1.0/image_classification/mobilenetv1/README.md) give a reference for three **INT8** configurations. ST used RGB flower images on an STM32H7, with timing on one 400 MHz STM32H747I-DISCO CPU. Bird accuracy and performance on our camera are still unknown.

| Candidate input and width | Weight flash | Inference RAM | Time per image |
| --- | ---: | ---: | ---: |
| Presence · 96×96 · 0.25× | 215 KiB | 64 KiB | 31 ms |
| More detail · 224×224 · 0.25× | 215 KiB | 272 KiB | 166 ms |
| Species crop · 224×224 · 0.5× | 813 KiB | 457 KiB | 478 ms |

- **Presence** — The small example uses about **1/370 of RT-DETR's weight storage**. It answers “bird or empty?” for a fixed feeder region. It cannot draw boxes. Check for missed small birds before increasing resolution. In ST's example that change alone costs over four times the RAM.
- **Species** — The wider example uses about **1/2,000 of full BioCLIP 2's weight storage**. It needs a crop and a fixed species list. Check look-alike species on held-out visits before moving it onto the camera.
- **What saves space** — A smaller network needs fewer weights. INT8 uses one byte per weight versus four for FP32. [Distillation](#user-content-when-to-try-knowledge-distillation) tests whether teacher scores improve accuracy at that size. Retraining the same network at the same precision leaves its weight size essentially unchanged.

<details>
<summary>How to read the numbers and test device fit</summary>

- **Storage** — Compare one published checkpoint with ST's weight flash using decimal MB and GB and 1,024 bytes per KiB. BioCLIP 2 includes both image and text encoders. The student examples have different outputs and exclude code. These ratios describe weight storage only.
- **Compute** — RT-DETR reports its operation count. For [BioCLIP 2](https://huggingface.co/imageomics/bioclip-2/blob/main/open_clip_config.json) and [BirdClass-NA](https://huggingface.co/houlette/birdclass-na/blob/main/config.json), estimate the image encoder only, with species text precomputed. Count two operations per multiply-add. For 257 tokens, width `d` and `L` layers, the main transformer blocks cost roughly `2 × L × (12 × 257 × d² + 2 × 257² × d)` operations. This excludes preprocessing and gives no timing guarantee.
- **Memory** — ST counts activations and runtime in RAM. Teacher file sizes give a rough weight budget if loaded in full at the stored precision. Peak RAM also depends on temporary tensors, image decoding and camera buffers.
- **Device test** — Replay the same saved bursts with inference off, then on. Compare peak RAM, flash including code, time per burst, energy, dropped frames and failed writes. Check recall and false alarms on the same labeled visits. Keep inference on the computer if it disrupts capture.

</details>

#### How the students learn

During review, check which birds are inside the feeder region. The owner can add a missed box, remove a false detection or leave a species unknown.

```mermaid
flowchart TD
    F["Saved frame"] --> D["RT-DETR R18"]
    D --> R["Review boxes and misses"]
    R -->|Bird or no bird| P["Presence student"]
    R -->|One crop per bird| B["BioCLIP 2"]
    B --> S["Review top three"]
    S -->|Confirmed or corrected| C["Species student"]
    S -->|Unsure| U["Species unknown"]
```

- **Presence student** — train on the full feeder region, including clear negatives. A missing box leaves presence unresolved until review. Sample frames even when the detector finds nothing.
- **Species student** — train on individual bird crops. If two birds share a frame, the owner can identify one and leave the other unknown. The tracker still sees one occupied feeder.
- **Release separately** — each student goes through [model promotion](#user-content-model-promotion) for its own task. Only the active presence model feeds the occupancy tracker. Desktop suggestions never change a visit or install a model.

**Example** — RT-DETR misses a backlit bird. The owner marks the frame present and draws a box. If the markings are too dark to identify, the frame still teaches presence and the crop stays out of species training. See [teacher predictions and corrections](DATA.md#teacher-predictions).

[↑ Back to overview](#overview)

### From mistakes to a candidate

1. **Find misses and false alarms.** Prioritize uncertain frames and disagreements about the feeder region. Randomly sample confident detections and predicted empties to catch mistakes both models share.
2. **Build a versioned dataset.** Start with [owner-confirmed presence labels](DATA.md#presence-labels), including clear negatives. Mix old and new conditions. Keep each visit in one split.
3. **Train a candidate.** When new labels cover a recurring mistake or a new condition, train a candidate on the development computer. Tune its thresholds on validation data. Freeze the model, preprocessing and thresholds together.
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

- **Detection quality** — require a minimum recall and a measurable gain over the active version. Cap false positives and unclear results.
- **Coverage** — require enough independent visits or recording days to support the comparison. Show errors by condition so gains in daylight cannot hide regressions in glare or winter light.
- **Device fit** — test the packaged model on the target hardware. Compare latency, peak memory, dropped frames and failed saves against the capture budget.
- **First release** — with no active model to beat, use the absolute quality and hardware limits. The owner reviews the results and approves the baseline.

#### How the model changes

1. **Approve the exact version.** The owner reviews the comparison and approves the tested package. A changed package or baseline requires a fresh comparison and approval.
2. **Install locally.** The owner transfers the package during local maintenance. Verify its digest against the approved record and test loading it. If either check fails, keep the current version. Switch between bursts once any open visit closes. Retain the last working package locally.
3. **Check live results.** Sample new predictions for mistakes and watch inference failures and capture delays. If inference breaks, report unclear observations and keep saving bursts.
4. **Roll back with approval.** Show the regression alongside the previous version's results. Restore that version only after the owner approves. Record the reason and return the failure cases to review.

#### Worked example

**Illustrative numbers only.** Suppose the candidate must reach 95% recall, gain at least 2 percentage points over the active model and flag at most 2% of clear empty frames. All three models see the same 200 bird frames and 1,000 empty frames.

| Model | Birds detected | False positives | Decision |
| --- | --- | --- | --- |
| Active v1 | 190/200 (95%) | 10/1,000 (1%) | Baseline |
| Candidate v2 | 198/200 (99%) | 31/1,000 (3.1%) | Reject. Too many false alarms. |
| Candidate v3 | 196/200 (98%) | 8/1,000 (0.8%) | Pass these three checks. Await remaining checks and owner approval. |

A positive frame marked unclear counts as a miss. Check the rate of unclear results on empty frames too, so a model cannot hide false alarms by withholding every decision. Set real limits from labeled footage and hardware measurements.

[↑ Back to overview](#overview)

### Separate model decisions

- **Presence** — compare recall and false positives. Once visits are available, also check missed, split and merged visits.
- **Species** — compare per-species results on identified birds. A species release updates only the species model.
- **Individual tracking, later** — if a learned component is added, test it on labeled sequences for identity switches, broken tracks and birds that overlap. Release it separately.

<a name="user-content-species-identification"></a>

### Species identification

1. **Select the clearest views.** Favor sharp, well-exposed photos that show the bird's markings. Skip near-duplicates. Keep another view when it shows a different bird or a useful angle.
2. **Predict the species** for each selected photo or bird crop. Keep the model version, prediction and confidence score together. Never apply one label to the whole burst.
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

Test whether the species student benefits from the teacher's full ranking. For example, BioCLIP 2 might favor a house finch while also giving a purple finch a high score.

1. **Use the same reviewed crops.** Keep the student architecture, human labels, training settings and data splits fixed. Align the species lists and [record the teacher scores](DATA.md#teacher-predictions).
2. **Change one thing.** Train one student with human labels alone. Add BioCLIP 2's score distribution as a second training signal for the other. Keep the experiment with extra model-labeled photos separate.
3. **Check the gain.** Compare both students on the same human-labeled visits held out of training. Inspect errors by species. The better student still needs to pass the release checks and receive owner approval.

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
