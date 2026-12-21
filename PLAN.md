# Birds of Play overall plan

PLAN.md records decisions and sequencing only: what was decided, in what order, and which milestones follow. [ARCHITECTURE.md](ARCHITECTURE.md) is the single source of truth for how the system is built. Any technical detail here is a link or reference, not a restatement.

Working structure for discussion. This file does not approve implementation. Wait for review before major changes.

## Purpose

Birds of Play is a long-term, local-first wildlife observation project.

The initial product is a small, affordable, 3D-printed camera that can detect, photograph, and document backyard birds. Species identification comes after visit capture.

The first prototype operates indoors, looking through a window at an outdoor feeder. The eventual product is a self-contained outdoor unit for feeders, birdhouses, and other observation locations.

Longer-term research may include individual bird identification, behavior, autonomous camera control, and observation of nesting families.

This is primarily an engineering and personal development project, with optional commercialization. Time budget is about 3–5 hours per week.

## Living product target

This target is open. It describes what an end user would want, and it will be refined from user feedback. It is not a frozen scope.

An end user would want a live view of the feeder now. A today view would list who has visited. Species names can come later. The visit list and visit drill-down ship without them. From a visit, the user can choose to open that visit, or see the visit history and the last-visit time. Clip playback is part of this longer-term target. The experience should be tested and evolved with real users, including the owner's kids.

Phase 2 is the first slice of this target. It is visit capture only. How capture, storage, and the local interface work is defined in [ARCHITECTURE.md](ARCHITECTURE.md).

## Design principles

- Local-first processing.
- No required subscription, cloud infrastructure, external AI API, or dedicated home server in the finished product.
- The owner keeps the collected data.
- Modular, replaceable hardware.
- Low power, affordable manufacturing, and a small footprint.
- Reliable unattended operation.
- Incremental milestones that actually work.
- Prefer measured engineering improvements over extra dependencies or premature abstraction.
- The physical device is the primary product. Every later addition has to earn its place by improving that device.

## Two environments

Development stays on a computer. Production stays on the camera. The development machine trains and evaluates. It is outside the camera loop. How those roles are built is defined in [ARCHITECTURE.md](ARCHITECTURE.md).

Do not add hosted infrastructure or a complex frontend without a demonstrated requirement.

## Indoor prototype

The first camera sits against a window and watches an outdoor feeder. Daytime and a stationary camera come first.

Whether the XIAO ESP32-S3 Sense remains the candidate is still open, pending a through-window image-quality check. An alternative board is allowed if that check, or later measurements, justify it.

The indoor prototype should be compact, serviceable, and inexpensive to build. The cost target stays below $60 for prototype hardware, excluding development and manufacturing equipment. Enclosure and mounting choices follow measurement, not a locked parts list.

What the prototype must do is the Phase 2 decision below.

## Machine learning

Species identification is out of Phase 2. Later training stays on the development machine. Model choices, training method, and licensing checks are implementation details and belong in [ARCHITECTURE.md](ARCHITECTURE.md) once they are decided.

The future feedback loop for species identification is a decided item below. Phase 2 has no model.

## Metrics

Set baselines before setting targets. Do not claim accuracy, reliability, or hardware fitness without test data.

Later phases should measure detection quality, missed visits, false activations, resource use, uptime, and recovery. Species accuracy matters only after identification is in scope.

## Roadmap

The order is:

1. Fresh start. Keep only the existing Vercel deployment setup. Do not carry the old codebase or archived files forward.
2. Phase 2 visit capture, the first slice of the living product target.
3. Embedded hardware feasibility, after the through-window check.
4. Embedded product work, once the hardware choice is confirmed.
5. Outdoor product, including the outdoor wake decision.
6. Advanced research, one capability at a time, and only when justified.

Wildlife-facing hardware should minimize disturbance.

## Personal skills

The project is also a way to build skills over time, starting with the hardware and software needed for the camera, and only later with research topics. The order of learning follows the roadmap.

## Commercial notes

Commercialization stays optional. If small-batch production is considered later, decide from cost, assembly, reliability, and licensing evidence. Use independently developed code and appropriately licensed datasets.

## Documents

`PLAN.md` owns decisions and sequencing. [ARCHITECTURE.md](ARCHITECTURE.md) owns how the system is built. Other documents are not created by this plan until the open documentation decision is settled.

## Proposed agent skills

These four skills are proposals. They are not implemented yet.

The idea-to-merged-code loop needs four core skills:

1. Scope an issue. Turns a raw idea into a bounded task with acceptance criteria.
2. Implement an issue. Writes code against that scope and opens the pull request.
3. Fix CI. Reads a failing check and patches it without expanding scope.
4. Review a change. Walks the diff for interface breaks and missing tests.

Each of the four skills will live as its own folder under `.cursor/skills`, with a `SKILL.md` that states the outcome and the boundaries. The skill files will not hardcode commands or file paths.

## Open decisions

These are the points this plan still needs a discussion to settle:

1. Whether the XIAO ESP32-S3 Sense remains the candidate after a through-window image-quality check.
2. What the first five-hour milestone includes, and what it deliberately leaves out.
3. Whether the documentation set above is created now, or after those decisions are locked.

## Decided

Start fresh. Retain nothing from the old codebase or archived files. The only thing carried over is the existing Vercel deployment setup.

Phase 2 is visit capture only, with no species identification. An activity trigger starts a short photo capture. The MVP stores photos and metadata only. MVP storage is on-device, on the microSD card. A visit is recorded once without recounting. Video clip storage is deferred to a later phase. How capture and storage work is defined in [ARCHITECTURE.md](ARCHITECTURE.md).

The indoor prototype uses a camera-based activity check, because a motion sensor cannot see through glass. The outdoor solar build prefers a low-power motion sensor, with the camera-based check as the fallback. The outdoor choice is preferred because the motion sensor uses much less power. How the wake layer is built is defined in [ARCHITECTURE.md](ARCHITECTURE.md).

Daily data sync supports the future species-identification feedback loop. Once a day, the development machine pulls new visit records and label corrections from the camera. The camera does not accept inbound pushes. How that sync works is defined in [ARCHITECTURE.md](ARCHITECTURE.md).
