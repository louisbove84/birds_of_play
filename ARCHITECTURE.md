# Video tracking architecture

**Follow animals, people and vehicles through video.** A track shows where one subject moved and when. You can also count visits to a region or use re-identification (Re-ID) to check for a return.

## Overview

Select a part to open it, or expand the full diagram.

<!-- Use GitHub's rendered IDs to open collapsed sections. The matching names work in HTML previews. -->
<table>
  <tr>
    <td colspan="2" align="center">
      <a href="#user-content-open-part-1"><strong>1. Video input</strong><br>Clip, stream or image sequence</a>
    </td>
  </tr>
  <tr>
    <td colspan="2" align="center">
      <a href="#user-content-open-part-2">↓ <strong>2. Frame handling</strong><br>Buffer frames · save evidence</a>
    </td>
  </tr>
  <tr>
    <td align="center">
      <a href="#user-content-open-part-3">↓ <strong>3. Object detection</strong><br>Boxes, classes and scores</a>
    </td>
    <td rowspan="2" align="center">
      <a href="#user-content-open-part-5">↓ <strong>5. Review and learning</strong><br>Review → train → test</a><br><br>
      <a href="#user-content-open-part-3">↩ Detector</a> · <a href="#user-content-open-part-4">↩ Re-ID</a>
    </td>
  </tr>
  <tr>
    <td align="center">
      <a href="#user-content-open-part-4">↓ <strong>4. Tracking and Re-ID</strong><br>Paths, visits and returns</a>
    </td>
  </tr>
</table>

<details>
<summary><strong>Full architecture diagram</strong> · See the components and feedback loop</summary>

<a id="full-diagram" name="user-content-full-diagram" href="#overview">↑ Back to overview</a>

Read **left to right**. Solid arrows follow a frame into a track. Dotted arrows show optional analysis, review and approved model updates.

```mermaid
flowchart LR
    subgraph input["1. Video input"]
        direction TB
        S["Video source"] --> F["Ordered frames"]
    end
    subgraph frames["2. Frame handling"]
        direction TB
        B["Frame buffer"] --> P["Prepare frame"]
        B -.-> L["Local evidence"]
    end
    subgraph detection["3. Object detection"]
        direction TB
        D["RT-DETR"] --> X["Scored boxes"]
        X --> C["Select targets"]
    end
    subgraph tracking["4. Tracking and Re-ID"]
        direction TB
        T["Match boxes"] --> H["Track paths"]
        H -.-> E["DINOv2"]
        E -.-> G["Global search"]
        G -.-> J["Patch reranking"]
        O["Region state"] -.-> V["Count visits"]
    end
    subgraph review["5. Review and learning"]
        direction TB
        R["Review examples"] --> N["Train candidate"]
        N --> A["Compare models"]
        A -->|Checks pass| Y["Owner approval"]
    end
    input --> frames
    frames --> detection
    detection --> tracking
    tracking -.-> review
    frames -.->|Evidence| review
    review -.->|Detector| detection
    review -.->|Encoder| tracking
    review ~~~ gap[" "] ~~~ margin[" "]
    style gap fill:none,stroke:none
    style margin fill:none,stroke:none
```

