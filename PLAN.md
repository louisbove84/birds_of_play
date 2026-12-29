# Birds of Play

Build a general-purpose tracker that follows objects through a camera’s field of view. The same tracking logic should work for birds, cattle, vehicles and people. Each application can choose its own detector and settings.

Every track should lead back to the observations that produced it. That lets us investigate mistakes, recognize returning objects and train better models from reviewed examples.

## Build first

**First use case** — Detect vehicles, people and dogs in recorded street footage. Review each class separately, including different vehicle types. Keep the class selection configurable so the same pipeline can serve other applications.

**Run one pretrained detector offline on a short recorded clip.** Check what the model sees in each frame, including objects that stop moving. Produce two outputs from the same predictions.

1. **Annotated video** showing a bounding box, predicted class and confidence for each selected detection.
2. **A detection log** linking those predictions to the [original frames and model settings](DATA.md#detection-records), including frames with no detections or failed processing.

Stop for the [detection review](ARCHITECTURE.md#detection-review). The owner reviews the errors and decides whether to proceed to tracking. Keep the original clip and predictions so we can test tracking against the same evidence later.

Start fresh. Leave the [old motion replay](README.md#try-the-activity-example) and previous tracking prototype out of this build.

## What we’re building

| Stage | What we should be able to show |
| --- | --- |
| 1. Detect and log | Pick a frame and trace every displayed class, score and box to its saved prediction. |
| 2. Track movement | Link boxes into paths with temporary IDs. Follow a stopped object and mark gaps. Compare paths using reviewed boxes and detector output on the same clip. |
| 3. Extract visual features | Retrieve clear crops from a track. Compare whole objects, then test whether matching smaller regions helps. |
| 4. Recognize returns | Link separate appearances to a profile. Prefer duplicates to false merges and preserve the evidence to revise matches. |
| 5. Improve models | Reproduce a training set from reviewed examples and compare a candidate with the baseline on held-out data. |

## How the models improve

Collect corrections from the first stage. Keep [original observations, predictions and reviewed labels](ARCHITECTURE.md#from-a-frame-to-a-training-example) linked but separate. A corrected box can train the detector even when the object's identity is unknown. Training the recognition model requires evidence of which views show the same individual.

For [re-identification](ARCHITECTURE.md#user-content-re-identification), compare DINOv3 Small, the preferred candidate, with DINOv2 Small, the baseline. Use the same retained images for both. Favor the model that recognizes more returns within the agreed limit on false matches.

The [ML pipeline](ARCHITECTURE.md#user-content-open-part-5) covers detector and encoder evaluation, optional knowledge distillation, deployment and rollback. The owner initially approves each model change. Automatic deployment remains an option once evaluation has proved reliable.

## How we count visits

A track follows one object. A visit measures occupancy of a region. Two objects passing through together can produce two tracks and one visit. Counting visits and [analyzing behavior](ARCHITECTURE.md#user-content-open-part-6) are optional uses of the tracking data.

## Deployment

Prefer local processing. Distribute work across [compatible environments](ARCHITECTURE.md#workload-placement) as resources and data permissions allow. Support [four processing priorities](ARCHITECTURE.md#processing-priorities) as the platform grows.

### Camera recording

**Use standalone MediaMTX for camera streams, recording and playback.** Birds of Play owns detection, tracking and learning. In the [recorder comparison](https://github.com/louisbove84/birds_of_play/issues/47#issuecomment-8161253208), MediaMTX preserved the same frames as OpenNVR with less memory and CPU. We can revisit OpenNVR if we need its operator interface.

Keep Stage 1 offline. Existing video files need no recorder. When we connect cameras, feed [completed segments](ARCHITECTURE.md#how-camera-recordings-enter-the-pipeline) through the same detector first. Verify frame references and gaps across reconnects before adding real-time processing.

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
