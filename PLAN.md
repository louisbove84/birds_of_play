# Birds of Play

Build a reusable tracking pipeline that runs offline. Start with saved observations so tracking can be tested independently of camera hardware and detector accuracy.

## Build first

Follow multiple subjects in one sequence. Keep a stationary subject on its path, distinguish missing observations from empty frames and recover consistently after interruption. The [first offline test](ARCHITECTURE.md#first-offline-tracking-test) describes the expected result.

## How we count visits

A track follows one subject. A visit measures continuous occupancy of a region. Two subjects passing through together can produce two tracks and one visit. Tracking also works without a region or visit counter.

## Build on reliable tracks

1. **Connect image sources.** Use the same observation format for detections from recorded video and image sequences. Add live processing incrementally.
2. **Recognize returns.** [Discover profiles](ARCHITECTURE.md#user-content-re-identification) without requiring prior enrollment. Prefer duplicate profiles over false merges. Keep original observations so new evidence can revise earlier links. Real-world identification is optional.
3. **Analyze behavior.** Summarize activity, learn routines and associations, and flag deviations. Support user-defined behaviors alongside automatic discovery. Defer prediction and application-specific interfaces.

## Deployment

Prefer local processing. Distribute work across [compatible environments](ARCHITECTURE.md#workload-placement) as resources and data permissions allow. Support [four processing priorities](ARCHITECTURE.md#processing-priorities) as the platform grows.

## Indoor MVP

**Separate capture experiment.** Tracking development can proceed without this hardware. Each timer wake starts a short photo burst. Saving the photos requires no motion or subject detection.

1. **Save one burst.** Keep the JPEGs and one `event.json` together on microSD. Reopen the record and photos after a restart.
2. **Check the view through glass.** Measure image quality, capture time, memory use and storage per burst. Review empty frames and missed arrivals.
3. **Demonstrate offline capture.** Photograph a real feeder visit. Confirm that saving continues during a Wi-Fi outage.

- **Optional motion filtering.** Try frame comparisons or grouping only if measurements show a problem they could solve.
- **Local control.** The owner controls the data. Capture and storage require no subscription, cloud service, external AI API or dedicated home server.

## After the MVP works

These follow-ups belong to the camera project. They do not gate the shared tracker.

- **Repository cleanup.** Remove the entire `archive/` directory.
- **Local review.** Let the family browse saved bursts, open the best photo and see visits once tracking is available. Saved video clips come later.
- **Learn from review.** The owner verifies labels and initially approves each model change. Automatic deployment can be enabled later once the evaluation process has proved reliable. A development computer can pull approved data and corrections daily when enabled.
- **Optional classification.** A class label can enrich a sighting. It cannot establish individual identity.
- **Outdoor camera.** Build a self-contained unit for feeders and birdhouses. Prefer a motion sensor to wake the solar-powered camera, with camera-based detection as the fallback.

## Project references

- [Indoor MVP tracker](https://github.com/louisbove84/birds_of_play/issues/6) — tasks and results
- [Architecture](ARCHITECTURE.md) — tracking pipeline and optional camera input
- [Activity data](DATA.md) — observations, identifiers and motion replay
