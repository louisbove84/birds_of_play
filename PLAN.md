# Birds of Play overall plan

This document records product decisions and sequencing. [Architecture](ARCHITECTURE.md) describes how the camera should work. Each phase requires separate implementation and evidence. The roadmap alone does not authorize a rollout.

## Purpose

Build an affordable, serviceable, 3D-printed wildlife camera that a family can use to follow activity at a backyard feeder. Start indoors, with a fixed camera looking through a window in daylight. Work toward a self-contained outdoor module for feeders and birdhouses.

The project is for engineering practice and personal use. Budget about 3–5 hours a week. Commercialization remains optional.

## Living product target

A family member can open today's activity, inspect the best photo from a burst and find the previous event. Test the experience with the family, including children. Make uncertain results visible. Add species history once identification is measured. Live view depends on available power. Clip playback can wait.

## Design principles

- The owner controls the data. Core operation needs no subscription, external AI API, cloud service or dedicated home server.
- Keep capture and storage on the camera. The development computer can replay recordings, evaluate changes and later train models.
- Keep indoor hardware below $60, excluding development and manufacturing equipment. Record actual costs before selecting parts.
- Prefer replaceable parts, low power and reliable unattended operation. Measure improvements before adding dependencies.
- Keep the old Vercel demo separate. Leave archived code out of the new runtime.
- Minimize wildlife disturbance. Do not modify an occupied nest for testing.

## Roadmap

| Phase | Deliverable | Evidence required to advance |
| --- | --- | --- |
| 1. Repository reset | Active instructions, scoped tasks and honest CI | Replay checks run from a clean checkout. A broken check fails the job. |
| 2. Camera feasibility | A through-window trial on a candidate board | Save sample images, costs, timing and memory readings. Record a keep, adjust or replace decision with reasons. Repeat if evidence is insufficient. |
| 3. Activity capture | Group motion into events and save photo bursts locally | Replay a known sequence, observe a daylight run independently, compare misses and false triggers, and recover completed records after offline use and a restart. |
| 4. Local review | Browse activity and open a photo on the local network | A family member can find an event and correct its label offline. Check access controls, full storage and capture during viewing. |
| 5. Identification | Optional on-device species predictions | Evaluate held-out visits, unknown birds and non-bird examples. Report per-class errors, latency and memory before enabling predictions. |
| 6. Outdoor operation | Weather protection and measured battery or solar operation | Record active and sleeping current, trigger misses, environmental limits and recovery during an outdoor trial. |
| 7. Research | One experiment at a time | Compare against a baseline and explain what the family or wildlife observer gains. |

## Next five hours

Run the [camera feasibility protocol](EVALUATION.md). The XIAO ESP32-S3 Sense is a candidate. Test the actual sensor and feeder distance before choosing a board. Skip the enclosure, model, database, dashboard, battery and solar work for this trial.

## Open decisions

- Which lens, mounting distance and board produce usable photographs within budget?
- What activity thresholds and quiet interval work at this window? Set targets after recording a baseline.
- Does local browsing justify an index such as SQLite? Measure on the selected hardware.
- What wake source and viewing schedule fit the outdoor energy budget?

## Longer term

Explore individual identification, behavior, autonomous observation and nesting histories after the basics work. Assess licensing, assembly time, repair cost and support needs before considering sales. Use independently developed code and appropriately licensed data and models.

[Agent instructions](AGENTS.md) cover contributions and review. [Event data](DATA.md) and [evaluation](EVALUATION.md) describe the two contracts used in testing. Record a hardware bill of materials when the board decision is supported by measurements.