**Recognizing a return** — RT-DETR finds subjects. The tracker follows each one. [DINOv2](#user-content-re-identification) compares tracks with verified examples using overall appearance and, optionally, local details. Counting visits works independently.

[1. Video input](#user-content-open-part-1) · [2. Frame handling](#user-content-open-part-2) · [3. Object detection](#user-content-open-part-3) · [4. Tracking and Re-ID](#user-content-open-part-4) · [5. Review and learning](#user-content-open-part-5)

[↑ Back to overview](#overview)

</details>

**Proposed design** — The [first prototype](PLAN.md#indoor-mvp) covers capture and storage. Today’s [desktop replay](DATA.md#optional-desktop-replay) tests motion timing only.

<a name="1-image-capture"></a>

## 1. Video input

<details>
<summary>How do clips, streams and image sequences enter the same pipeline?</summary>

<a id="open-part-1" name="user-content-open-part-1" href="#overview">↑ Back to overview</a>

**Use one frame format.** Each source supplies an image, source ID, sequence ID, frame index and capture or presentation time when available. Keep observations in playback order and isolate sources from each other.

| Source | How to read it | What to watch for |
| --- | --- | --- |
| Recorded video | Decode by presentation time. | Seeking or replaying starts a new sequence. |
| Live stream | Use source timestamps and record gaps. | A reconnect or clock reset can break continuity. |
| Image sequence | Preserve capture order and any measured times. | With order alone, leave elapsed time and speed unknown. |

**Configure the scene** by choosing the target classes, any region of interest and whether to compare separate tracks. A single frame may contain several classes. Use the full frame when no region is configured.

**A subject can stop.** Keep sampling when movement pauses. Measure missed appearances before enabling motion filtering.

[↑ Back to overview](#overview)

</details>

<a name="2-local-storage"></a>

## 2. Frame handling

<details>
<summary>What passes to the detector, and what stays available for review?</summary>

<a id="open-part-2" name="user-content-open-part-2" href="#overview">↑ Back to overview</a>

1. **Buffer frames.** Read a file at the processing rate. For live video, bound the queue and log dropped frames so delay stays visible.
2. **Prepare the image.** Resize or pad for the detector. Keep the transform so boxes map back to the original frame.
3. **Keep evidence locally.** Reference the source clip and frame when possible. For a live source, save selected frames or clips if recording is enabled. Tracking can run without saving every frame.
4. **Separate results from originals.** Link boxes, tracks, crops, model versions and review decisions to their source frames. A correction can then be replayed without rewriting the recording.

**Recovery** — Publish a recording only after its files are closed. Validate references on restart and isolate incomplete writes. If storage fills, warn and stop saving by default. Optional rotation skips active writes, pinned evidence and pending exports.

**Diagnostics** — Report source gaps, processing delay, failed reads, dropped frames and failed writes separately. Keep raw images, embeddings and credentials out of logs.

<details>
<summary>How the first camera connects</summary>

- A timer starts a burst. Save the JPEGs and publish one [event.json](DATA.md#proposed-on-device-record) last on microSD. Capture continues offline.
- Treat the saved images as an ordered sequence. A burst identifies one recording. Gaps leave the scene unobserved.
- The [prototype data guide](DATA.md#tracking-identifiers) uses `animal_id` for a verified `subject_id`. The saved format stays unchanged.
- Measure time to first frame, memory use, bytes per burst and missed appearances in the [capture trial](https://github.com/louisbove84/birds_of_play/issues/7). Keep capture ahead of live preview.

</details>

[↑ Back to overview](#overview)

</details>

<a name="3-bird-presence"></a>
<a name="3-bird-detection"></a>
<a name="3-animal-detection"></a>

## 3. Object detection

<details>
<summary>What is visible in this frame, and where?</summary>

<a id="open-part-3" name="user-content-open-part-3" href="#overview">↑ Back to overview</a>

**Run RT-DETR R18 on each sampled frame.** Return each box in source coordinates with its class, score and detector version. A class such as `car` can describe many subjects.

| One frame at a gate | Detector output | What the tracker receives |
| --- | --- | --- |
| A person walking a dog | One `person` box and one `dog` box | Two separate observations |
| A car waiting beside them | One `car` box | A third observation, even while stopped |
| A momentary camera failure | No usable frame | A gap in evidence |

- **For tracking**, pass accepted boxes and frame IDs. Allow `unknown` when a detector supports localization without a class.
- **For occupancy**, apply the region rule. Only a clear view and successful inference can establish vacancy.
- **For review**, sample weak detections and empty frames. Check [class coverage](https://huggingface.co/PekingU/rtdetr_r18vd/blob/main/config.json) on the target footage.

[↑ Back to overview](#overview)

</details>

<a name="4-visit-tracking"></a>
<a name="4-tracking-and-identity"></a>

## 4. Tracking and Re-ID

<details>
<summary>How do we follow a subject, count visits and recognize a return?</summary>

<a id="open-part-4" name="user-content-open-part-4" href="#overview">↑ Back to overview</a>

<a name="user-content-visit-track-and-bird-ids"></a>
<a name="user-content-visit-track-and-animal-ids"></a>
<a name="user-content-visit-track-and-subject-ids"></a>

### Visit, track and subject IDs

| Question | Identifier | When it changes |
| --- | --- | --- |
| Where did this subject go? | `track_id` | Start a new path when continuity is lost. |
| When was the region occupied? | `visit_id` | Open a new visit after confirmed vacancy and a fresh arrival. |
| Have we seen this subject before? | `subject_id` | Link separate tracks only with verified evidence. Otherwise leave it unset. |

Tracking works on its own. Region visits and Re-ID are optional and independent.

### Example with tracking enabled

A person, a dog and a car pass through a gate. The car stops while the other two leave. After the gate clears, a car appears again. In this example, an independent label confirms the car returned.

```mermaid
flowchart TD
    V1["Visit V1"] --> P["T1 · person"]
    V1 --> D["T2 · dog"]
    V1 --> C["T3 · car"]
    V2["Visit V2"] --> R["T4 · car"]
    C --> K["Subject S7"]
    R -->|Verified return| K
```

**Result** — Two visits, four tracks and one verified return. T1 and T2 have no persistent ID. Without verification, T4 would still be a track, with its identity unknown.

[↑ Back to overview](#overview)

### Following a path

Predict where each active track may appear next. Compare nearby boxes by position, overlap, elapsed time and class compatibility. Within a frame, match boxes to tracks one to one.

```mermaid
flowchart TD
    B["Current boxes"] --> A["Associate observations"]
    T["Existing tracks"] --> A
    A --> M["Clear match"]
    A --> N["New subject"]
    A --> U["Lost or ambiguous"]
    M --> H["Extend path"]
    N --> I["Start track"]
    U --> W{"Continuity recovered?"}
    W -->|Yes| H
    W -->|No| E["End old track"]
```

- **Brief obstruction** — Hold the last observation for a limited gap. Keep predicted positions separate from measured sightings. If a crossing remains ambiguous, split the paths and flag the break.
- **Moving or stopped** — Estimate displacement over timed observations. To show only moving subjects, filter the tracks after association. Compensate for camera motion or leave movement uncertain. Report image speed in pixels per second unless the scene is calibrated.
- **Scene change** — End active tracks at a hard cut or source reset. A new track can later be linked to an earlier one through review.

<a name="user-content-occupancy-tracker"></a>

### Occupancy tracker

**Optional, per region.** Count one visit while any selected subject remains inside. Choose a consistent rule for whether a box is inside, such as its bottom center falling inside a polygon.

```mermaid
flowchart TD
    F["Frame and region"] --> S{"Observation?"}
    S -->|Present| P["Open or continue visit"]
    S -->|Unclear| U["Keep current state"]
    P --> R["Reset empty timer"]
    U --> R
    S -->|Empty| Q{"Clear long enough?"}
    Q -->|Yes| C["Close any open visit"]
    Q -->|No| W["Wait for more evidence"]
```

- **Present** — At least one accepted target in the region. A second arrival or a stopped subject keeps the same visit open.
- **Empty** — A clear view, successful inference and no target above the rejection threshold. Set this threshold below the acceptance threshold. Require consecutive clear observations for the configured duration.
- **Unclear** — A borderline score without an accepted target, blocked view, dropped frame or failed inference breaks the run of empty observations. A clip ending mid-visit leaves the departure time unknown.

Tune the thresholds and duration on labeled video. Sparse images can miss a brief exit. Keep a visit’s timing separate from the first and last sightings of each track.

[↑ Back to overview](#overview)

<a name="user-content-re-identification"></a>

### Re-identification

**Has this subject returned?** Compare whole crops first. Test whether local markings help distinguish lookalikes.

1. **Encode once per crop.** Choose sharp, tight crops from a clean track. Mask the background when reliable. A frozen [DINOv2 Small](https://github.com/facebookresearch/dinov2/blob/main/MODEL_CARD.md) gives a global vector and a grid of patch vectors in one pass.
2. **Shortlist individuals.** Rank individuals in the verified gallery by cosine similarity of global vectors across views. Start with up to five distinct IDs. New references require no retraining.
3. **Test patch matching.** Compare visible foreground patches across similar views. Try reranking the shortlist with patch pairs that are each other’s closest match by cosine similarity. No part labels are needed. With too few reliable pairs, keep the global ranking.
4. **Review the match.** Require agreement across views, a strong score and a clear lead over alternatives. Show crops side by side. Only the owner can link or enroll a subject using [independent evidence](DATA.md#identity-evidence).

```mermaid
flowchart LR
    E["DINOv2 Small"] -->|Global| S["Shortlist IDs"]
    G["Verified gallery"] --> S
    E -.->|Patches| P["Rerank shortlist"]
    S -.-> P
    S -->|Baseline| Q{"Strong match?"}
    P -.-> Q
    Q -->|Yes| R["Review candidate"]
    Q -->|No| U["Unknown"]
```

**Leave identity unknown** when the gallery is empty, views conflict or two visible subjects match one ID. Never merge visits. Tune score and margin cutoffs per mode on validation clips. Similarities are not probabilities.

**People** — Default to session-local tracks. For a cross-session experiment, use consented footage and pseudonymous test IDs. Keep bystanders out of the gallery and training exports.

[↑ Back to overview](#overview)

</details>

## 5. Review and learning

<details>
<summary>How do corrections improve the detector and the Re-ID encoder?</summary>

<a id="open-part-5" name="user-content-open-part-5" href="#overview">↑ Back to overview</a>

**Review the clip.** Fix boxes, split tracks at ID switches and compare proposed returns with references. Sample confident results and predicted empties as well as uncertain cases.

```mermaid
flowchart TD
    F["Review video"] --> B["Correct boxes and misses"]
    B --> D["Detector examples"]
    B --> T["Check paths"]
    T --> P{"Relationship verified?"}
    P -->|Yes| I["Same or different pairs"]
    P -->|No| U["Hold out of Re-ID training"]
    I --> E["Encoder examples"]
```

- **Detection** uses reviewed boxes and confirmed empty frames. An unknown identity still provides a useful box.
- **Re-ID** uses verified same-subject and different-subject pairs. Include similar-looking alternatives of the same class. Keep unverified proposals out of the gallery.
- **Corrections** preserve the original prediction and decision history. Withdraw invalid links and references, then rebuild affected examples.

<a name="user-content-desktop-teachers-and-student-models"></a>

### Desktop teachers and student models

Test the frozen models on saved clips before training smaller students. Compare results by class and viewpoint.

| Task | Desktop model | Weight file | Student output |
| --- | --- | ---: | --- |
| Detection | [RT-DETR R18](https://huggingface.co/PekingU/rtdetr_r18vd) | [80.9 MB](https://huggingface.co/PekingU/rtdetr_r18vd/tree/main) | Boxes, classes and scores |
| Re-ID | [DINOv2 Small](https://huggingface.co/facebook/dinov2-small) | [88.2 MB](https://huggingface.co/facebook/dinov2-small/tree/main) | Global vector, optional patch vectors |
| Bird species | [BioCLIP 2](https://huggingface.co/imageomics/bioclip-2) | [1.71 GB](https://huggingface.co/imageomics/bioclip-2/tree/main) | None planned |

**Optional for birds** — [BioCLIP 2](DATA.md#species-labels) can suggest a species to prioritize review. A species label never confirms or excludes an individual. Skip this step for cattle.

**DINOv2 storage** — At 224 × 224, one [384-value](https://huggingface.co/facebook/dinov2-small/blob/main/config.json) FP32 global vector takes 1.5 KiB. The 16 × 16 patch grid adds 384 KiB. Only load reference patches for shortlisted IDs.

<details>
<summary>Deployment and licensing checks</summary>

- The proposed [XIAO ESP32-S3 Sense](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/) has 8 MB flash and 8 MB PSRAM. None of these checkpoints fits in flash. A microSD card adds storage. Measure student size, peak RAM, latency and dropped frames during capture.
- **RT-DETR and DINOv2** — For [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0) redistribution, include the license, retain applicable notices and mark changes.
- **BioCLIP 2** — Retain the copyright and [MIT](https://opensource.org/license/mit) notices. Check dataset, student and runtime terms separately.

</details>

<a name="user-content-when-to-try-knowledge-distillation"></a>

### When to try knowledge distillation

Train one student at a time. Use the same architecture, training budget and evaluation clips for each comparison.

| Experiment | Training signal |
| --- | --- |
| Supervised baseline | Reviewed boxes or independently verified relationships |
| Pseudo-labeling | Baseline plus a separate, spot-checked pool of model suggestions |
| Distillation | Baseline plus teacher scores on aligned boxes or similarities for the same crop pairs |

Follow the [evaluation split](DATA.md#how-to-split-and-protect-the-data). Keep test subjects out of encoder training. Use separate visits for reference and query, with some subjects absent from the gallery.

[↑ Back to overview](#overview)

<a name="user-content-model-promotion"></a>

### Model promotion

**Every replacement needs owner approval.** Define [release criteria](DATA.md#model-release-record) before testing. Tune thresholds on validation footage. Compare versions on the same held-out clips and report sample counts by class, lighting and viewpoint.

| Component | What to measure |
| --- | --- |
| Detector | Box precision and recall, missed subjects and false alarms |
| Tracker | Broken paths and ID switches, especially during crossings |
| Region counter | Missed, split or merged visits and timing errors |
| Re-ID | Shortlist recall, correct and wrong links, missed returns and false matches on newcomers |

```mermaid
flowchart TD
    E["Compare versions"] --> G{"All checks pass?"}
    G -->|No or incomplete| K["Keep active version"]
    G -->|Yes| R["Review comparison"]
    R --> O{"Owner approves?"}
    O -->|No or pending| K
    O -->|Yes| A["Load approved package"]
    A -->|Load fails| K
    A -->|Success| M["Monitor results"]
    M -->|Regression| B["Request rollback"]
    M -->|New examples| N["Return to review"]
```

1. **Compare one change.** Test global search with and without patch reranking on identical queries and references. Require a measurable gain within the false-match, latency and memory limits. Rebuild gallery features when the encoder changes.
2. **Activate between sequences.** Verify the approved package, thresholds and gallery before switching. Keep the previous version. Rollback requires a fresh comparison and approval.
3. **Monitor failures.** A failed detector leaves presence unclear. A failed encoder leaves identity unknown. Keep the original retention policy.

<a name="user-content-worked-example"></a>

#### Worked example

Suppose a test allows one false match among 20 newcomers. Score both modes on the same 20 known returns and 20 newcomers before human review.

| Matching mode | Correct returns | Wrong ID | Missed returns | False matches on newcomers |
| --- | ---: | ---: | ---: | ---: |
| Global only | 15 | 1 | 4 | 1 |
| Global + patches | 18 | 0 | 2 | 3 |

**Keep global matching alone.** Patch matching finds three more returns but exceeds the false-match limit. These numbers are illustrative.

### Access and training export

- **Viewers** can inspect authorized recordings and tracks. Keep reference galleries and exports private.
- **The owner** controls access, retention, identity decisions, model changes and exports. Disable automatic uploads.
- **The development computer** can [pull approved examples and corrections](DATA.md#optional-training-export) when enabled. Verify each copy before advancing the sync position. Retry interrupted transfers without duplicating records. The connection is read-only. Model installation stays with the owner.

[↑ Back to overview](#overview)

</details>
