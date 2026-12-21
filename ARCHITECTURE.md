# Birds of Play architecture

This file is the single source of truth for the pipeline. `PLAN.md` links here and does not restate it.

The pipeline has four stages on the camera: Capture, Detect, Act, and Serve. The development machine sits outside that loop. It trains and exports quantized models. It does not capture, detect, or serve visits.

```mermaid
flowchart LR
    subgraph camera [Camera]
        Capture[Capture]
        Detect[Detect]
        Act[Act]
        Serve[Serve]
        Capture --> Detect
        Detect --> Act
        Act --> Serve
    end

    subgraph dev [Development machine, outside the loop]
        Train[Train and export quantized models]
    end

    Train -.->|exported model, later phases| Detect
```

## Capture

The camera grabs frames on a timer or on a trigger.

## Detect

Detect is the cheap wake layer. The indoor prototype uses camera frame differencing, because a PIR sensor cannot see through window glass. The later outdoor solar build uses a PIR sensor, such as the AM312, as the preferred always-on wake trigger, with camera frame differencing as the fallback. Swapping the wake source does not require a redesign of the rest of the pipeline.

## Act

When Detect fires inside a configurable region of interest, Act captures a short photo burst. Phase 2 is visit capture only. It does not identify species.

Photos are stored as files in a folder on the microSD card. SQLite stores the file path and the visit metadata. Binary image data is not stored in SQLite. Act logs one visit event and does not recount the same visit.

Video clip storage is deferred to a later phase. The MVP stores photos and metadata only.

## Serve

Serve is the local web app. It provides a live stream, today's visit list, and a per-visit drill-down. Clip playback belongs to the longer-term product target. Clips are not MVP storage.

## Storage

Images are plain files on the SD card. Each SQLite row stores the image path plus the visit metadata. SQLite does not store binary blobs.

## Feedback loop

Phase 2 has no model. The feedback loop is for later species-identification training.

Serve includes a lightweight review step. A user confirms or corrects a detection, and those labels accumulate. Once a day, a scheduled job on the development machine pulls new visit records and label corrections since the last sync from the camera's one read-only endpoint into a staging folder for the next training run. The camera accepts no inbound pushes. Photos stay referenced by path and are pulled on demand at retrain time.
