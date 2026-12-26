# Computer vision platform architecture

Build one tracking pipeline for recorded video and image sequences. Applications supply the detector, target classes, region of interest and applicable privacy rules. The tracker associates observations in frame order. It uses timestamps when available.

**First milestone.** Follow multiple subjects in one saved sequence and reproduce the same tracks after an interruption. Cross-session recognition and behavior analysis build on those results. Deployment scenarios, notification policies and user interfaces come later.

**Implemented today.** The [desktop replay](DATA.md#optional-desktop-replay) tests motion timing only. The tracking pipeline below is proposed.

## From a frame to a training example

Suppose two objects cross paths and the tracker swaps their IDs. Starting from either track, a reviewer should be able to open the original frames, inspect the detections and find the first incorrect assignment.

| Stage | Evidence to retain | What it lets us check |
| --- | --- | --- |
| [Detection](#user-content-open-part-3) | Source frame, box coordinates, class, confidence and detector revision | Did the detector miss an object or put the box in the wrong place? |
| [Tracking](#user-content-open-part-4) | Ordered observations, track IDs, gaps and association decisions | Did the tracker assign a correct box to the wrong path? |
| [Feature extraction](#user-content-re-identification) | Selected crops, encoder revision and references to whole-object and local features | Did the comparison use a clear view of the intended object? |
| [Re-identification](#user-content-re-identification) | Candidate matches, scores and versioned profile links | Did the swap add observations to the wrong profile? |
| [Review and learning](#user-content-open-part-5) | Original predictions, reviewer corrections and dataset revisions | Can we reproduce the failure and measure whether a new model fixes it? |

For example, a reviewer might find that both boxes in frame 42 were correct, but the tracker assigned them to the wrong paths. Preserve the original prediction, record the corrected assignment and recheck any profile links based on those tracks. The boxes are still useful for detection. The mistaken pairing should stay out of recognition training.

Follow the [data guide](DATA.md#teacher-predictions) from a training example back to its source frame, crop and review revision. Keep related observations together when [splitting training and evaluation data](DATA.md#how-to-split-and-protect-the-data). A corrected track can supply training examples or serve as a held-out regression case.

**What counts as a part?** The initial encoder experiment compares local patches within an object crop. A patch can capture a distinctive marking without identifying a named part. Explicit part detection or segmentation would be a separate experiment.

## First offline tracking test

Feed the tracker [synthetic observations](DATA.md#offline-tracking-observations) directly. Two subjects enter together. One stops while the other leaves. A missing frame interrupts the view before clear frames show the region is empty.

- **Tracking** — expect two paths. The stationary subject keeps its track ID while visible.
- **Recovery** — interrupt the run while both tracks are active. Resume with the same sequence and configuration. Expect identical track IDs, paths and observation counts.
- **Portability** — repeat with a different accepted class label and identical geometry and timing. Expect the same paths.
- **Optional occupancy** — with a region configured, expect one visit. A missing frame cannot establish departure.

This isolates tracking logic. Evaluate detector accuracy and cross-session recognition separately with appropriately authorized recordings.

## Overview

Select a part to open it, or expand the full diagram. [Workload placement](#workload-placement) applies across all six parts.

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
  <tr>
    <td colspan="2" align="center">
      <a href="#user-content-open-part-6"><strong>6. Behavior analysis</strong><br>Patterns and deviations</a>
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
        D["Detector"] --> X["Scored boxes"]
        X --> C["Select targets"]
    end
    subgraph tracking["4. Tracking and Re-ID"]
        direction TB
        T["Match boxes"] --> H["Track paths"]
        H -.-> E["Appearance encoder"]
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
    subgraph behavior["6. Behavior analysis"]
        B1["Learn patterns"] --> B2["Flag deviations"]
        B3["Evaluate user rules"] --> F1["Record and explain"]
        B2 --> F1
    end
    tracking -.-> behavior
    behavior -.-> review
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

**Reading the diagram.** The first replay starts at part 4 with saved boxes. Parts 1–3 can later supply the same observations from images. A track can exist without a visit, a profile or a verified identity.

[1. Video input](#user-content-open-part-1) · [2. Frame handling](#user-content-open-part-2) · [3. Object detection](#user-content-open-part-3) · [4. Tracking and Re-ID](#user-content-open-part-4) · [5. Review and learning](#user-content-open-part-5) · [6. Behavior analysis](#user-content-open-part-6)

[↑ Back to overview](#overview)

</details>

## Workload placement

The platform is local-first. A single device can run the stages it supports. Additional computers can take on work as resources become available. The six parts describe responsibilities and can share a machine.

| Workload | Placement and fallback |
| --- | --- |
| Capture and durable storage | The source device saves observations locally even if every other worker disconnects. Reserve memory and storage bandwidth for capture. |
| Detection and tracking | Prefer a capable local worker. Keep sequence order and tracker state together. After interruption, resume from a consistent checkpoint or replay the sequence from its start. |
| Re-identification and behavior analysis | Process saved observations on an eligible worker with the required model, gallery and interpretation revisions. Defer work when resources are scarce. |
| Historical reassessment, training and evaluation | Schedule these jobs where memory and compute allow. Preserve the same evaluation inputs and approval rules across environments. |

**Choose eligible workers first.** Check data permissions, model compatibility and input availability before comparing free memory, accelerator capacity, queue delay and transfer cost. Prefer local processing. Cloud resources are optional and require explicit authorization for the data involved. Spare capacity never authorizes an upload.

**Recover interrupted work.** For example, a worker may finish analyzing a burst and disconnect before acknowledging completion. Retry the same job using the same input IDs, stage and configuration revisions. Accept one complete result for that job and exclude stale results from the active interpretation. A retry must not duplicate tracks or findings.

The indoor prototype can start with local capture and deferred analysis. No scheduler, remote worker or permanent server is required to save a burst.

### Processing priorities

Build offline replay first. Process a saved sequence, interrupt it, then resume with the same inputs and versions. Compare the resulting tracks and visit boundaries with an uninterrupted run.

Introduce time-sensitive processing incrementally. The proposed ordering below protects capture first and lets background jobs yield to live work. No latency targets have been set.

| Priority when resources compete | Example workload |
| --- | --- |
| Real-time | Maintain a live track while frames arrive. |
| Near real-time | Update a visit summary after departure. |
| Batch | Analyze saved sequences and summarize activity. |
| Retrospective | Revisit older observations with a newly approved model. |

<a name="1-image-capture"></a>

## 1. Video input

<details>
<summary>How do clips, streams and image sequences enter the same pipeline?</summary>

<a id="open-part-1" name="user-content-open-part-1" href="#overview">↑ Back to overview</a>

**Use one frame format.** Each source supplies an image, source ID, sequence ID, frame index and capture or presentation time when available. Keep observations in playback order and isolate sources from each other.

| Source | How to read it | What to watch for |
| --- | --- | --- |
| Recorded video | Decode by presentation time. | A seek breaks continuity. Resuming a checkpoint preserves the original sequence and frame indices. |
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
- Use [tracking identifiers](DATA.md#tracking-identifiers) for derived observations. Keep the original capture record unchanged.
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

**Use a detector appropriate to the application.** Return each box in source coordinates with its class, score and detector version. Multiple subjects can share a class.

| Input | Detector output | What the tracker receives |
| --- | --- | --- |
| Two moving subjects | One box per subject | Two separate observations |
| A stationary third subject | One additional box | A third observation, even while stopped |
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
| Which tracks likely belong together? | `profile_id` | Create or update a profile automatically. Leave ambiguous tracks unassigned. |
| Is the link independently verified? | `subject_id` | Record only verified links. An external identifier is optional. |

Tracking works on its own. Region visits and Re-ID are optional and independent.

### Example with tracking enabled

Three subjects enter a region. Two leave while the third stays still. After the region clears, a subject appears again. An independent label confirms that the third subject returned.

```mermaid
flowchart TD
    V1["Visit V1"] --> P["Track T1"]
    V1 --> D["Track T2"]
    V1 --> C["Track T3"]
    V2["Visit V2"] --> R["Track T4"]
    C --> K["Subject S7"]
    R -->|Verified return| K
```

**Result** — Two visits, four tracks and one verified return. T1 and T2 can each start a profile. Without the independent label, T4 could still join T3’s profile as an inferred return.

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
- **Scene change** — End active tracks at a hard cut or source reset. Re-identification can later associate separate tracks with the same profile.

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

**Start with an empty gallery.** The platform discovers subjects without prior enrollment. A clear first track starts a profile. On later visits the platform can associate new tracks with that profile and update its history without human approval. Keep inferred links reversible and separate from verified training evidence.

**Optional real-world identity.** An integration can attach a verified external record to a profile. When the integration is unavailable, discovery and tracking continue. Appearance alone cannot establish a real-world identity.

#### Interchangeable visual encoders

**DINOv3 Small (ViT-S/16)** is the preferred experimental candidate. **DINOv2 Small (ViT-S/14)** is the comparison baseline. Neither has been evaluated on this project. The first offline tracking test needs neither model.

The tracker supplies selected crops and their IDs. Each encoder adapter handles its own preprocessing and returns a normalized global vector per crop. If available, it also returns spatial patch vectors with their grid dimensions and locations in the crop. The matcher can use global vectors alone.

**Keep galleries separate.** Version each feature set by checkpoint revision, preprocessing and feature extraction settings. Compare a query only with references produced by the same configuration, even when vector lengths match. Rebuild references from the original crops before switching encoders. If compatible references are unavailable, defer the match and preserve the track.

#### Matching a track

1. **Encode once per crop.** Choose sharp, tight crops from a clean track. Mask the background when reliable. Use the selected frozen encoder for both query and reference crops.
2. **Shortlist individuals.** Rank profiles in the active gallery by cosine similarity of global vectors across views. Start with up to five distinct IDs. New references require no retraining.
3. **Test patch matching.** Compare visible foreground patches across similar views. Try reranking the shortlist with patch pairs that are each other’s closest match by cosine similarity. No part labels are needed. With too few reliable pairs, keep the global ranking.
4. **Update the profile.** Link a clear match automatically. If a coherent track has usable evidence but no clear match, start a separate profile even if it might be a duplicate. Leave unreliable or conflicting observations unassigned. Reserve [independent evidence](DATA.md#identity-evidence) for verification.

```mermaid
flowchart LR
    E["Selected encoder"] -->|Global| S["Shortlist IDs"]
    G["Compatible gallery"] --> S
    E -.->|Patches| P["Rerank shortlist"]
    S -.-> P
    S -->|Global only| Q{"Strong match?"}
    P -.-> Q
    Q -->|Yes| R["Update profile"]
    Q -->|No| N{"Usable, consistent track?"}
    N -->|Yes| C["Create profile"]
    N -->|No| U["Unassigned"]
```

**Leave identity unknown** when views conflict or two visible subjects match one ID. Never merge visits. Tune score and margin cutoffs per mode on validation clips. Similarities are not probabilities.

**Prefer duplicate profiles over false merges.** Measure false merges and splits separately against independently labeled tracks. A profile count can overstate the number of individuals.

**Reconcile without losing evidence.** Suppose two visits produce profiles P7 and P9. If later evidence supports grouping them, record a reversible link and rebuild the combined behavior summary from the original tracks. If the link is withdrawn, rebuild the separate histories. Preserve both profile IDs, source observations and visits throughout. Never count a source track twice.

#### Reassessing historical matches

As new observations, review decisions or approved models become available, revisit affected tracks. Each pass builds a new [interpretation revision](DATA.md#interpretation-revisions) from preserved evidence.

1. **Reassess.** Automatically reconcile high-confidence matches. Send ambiguous matches to review with the competing profiles and supporting observations. Keep those profiles separate while review is pending. Flag conflicts with verified evidence for review.
2. **Publish.** Recompute affected behavior summaries and check that each track contributes at most once. Publish the links and summaries together. If processing stops halfway, readers continue to see the last complete revision.
3. **Roll back.** Restore a previous complete interpretation without deleting newer observations, review decisions or revisions. Show the restored revision’s observation cutoff so later evidence is visibly pending reassessment. Restoring an interpretation does not change the deployed model.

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
- **Re-ID** uses verified same-subject and different-subject pairs. Include similar-looking alternatives of the same class. Keep inferred links out of verified training and evaluation sets.
- **Corrections** preserve the original prediction and decision history. Withdraw invalid links and references, then rebuild affected examples.

<a name="user-content-desktop-teachers-and-student-models"></a>

### Desktop teachers and student models

These are candidate models for later experiments. The offline tracking test uses none of them. Test frozen models on saved clips before training smaller students. Compare results by class and viewpoint.

| Task | Desktop model | Weight file | Student output |
| --- | --- | ---: | --- |
| Detection | [RT-DETR R18](https://huggingface.co/PekingU/rtdetr_r18vd) | [80.9 MB](https://huggingface.co/PekingU/rtdetr_r18vd/tree/main) | Boxes, classes and scores |
| Re-ID candidate | [DINOv3 Small](https://huggingface.co/facebook/dinov3-vits16-pretrain-lvd1689m) | [Checkpoint files](https://huggingface.co/facebook/dinov3-vits16-pretrain-lvd1689m/tree/main) | Global vector, optional patch vectors |
| Re-ID baseline | [DINOv2 Small](https://huggingface.co/facebook/dinov2-small) | [88.2 MB](https://huggingface.co/facebook/dinov2-small/tree/main) | Global vector, optional patch vectors |
| Optional class labels | [BioCLIP 2](https://huggingface.co/imageomics/bioclip-2) | [1.71 GB](https://huggingface.co/imageomics/bioclip-2/tree/main) | None planned |

**Optional classification** — Choose a classifier suited to the application. The biological classifier above is one example. [Class labels](DATA.md#class-labels) can prioritize review but cannot establish identity.

**DINOv2 baseline storage example** — At 224 × 224, one [384-value](https://huggingface.co/facebook/dinov2-small/blob/main/config.json) FP32 global vector takes 1.5 KiB. The 16 × 16 patch grid adds 384 KiB. Only load reference patches for shortlisted IDs.

<details>
<summary>Deployment and licensing checks</summary>

- The proposed [XIAO ESP32-S3 Sense](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/) has 8 MB flash and 8 MB PSRAM. None of these checkpoints fits in flash. A microSD card adds storage. Measure student size, peak RAM, latency and dropped frames during capture.
- **DINOv3** — Review the [DINOv3 license and access terms](https://huggingface.co/facebook/dinov3-vits16-pretrain-lvd1689m) separately before use or redistribution.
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

**Initially, the owner approves each model replacement.** The diagram below shows this initial process. Define [release criteria](DATA.md#model-release-record) before testing. Tune thresholds on validation footage. Compare versions on the same held-out clips and report sample counts by class, lighting and viewpoint.

**Future option.** The owner may enable automatic deployment for a model only after the evaluation process has proved reliable. Record how evaluation recommendations compare with human reviews and observed regressions before enabling it. The evidence needed to establish reliability remains open. A candidate must show improvement against predefined criteria and pass all required checks. Incomplete evidence keeps the current model active.

Reassessing observations with the active model can run automatically. It does not authorize installing another model.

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

1. **Compare encoders first.** Use global vectors alone with identical source crops, separate reference and query visits, and the same unseen subjects. Tune each encoder’s threshold on validation data against the same false-match limit for newcomers, then freeze it. On held-out tracks, compare correct returns, wrong links, missed returns and false matches on newcomers. Report counts, latency and peak memory on the same hardware. Require more correct returns within the agreed limits before promoting a candidate. Test patch reranking separately with the encoder fixed.
2. **Activate between sequences.** Verify the approved package, thresholds and gallery before switching. Keep the previous version. Model rollback requires a fresh comparison and approval.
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
- **The development computer** can [pull approved examples and corrections](DATA.md#optional-training-export) when enabled. Verify each copy before advancing the sync position. Retry interrupted transfers without duplicating records. The connection is read-only. Training export grants no installation authority.

[↑ Back to overview](#overview)

</details>

## 6. Behavior analysis

<details>
<summary>What changed, and which observations support that conclusion?</summary>

<a id="open-part-6" name="user-content-open-part-6" href="#overview">↑ Back to overview</a>

Both automatic discovery and user-defined monitoring use the same visits, tracks and profile links from a single [interpretation revision](DATA.md#interpretation-revisions). A user can define a rule before the system has learned a baseline.

| Capability | Example finding |
| --- | --- |
| Activity summaries | P7 appeared on four separate visits. |
| Recurring patterns | Most observed arrivals for P7 were in the morning. |
| Associations | P7 and P9 repeatedly appeared together in the same region. |
| Anomalies | P7 stayed longer than usual for comparable visits. |

**Automatic discovery.** Learn routines and co-occurrences from comparable observation periods. Show the baseline and supporting examples alongside a deviation. Co-occurrence alone cannot establish an interaction. Predicting future behavior is a later capability.

**User-defined monitoring.** A rule specifies what to observe, where and under what conditions. For example, flag a subject that remains in a region beyond a duration chosen by the user. A routine stop can satisfy that rule. A much shorter stop can still be unusual for that subject. Report the two findings separately.

**Insufficient evidence.** A camera outage during a usual arrival window leaves attendance unknown. Likewise, two isolated snapshots cannot establish continuous presence between them. Show gaps in coverage and withhold conclusions that depend on the missing observations.

**Reassessment.** Link each finding to its source observations and the rule or baseline used. When profiles change, recompute affected patterns and findings together. Preserve earlier results for comparison and rollback.

[↑ Back to overview](#overview)

</details>
