# Birds of Play overall plan

Working structure for discussion. Source is the Birds of Play 2.0 conversation Louis pasted into this project chat, first introduced as a ChatGPT result and later referred to as the Astra conversation. This file organizes that paste. It does not approve implementation.

Wait for review before major architectural changes, rewrites, or deletion of existing functionality.

## Purpose

Birds of Play is a long-term, local-first wildlife observation project. It combines computer vision, machine learning, embedded hardware, and physical engineering.

The initial product is a small, affordable, 3D-printed AI camera that can detect, photograph, identify, and document backyard birds.

The initial prototype operates indoors, looking through a window at an outdoor bird feeder.

The eventual product is a self-contained outdoor unit that can attach to feeders, birdhouses, and other observation locations.

Longer-term research may include individual bird identification, behavior, autonomous camera control, and longitudinal observation of nesting families.

This is primarily an engineering and personal development project, with optional commercialization. Time budget is about 3–5 hours per week.

## Living product target

This target is open. It describes what an end user would want, and it will be refined from user feedback. It is not a frozen scope.

An end user would want live video of the feeder now. A today view would list who has visited. Species names can come later. The visit list and clip drill-down ship without them. From a visit, the user can choose to watch the clip, or see the visit history and the last-visit time. The experience should be tested and evolved with real users, including the owner's kids.

Phase 2 is the first slice of this target. Phase 2 is visit capture only, with no species identification. A motion or blob trigger in a configurable region of interest fires a short photo burst plus a short video segment. Photos, video segments, and metadata are stored locally, and a visit is recorded once without recounting.

## Design principles

- Local-first processing.
- No required subscription, cloud infrastructure, external AI API, or dedicated home server in the finished product.
- The owner keeps the collected data.
- Modular, replaceable hardware.
- Low power, affordable manufacturing, and a small footprint.
- Reliable unattended operation.
- Incremental milestones that actually work.
- Prefer measured engineering improvements over extra dependencies or premature abstraction.
- The physical device is the primary product. Every algorithm, database, interface, and dependency has to earn its place by improving that device.

## Two environments

Development stays on a computer. Production inference stays on the camera. Both sides share data formats, model definitions where practical, and evaluation procedures.

```mermaid
flowchart TD
    A[Birds of Play] --> B[Development computer]
    A --> C[Physical camera unit]

    B --> D[Python and PyTorch]
    B --> E[C++ and OpenCV]
    B --> F[Dataset management]

    D --> G[Quantized ML model]
    F --> D

    G --> H[Embedded inference]

    C --> I[Camera and sensors]
    I --> H
    H --> J[Local event storage]
    J --> K[Local web application]
    J --> F

    C --> L[Power management]
    C --> M[Hardware control]
```

| Environment | Role | Main tools |
|---|---|---|
| Development computer | Train, evaluate, experiment, and manage datasets | Python, PyTorch, C++, OpenCV |
| Physical camera | Capture, infer, store events, serve a local UI, manage power and hardware | Embedded runtime, quantized model, local storage |

C++ is for performance-sensitive and embedded components. Python is for machine learning, experimentation, dataset management, and model evaluation. The first web interface stays lightweight.

Do not add Kubernetes, microservices, cloud databases, distributed infrastructure, or a complex frontend without a demonstrated requirement.

## Software modules

Evaluate a modular architecture with these pieces:

1. Camera acquisition
2. Image preprocessing
3. Motion detection
4. Bird detection
5. Species classification
6. Object tracking
7. Event management
8. Image quality assessment
9. Local storage
10. Device configuration
11. Communication
12. Web interface
13. Telemetry and diagnostics
14. Power management
15. Model management

Keep these layers separate:

1. Desktop development and experimentation
2. Machine learning training and evaluation
3. Embedded production inference
4. Hardware-specific functionality
5. User-facing applications

Desktop OpenCV code is not assumed to run on the microcontroller.

## Indoor prototype

The first camera sits against a window and watches an outdoor feeder. Daytime and a stationary camera come first.

### Hardware candidate

Seeed Studio XIAO ESP32-S3 Sense is the candidate board:

- Dual-core 240 MHz
- 8 MB PSRAM and 8 MB flash
- Integrated camera, Wi-Fi, Bluetooth Low Energy, microSD, USB-C, and a battery interface

This choice stays open until camera quality, memory, image quality, and power are measured. An alternative board is allowed if those limits justify it.

### Physical design

- Compact 3D-printed enclosure
- Removable electronics module
- Interchangeable mounting
- Adjustable camera orientation
- Lens hood to reduce window reflections
- Accessible USB-C and microSD
- Room for a later battery
- PETG for early prototypes, ASA as an outdoor candidate
- Target indoor prototype hardware cost below $60, excluding development and manufacturing equipment

### Functional requirements

1. Capture images from a camera.
2. Detect activity in a configurable region of interest.
3. Determine whether a bird is present.
4. Capture a short burst of photographs.
5. Select the highest-quality photograph.
6. Identify the species when confidence is high enough.
7. Reject uncertain classifications.
8. Store photographs and metadata locally.
9. Record a visit once, without recounting the same visit.
10. Provide a lightweight local web interface.
11. Let the user review and correct classifications.
12. Recover automatically from common failures.

## Machine learning

Start with conventional computer vision and compact neural networks. Evaluate MobileNetV2, MobileNetV3 Small, EfficientNet-Lite, lightweight detectors, and other TinyML options.

Vision-language models wait until a benchmark shows a benefit that justifies the compute cost.

Train an initial classifier for about 10 common backyard species, then expand toward 30–50 species common in Wisconsin and Colorado. Include negative examples and unknown-species rejection.

Consider transfer learning, quantization-aware training, INT8 deployment, pruning, ESP-DL, TensorFlow Lite Micro, ONNX for interchange, and hardware-specific inference optimization.

Check training-data sources and commercial licensing before use. Keep incorrectly classified and uncertain images in a review, label, and retrain loop. Split training and evaluation by visit, time period, and camera location where possible.

## Event record

Each observation event should be able to carry:

- Event ID and device ID
- Timestamp
- Species prediction, confidence, and alternative predictions
- Image quality score, bounding box, and track ID
- Visit duration and image location
- Model version
- User-corrected label

Collect what later research needs, and keep storage and processing overhead low.

## Metrics

Set baselines before setting targets. Do not claim accuracy, reliability, or hardware fitness without test data.

Measure:

- Bird detection precision and recall
- Species classification accuracy
- Unknown-species rejection
- False activations per day and missed visits
- Inference latency, memory, storage, and power
- Device uptime
- Recovery from network interruption and power loss

## Roadmap

### Phase 1 — Repository modernization

- Audit the existing source.
- Establish a reproducible build.
- Restore or improve automated testing.
- Simplify unnecessary dependencies.
- Establish recorded-video testing.
- Write an architecture document.

Inspect what actually exists before retaining, refactoring, or retiring anything. Do not rewrite the repository only because a cleaner layout is possible.

The pasted brief listed earlier work that still needs verification: C++ and OpenCV processing, RTSP ingestion, background subtraction, preprocessing, tracking, Kalman filtering, trajectories, MongoDB, UUID object IDs, image and metadata storage, YAML, Docker, CMake, GoogleTest, GitHub Actions, and static analysis.

### Phase 2 — Desktop indoor prototype

- Use a webcam, RTSP camera, or recorded video.
- Detect bird activity.
- Capture and organize observation events.
- Select high-quality photographs.
- Establish a repeatable data-collection pipeline.

Phase 2 is visit capture only, with no species identification. A motion or blob trigger in a configurable region of interest fires a short photo burst plus a short video segment. Photos, video segments, and metadata are stored locally, and a visit is recorded once without recounting.

### Phase 3 — Embedded hardware feasibility

- Acquire and configure the candidate board.
- Test camera quality at realistic distances.
- Measure memory and processing performance.
- Benchmark lightweight inference.
- Test local storage and wireless communication.
- Confirm the hardware choice before extensive development.

### Phase 4 — Embedded AI product

- Deploy quantized bird classification.
- Implement event-based capture and local storage.
- Add device configuration and a lightweight local web interface.
- Design and print the indoor enclosure.

### Phase 5 — Outdoor product

