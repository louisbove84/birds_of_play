# Product brief

Birds of Play is a long-term, local-first wildlife observation project. The eventual device should detect, photograph, and document backyard birds without a required subscription, cloud service, external AI API, or home server.

## Near-term product

The first useful system records a visit:

1. Watch a configured region of interest.
2. Detect activity.
3. Save a short burst of photographs.
4. Keep the photographs and a small JSON event record on local storage.

Species identification, a local review page, and embedded hardware come after that loop produces real visits.

## Constraints

- Customer ownership of collected data
- Daytime and a stationary camera first
- Incremental milestones that can be verified
- Desktop Python for training and evaluation
- C++ for runtime and later embedded work
- No Kubernetes, microservices, or required cloud database

## Hardware stance

The Seeed XIAO ESP32-S3 Sense is a candidate learning board, not a locked product choice. Camera quality through a window has to be measured before the enclosure or firmware is designed around it.

## Out of scope for the restart

Individual re-identification, pan-tilt control, multi-camera tracking, nesting studies, and outdoor battery products wait until the visit loop and agent workflow are working.
