# Birds of Play

Build a general-purpose tracker that follows objects through a camera’s field of view. The same tracking logic should work for birds, cattle, vehicles and people. Each application can choose its own detector and settings.

Every track should lead back to the observations that produced it. That lets us investigate mistakes, recognize returning objects and train better models from reviewed examples.

## What we’re building

1. **Detect objects.** Record where each object appears in a frame. Keep a reference to the source image, the detection score and the model version.
2. **Track movement.** Assign a track ID and log the object’s path from first to last sighting. Keep following it if it stops. Mark gaps where the camera loses sight of it.
3. **Extract visual features.** Select clear views from each track. Compare the whole object first, then test whether matching smaller regions improves recognition.
4. **Recognize returns.** Compare new tracks with existing profiles. Prefer a duplicate profile to an incorrect merge. Preserve the original tracks so later evidence can correct a match.
5. **Improve the models.** Trace predictions back to the frames and crops that produced them. Review labels, assemble training and evaluation sets, and compare candidate models against the current baseline.

## Build first

Start offline with [two objects in a saved sequence](ARCHITECTURE.md#first-offline-tracking-test). Feed synthetic bounding boxes directly to the tracker. An interrupted run should reproduce the same paths and IDs as an uninterrupted run. This isolates tracking errors before we introduce a detector.

Then connect recorded video, evaluate recognition across separate appearances and add live processing incrementally. Today’s [motion replay](README.md#try-the-activity-example) checks timing only.

## How the models improve

Keep [original observations, predictions and reviewed labels](ARCHITECTURE.md#from-a-frame-to-a-training-example) linked but separate. A corrected box can train the detector even when the object's identity is unknown. Training the recognition model requires evidence of which views show the same individual.

For [re-identification](ARCHITECTURE.md#user-content-re-identification), compare DINOv3 Small, the preferred candidate, with DINOv2 Small, the baseline. Use the same retained images for both. Favor the model that recognizes more returns within the agreed limit on false matches.

The [ML pipeline](ARCHITECTURE.md#user-content-open-part-5) covers detector and encoder evaluation, optional knowledge distillation, deployment and rollback. The owner initially approves each model change. Automatic deployment remains an option once evaluation has proved reliable.

## How we count visits

A track follows one object. A visit measures occupancy of a region. Two objects passing through together can produce two tracks and one visit. Counting visits and [analyzing behavior](ARCHITECTURE.md#user-content-open-part-6) are optional uses of the tracking data.

## Deployment

Prefer local processing. Distribute work across [compatible environments](ARCHITECTURE.md#workload-placement) as resources and data permissions allow. Support [four processing priorities](ARCHITECTURE.md#processing-priorities) as the platform grows.

<a name="indoor-mvp"></a>

## Separate camera experiment

<details>
<summary>Indoor MVP and follow-up work</summary>

Tracking development can proceed without this hardware. Each timer wake starts a short photo burst. Saving the photos requires no motion or subject detection.

1. **Save one burst.** Keep the JPEGs and one `event.json` together on microSD. Reopen the record and photos after a restart.
2. **Check the view through glass.** Measure image quality, capture time, memory use and storage per burst. Review empty frames and missed arrivals.
3. **Demonstrate offline capture.** Photograph a real feeder visit. Confirm that saving continues during a Wi-Fi outage.

- **Optional motion filtering.** Try frame comparisons or grouping only if measurements show a problem they could solve.
- **Local control.** The owner controls the data. Capture and storage require no subscription, cloud service, external AI API or dedicated home server.

### After the MVP works

These follow-ups belong to the camera project and can proceed independently of the shared tracker.

- **Repository cleanup.** Remove the entire `archive/` directory.
- **Local review.** Let the family browse saved bursts, open the best photo and see visits once tracking is available. Saved video clips come later.
- **Learn from review.** A development computer can pull approved data and corrections daily when enabled.
- **Optional classification.** A class label can enrich a sighting. It cannot establish individual identity.
- **Outdoor camera.** Build a self-contained unit for feeders and birdhouses. Prefer a motion sensor to wake the solar-powered camera, with camera-based detection as the fallback.

See the [indoor MVP tracker](https://github.com/louisbove84/birds_of_play/issues/6) and [window trial](https://github.com/louisbove84/birds_of_play/issues/7) for hardware tasks and results.

</details>