- Weather-resistant enclosure, rechargeable battery, and low-power operation.
- Mechanical or electronic wake-up.
- Solar-charging evaluation and battery temperature protection.
- Environmental testing.
- Remote firmware and model updates.
- Target 30 days of battery life under a defined usage profile, if measurements support it.

### Phase 6 — Advanced research

Explore one capability at a time, and only when justified:

- Individual re-identification
- Multi-camera tracking
- Acoustic and visual sensor fusion
- Autonomous pan-tilt control
- Behavior classification
- Temporal graph neural networks
- Bird interaction networks
- Adaptive observation
- Nesting lifecycle documentation
- Multiple cooperating devices

Wildlife-facing hardware should minimize disturbance. Avoid moving mechanisms near active nests, intrusive lighting, and physical interference.

## Personal skills

The conversation treats the project as a way to build these skills, in this order:

1. Embedded C++ and ESP-IDF
2. Model quantization and optimization
3. Hardware and software integration
4. Power and resource management
5. CAD and 3D printing
6. Real-time operating systems
7. Hardware-in-the-loop testing
8. Sensor fusion
9. Multi-camera tracking
10. Distributed autonomous systems

## Commercial notes

Commercialization stays optional. If small-batch workshop production is considered later, evaluate bill of materials, assembly time, component availability, repeatability, repairability, setup complexity, firmware maintenance, reliability, certification, and dataset or open-source licensing.

Use independently developed code, public information, and appropriately licensed datasets.

## Proposed repository structure

Draft for discussion. Nothing here is implemented by this file.

```text
PLAN.md                 This discussion plan
README.md
AGENTS.md
docs/
  PROJECT_VISION.md
  ARCHITECTURE.md
  HARDWARE.md
  ML_STRATEGY.md
  ROADMAP.md
  BACKLOG.md
desktop/                Webcam, RTSP, or recorded-video visit loop
ml/                     Training, evaluation, datasets, and model export
firmware/               Later embedded inference and device control
web/                    Lightweight local review interface
```

The current desktop demo and the Vercel site stay in place until a reviewed change retires or relocates them. The pasted brief asked for `AGENTS.md` and the docs above after a repository assessment, and asked that useful existing documentation and source be preserved.

## First assignment, before implementation

Do not build the whole system first. The pasted brief asks for:

1. An honest assessment of the existing project
2. A recommended long-term architecture
3. A proposed repository directory structure
4. Components to retain, refactor, or retire
5. A recommended technology stack
6. A hardware feasibility assessment
7. A proposed bill of materials
8. A phased roadmap
9. The five largest technical risks
10. A prioritized backlog for the first 20 hours

Then recommend the smallest end-to-end milestone that fits in about five hours, and wait for review.

## Open decisions

These are the points this plan still needs a discussion to settle:

1. Whether the XIAO ESP32-S3 Sense remains the candidate after a through-window image-quality check.
2. Which pieces of the current repository are retained, and which stay frozen until a later phase.
3. What the first five-hour milestone includes, and what it deliberately leaves out.
4. Whether the documentation set above is created now, or after those decisions are locked.

Decided:

Phase 2 is visit capture only, with no species identification. A motion or blob trigger in a configurable region of interest fires a short photo burst plus a short video segment. Photos, video segments, and metadata are stored locally, and a visit is recorded once without recounting.

The indoor prototype will use duty-cycled camera frame differencing as the initial activity trigger, because a PIR sensor cannot see through glass. The outdoor solar build will use a low-power PIR sensor, such as the AM312, as the preferred always-on wake trigger, with camera frame differencing as the fallback. PIR standby is roughly 21 to 52 times lower power than the camera-based methods.

On the XIAO ESP32-S3 Sense, the PIR approach averages near 3 milliamps and gives weeks of runtime on a 2000 mAh LiPo. Duty-cycled frame differencing at 5-second intervals averages about 64 milliamps, about 1 day on that pack. Continuous camera use averages about 155 milliamps, about 10 hours. A 5–6 W solar panel sustains the PIR setup easily, and the duty-cycled approach on sunny days. It does not sustain the camera-floor approach in shade or winter.
