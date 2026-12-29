# Tracking architecture

Follow each object across frames, keep the evidence behind its path and use reviewed examples to improve the models. The [plan](PLAN.md) describes the goals. This guide shows how data moves between components.

**Status** — [Offline detection and replay](README.md#detect-and-replay) work on recorded video. Tracking and later stages await detection review.

## Overview

<a id="full-diagram" name="user-content-full-diagram"></a>

```mermaid
flowchart TD
    subgraph input["1. Video input"]
        I["Read → Order"]
    end
    subgraph frames["2. Frame handling"]
        F["Prepare → Link"]
    end
    subgraph detection["3. Object detection"]
        D["Locate → Select"]
    end
    subgraph tracking["4. Tracking and Re-ID"]
        T["Track → Encode → Match"]
    end
    subgraph review["5. Review and learning"]
        R["Review → Train<br/>Evaluate → Release"]
    end
    subgraph behavior["6. Behavior analysis"]
        B["Summarize → Compare"]
    end
    input --> frames
    frames --> detection
    detection --> tracking
    tracking -.-> review
    tracking -.-> behavior
```

[Open the diagram as an image](docs/assets/architecture/tracking-architecture.png)

Follow the solid arrows to track an object. Re-identification (Re-ID) checks whether it has appeared before. The dotted arrows show two independent uses of tracks. Approved models from part 5 feed back into detection and recognition.

**Build parts 1–3 first.** Read a recorded clip, prepare the frames and detect objects. Stop for the [detection review](#detection-review) before linking boxes across frames.

<a name="1-image-capture"></a>

<a id="open-part-1" name="user-content-open-part-1"></a>

## 1. Video input

- **Read** an approved video file directly. Give each source and sequence an ID.
- **Order** frames within the sequence. Keep each frame’s index and timestamp when available.

### How camera recordings enter the pipeline

We chose [standalone MediaMTX](PLAN.md#camera-recording) to receive camera streams, record video segments and serve playback. Once camera integration is built, Birds of Play will read each completed segment just like an existing video file.

```mermaid
flowchart TD
    C["Camera"] --> M["MediaMTX"]
    M -->|Completed segment| V["Birds of Play<br/>Read → Order"]
    U["Existing video file"] --> V
    V --> F["Prepare → Link"]
    F --> D["Detect → Log"]
```

Birds of Play runs the selected detector once per usable frame. The overlay and future tracker reuse the same [saved boxes, scores and classes](DATA.md#detection-records). Reviewers can replay predictions without running inference again.

<details>
<summary>How do we find the original frame?</summary>

Keep the segment reference with its source, sequence, frame index and media timestamp. A wall-clock lookup can land on a neighboring frame. Reopen the retained segment and verify the frame before using a crop for recognition or training.

Treat a segment boundary as a file change. Continue the same sequence only when timing and frame order remain continuous. Record missing footage as a gap and start a new sequence when continuity breaks.

</details>

<details>
<summary>How do gaps and restarts affect frame order?</summary>

| Source | Ordering rule |
| --- | --- |
| Video file | Decode in presentation order. Resume a checkpoint with the original indices. A seek to unrelated footage starts a new sequence. |
| Image sequence | Preserve capture order. Without timestamps, leave speed and elapsed time unknown. |
| Live stream | Record dropped frames. If a reconnect or clock reset breaks continuity, start a new sequence. |

Keep sources separate. Continue sampling when movement stops so stationary objects stay visible.

</details>

<a name="2-local-storage"></a>

<a id="open-part-2" name="user-content-open-part-2"></a>

## 2. Frame handling

- **Prepare** each image for the detector. Save the resize and padding settings so boxes map back to the original frame.
- **Link** every result to its source frame. Keep the original recording separate from crops, predictions and corrections.

<details>
<summary>What do we keep if processing falls behind or storage fills?</summary>

Read files at the processing rate. Bound the live queue and report dropped frames, failed reads, delay and failed writes separately. Keep images, embeddings and credentials out of diagnostic logs.

Reference retained clips by frame. For live input, save selected footage only when recording is enabled. Later review depends on which originals remain available.

Close files before publishing a recording. On restart, validate the references and isolate incomplete writes. When full, warn and stop saving by default. Optional rotation protects active writes, pinned evidence and pending exports.

**Camera example.** Save each timer burst offline as JPEGs on microSD, then publish [event.json](DATA.md#proposed-on-device-record) last. A burst is one recording. Gaps between bursts are unobserved. The [window trial](https://github.com/louisbove84/birds_of_play/issues/7) measures capture delay, free memory, storage and missed appearances.

</details>

<a name="3-bird-presence"></a>
<a name="3-bird-detection"></a>
<a name="3-animal-detection"></a>

<a id="open-part-3" name="user-content-open-part-3"></a>

## 3. Object detection

- **Locate** objects in each frame independently. Predict a bounding box, class and confidence for each detection. Start with one pretrained detector. YOLO is a candidate.
- **Select** boxes using the configured classes and confidence thresholds. Map them back to the original frame and save the [detection log](DATA.md#detection-records). Draw the overlay from those records.

### Detection review

1. Agree on the target classes and independently [label a sample](DATA.md#detection-labels) before viewing predictions. Include moving and stationary objects, two of the same class and frames with no targets.
2. Compare the overlay and log against the originals. Report misses, false detections, wrong classes and misplaced boxes. Identify unsupported classes and processing gaps separately.
3. Review the errors with the owner. Decide whether to improve detection or start part 4. No track IDs or identity matching are needed for this review.

<details>
<summary>What does the tracker receive when nothing is detected?</summary>

| Frame | Observation |
| --- | --- |
| Two objects of the same class | Two separate boxes, even if one object is stationary. |
| Clear view with no selected objects | A valid empty result. |
| Dropped frame, blocked view or failed detection run | An observation gap. Presence is unknown. |

Check [detector class coverage](https://huggingface.co/PekingU/rtdetr_r18vd/blob/main/config.json) on representative footage. If the detector can locate an object without classifying it, allow an unknown class. Retain weak and empty examples for review. Apply any region rule separately when counting visits.

</details>

<a name="4-visit-tracking"></a>
<a name="4-tracking-and-identity"></a>

<a id="open-part-4" name="user-content-open-part-4"></a>

## 4. Tracking and Re-ID

- **Track** an object by linking its boxes across frames. Log its path, gaps and first and last sightings under a track ID.
- **Encode** clear views of the object as numerical features. Describe the whole image crop first, then compare smaller regions when useful.
- **Match** the new track to a profile, a collection of tracks that likely show the same object. Leave uncertain matches open for review.

### First offline tracking test

After detection review, run the tracker on the saved clip twice, once with reviewed boxes and once with saved predictions for the same frames. Compare paths and ID switches to see which errors start with detection.

To test tracking in isolation, feed the tracker [synthetic boxes](DATA.md#offline-tracking-observations) for two objects. One stops while the other leaves. Expect two paths, with the stationary object keeping its ID. A missing frame leaves a gap.

Interrupt the run while both tracks are active. Resume and check for the same paths, IDs and observation counts as an uninterrupted run. Repeat with another accepted class label and the same geometry and timing. The paths should be unchanged.

<details>
<summary>Track · How do we follow an object through a crossing?</summary>

### Following a path

Predict each active track’s next position. Match each box to at most one track and each track to at most one box per frame. Use location, overlap, class compatibility and elapsed time when available.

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

Keep predicted positions separate from actual sightings. Allow a brief gap for occlusion. If a crossing stays ambiguous, end the old paths and flag the break. End tracks at hard cuts. For speed estimates, compensate for camera movement and use pixels per second unless the scene is calibrated.

</details>

<details>
<summary>Track · How do tracks, visits and identities differ?</summary>

<a name="user-content-visit-track-and-bird-ids"></a>
<a name="user-content-visit-track-and-animal-ids"></a>
<a name="user-content-visit-track-and-subject-ids"></a>

### Visit, track and subject IDs

| [Identifier](DATA.md#tracking-identifiers) | What it describes |
| --- | --- |
| `track_id` | One continuous path in a sequence. |
| `visit_id` | One period of occupancy in a region, possibly involving several objects. |
| `profile_id` | Tracks the system believes belong to the same individual. |
| `subject_id` | An identity supported by independent evidence. |

### Example with tracking enabled

Three objects enter together. After the region clears, the third returns. An independent label links T3 and T4 to the same subject. The two visits stay separate.

```mermaid
flowchart TD
    V1["Visit V1"] --> P["Track T1"]
    V1 --> D["Track T2"]
    V1 --> C["Track T3"]
    V2["Visit V2"] --> R["Track T4"]
    C --> K["Subject S7"]
    R -->|Verified return| K
```

</details>

<details>
<summary>Optional occupancy · When does a visit end?</summary>

<a name="user-content-occupancy-tracker"></a>

### Occupancy tracker

Choose a region and a rule for inclusion, such as the bottom center of a box falling inside a polygon. One visit stays open while any selected object remains there. The synthetic tracking test should produce one visit if counting is enabled.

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

- **Present** — At least one target meets the acceptance threshold.
- **Empty** — A clear frame was processed successfully and no target exceeds the lower rejection threshold. Close only after sustained clear evidence.
- **Unclear** — A borderline result without an accepted target, a gap or a blocked view resets the empty timer. If the clip ends, departure time remains unknown.

Tune thresholds and duration on labeled footage. Sparse sampling can miss a brief exit.

</details>

<details>
<summary>Encode · How do whole objects and local parts become comparable?</summary>

<a name="user-content-re-identification"></a>

### Re-identification

Select sharp crops from a reliable track. Each crop is the part of the frame inside an object’s box. A visual encoder turns the crop into a vector of numbers describing its appearance. Mask the background when reliable.

#### Interchangeable visual encoders

**DINOv3 Small** (ViT-S/16) is the preferred candidate. **DINOv2 Small** (ViT-S/14) is the comparison baseline. Neither has been evaluated here.

Each encoder adapter applies its own preprocessing and returns a normalized whole-crop vector. It can also return a grid of local vectors with positions. A patch can capture a distinctive marking without identifying a named body part. Explicit part segmentation would be a separate experiment.

**Keep reference galleries separate.** A gallery holds the example features used to recognize returning objects. Use the same encoder checkpoint, preprocessing and extraction settings for queries and references. Rebuild the gallery from retained crops when those change. If compatible references are unavailable, defer matching and keep the track.

</details>

<details>
<summary>Match · When do we reuse a profile or start a new one?</summary>

#### Matching a track

1. **Search the gallery.** Rank profiles by cosine similarity between whole-crop vectors from several views. Try up to five distinct candidates.
2. **Optionally compare patches.** Match foreground patches from similar views that select each other as nearest neighbors. Keep the original ranking if too few pairs agree.
3. **Decide.** Require a strong score and a clear lead over alternatives. Tune both limits on validation footage. Similarity scores are not probabilities.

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

Start with an empty gallery. A reliable first track can create a profile without enrollment. Prefer a duplicate profile to a false merge. Conflicting views or simultaneous claims on one ID go to review. Only [independent evidence](DATA.md#identity-evidence) verifies an identity.

An optional integration can link an independently verified external record. Appearance alone cannot establish a real-world identity.

**People** — Default to session-local tracking. Use consented footage and pseudonymous IDs for cross-session experiments. Exclude bystanders from galleries and training exports.

</details>

<details>
<summary>History · How can a mistaken match be reversed?</summary>

#### Reassessing historical matches

New observations, corrections or approved models can trigger another pass over prior tracks. Automatically reconcile strong matches. Flag conflicts with verified evidence and keep ambiguous profiles separate for review.

For example, linking P7 and P9 combines their histories without deleting either ID. Recompute summaries from the original tracks, counting each once. Publish links and summaries together as a new [interpretation revision](DATA.md#interpretation-revisions).

If processing fails, keep the last complete revision. Rollback restores the earlier links, summaries and observation cutoff. Newer evidence remains available. The deployed model stays unchanged.

</details>

<a id="open-part-5" name="user-content-open-part-5"></a>

## 5. Review and learning

- **Review** the original frames to correct missing boxes, broken paths and mistaken matches.
- **Train** a candidate model with examples appropriate to its task. Keep predictions and verified labels separate.
- **Evaluate** the candidate against a baseline on the same held-out recordings.
- **Release** an approved detector to part 3 or an approved encoder to part 4. Keep the previous version available.

<details>
<summary>Review · How does a mistake become a training example?</summary>

### From a frame to a training example

Suppose the tracker swaps IDs in frame 42. Check the original frame and boxes. If both boxes are correct, preserve them and correct the association. Withdraw the mistaken pairing from recognition training and recheck affected profiles.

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

- **Detector** — Use reviewed boxes and confirmed empty frames. Sample confident predictions, misses and uncertain results.
- **Encoder** — Use verified same-individual and different-individual pairs, including lookalikes. A continuous track alone cannot verify a return.

Keep [source and revision references](DATA.md#teacher-predictions) so a reviewer can trace each example back to its crop and frame. Keep related observations in the same [dataset split](DATA.md#how-to-split-and-protect-the-data).

</details>

<details>
<summary>Train · Which models and training methods should we compare?</summary>

<a name="user-content-desktop-teachers-and-student-models"></a>

### Desktop teachers and student models

Test these candidate models on saved clips first. A teacher supplies examples or scores to train a smaller student for constrained hardware.

| Task | Desktop model | Weight file | Student output |
| --- | --- | ---: | --- |
| Detection | [RT-DETR R18](https://huggingface.co/PekingU/rtdetr_r18vd) | [80.9 MB](https://huggingface.co/PekingU/rtdetr_r18vd/tree/main) | Boxes, classes and scores |
| Re-ID candidate | [DINOv3 Small](https://huggingface.co/facebook/dinov3-vits16-pretrain-lvd1689m) | [Checkpoint files](https://huggingface.co/facebook/dinov3-vits16-pretrain-lvd1689m/tree/main) | Global vector, optional patch vectors |
| Re-ID baseline | [DINOv2 Small](https://huggingface.co/facebook/dinov2-small) | [88.2 MB](https://huggingface.co/facebook/dinov2-small/tree/main) | Global vector, optional patch vectors |
| Optional class labels | [BioCLIP 2](https://huggingface.co/imageomics/bioclip-2) | [1.71 GB](https://huggingface.co/imageomics/bioclip-2/tree/main) | None planned |

**Optional finer classification** — The detector supplies the initial class. A specialist model can refine it later, for example by predicting a species from a crop. [Class labels](DATA.md#class-labels) can prioritize review but cannot establish identity.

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

If a smaller model is needed, hold student architecture, training budget and test clips fixed. Compare one change at a time.

| Experiment | Training signal |
| --- | --- |
| Supervised baseline | Reviewed boxes or independently verified relationships |
| Pseudo-labeling | Baseline plus a separate, spot-checked pool of model suggestions |
| Distillation | Baseline plus teacher scores on aligned boxes or similarities for the same crop pairs |

</details>

<details>
<summary>Evaluate · What would justify switching encoders?</summary>

Compare whole-crop features first. Use the same reference images and query tracks from separate visits. Hold evaluation identities out of training. Include newcomers absent from the gallery.

Tune each encoder on validation data to the same false-match limit for newcomers, then freeze the thresholds. Score once per track. Report correct returns, wrong links, missed returns and false matches, with counts by condition. Measure latency and peak memory on the same hardware.

Prefer more correct returns within the agreed limits. Test patch matching separately with the encoder fixed.

<a name="user-content-worked-example"></a>

#### Worked example

Suppose a test allows one false match among 20 newcomers. Score both modes on the same 20 known returns and 20 newcomers before human review.

| Matching mode | Correct returns | Wrong ID | Missed returns | False matches on newcomers |
| --- | ---: | ---: | ---: | ---: |
| Global only | 15 | 1 | 4 | 1 |
| Global + patches | 18 | 0 | 2 | 3 |

**Keep global matching alone.** Patch matching finds three more returns but exceeds the false-match limit. These numbers are illustrative.

</details>

<details>
<summary>Release · What happens if a model fails its checks?</summary>

<a name="user-content-model-promotion"></a>

### Model promotion

Define [release criteria](DATA.md#model-release-record) before testing. Check detector precision and recall, tracking breaks and ID switches, visit errors and recognition accuracy separately.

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

- **Approve** — The owner initially reviews each replacement. Automatic deployment requires explicit opt-in after evaluation has proved reliable. Incomplete checks leave the current model active.
- **Activate** — Switch between sequences. Verify the package, thresholds and matching gallery together. Keep the previous version. Model rollback requires a fresh comparison and approval.
- **Monitor** — A failed detector leaves presence unclear. A failed encoder leaves identity unknown. Preserve retention settings.

</details>

<details>
<summary>Access · Who can use the data?</summary>

### Access and training export

- **Viewers** can inspect authorized recordings and tracks. Keep reference galleries and exports private.
- **The owner** controls access, retention, identity decisions, model changes and exports. Disable automatic uploads.
- **The development computer** can [pull approved examples and corrections](DATA.md#optional-training-export) when enabled. Verify each copy before advancing the sync position. Retry interrupted transfers without duplicating records. The connection is read-only. Training export grants no installation authority.

</details>

<a id="open-part-6" name="user-content-open-part-6"></a>

## 6. Behavior analysis

- **Summarize** activity using paths, visits and recurring profiles. Report which observations support each finding.
- **Compare** current activity with a learned routine or a user-defined rule. Record why a result stands out.

<details>
<summary>How do we distinguish unusual behavior from missing evidence?</summary>

| Capability | Example finding |
| --- | --- |
| Activity summaries | P7 appeared on four separate visits. |
| Recurring patterns | Most observed arrivals for P7 were in the morning. |
| Associations | P7 and P9 repeatedly appeared together in the same region. |
| Anomalies | P7 stayed longer than usual for comparable visits. |

A long stop can exceed a user’s limit yet be routine for that profile. Report the rule match and the learned deviation separately. Co-occurrence alone cannot establish an interaction.

Compare periods with similar coverage. A camera outage leaves attendance unknown. Two snapshots cannot establish continuous presence between them.

Keep the [baseline or rule version](DATA.md#behavior-findings) and supporting tracks with each finding. Recompute affected summaries when profiles change. Prediction is a later capability.

</details>

## Workload placement

Keep capture local. Run the six parts on one machine or distribute them according to available resources and data permissions.

<details>
<summary>Where does work run, and how do retries avoid duplicate tracks?</summary>

Reserve memory and storage bandwidth for capture. Prefer local processing. Check permissions, inputs and model compatibility before comparing memory, compute, queue delay and transfer cost. Cloud processing requires explicit authorization for the data involved.

Keep each sequence and its tracker state together. Resume from a consistent checkpoint or replay from the start. If a worker disconnects after writing a result, retry with the same input, stage and configuration IDs. Accept one complete result and exclude stale revisions.

### Processing priorities

Start with detection on recorded video. As live sources become available, protect capture and let background tasks yield to live work.

| Priority when resources compete | Example workload |
| --- | --- |
| Real-time | Maintain a live track while frames arrive. |
| Near real-time | Update a visit summary after departure. |
| Batch | Analyze saved sequences and summarize activity. |
| Retrospective | Revisit older observations with a newly approved model. |

</details>

[Back to overview](#overview)
