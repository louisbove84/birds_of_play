# Birds of Play

Build a small, 3D-printed camera that lets a family see which birds visit a backyard feeder and which ones return. Start indoors with a fixed camera looking through a window in daylight.

## Indoor MVP

**Capture first.** Each timer wake starts a short photo burst. Saving the photos requires no motion or bird detection.

1. **Save one burst.** Keep the JPEGs and one `event.json` together on microSD. Reopen the record and photos after a restart.
2. **Check the view through glass.** Measure image quality, capture time, memory use and storage per burst. Review empty frames and missed arrivals.
3. **Demonstrate offline capture.** Photograph a real feeder visit. Confirm that saving continues during a Wi-Fi outage.

- **Optional motion filtering.** Try frame comparisons or grouping only if measurements show a problem they could solve.
- **Local control.** The owner controls the data. Capture and storage require no subscription, cloud service, external AI API or dedicated home server.

## How we count visits

Once capture works, use two models on saved photos. The detector finds animals. The re-identification model helps recognize individuals across visits.

1. **Detect birds.** Use boxes in the feeder region to decide whether it is occupied, empty or unclear.
2. **Count visits.** One [visit](ARCHITECTURE.md#user-content-occupancy-tracker) lasts until the feeder is confirmed empty, even if a bird sits still or another joins.
3. **Track individuals.** Follow each bird’s path within the visit, recording first and last sightings.
4. **Recognize returns.** Compare tracks with [verified examples](ARCHITECTURE.md#user-content-re-identification). Leave uncertain identities unknown. A return after departure starts a new visit.

## After the MVP works

- **Repository cleanup.** Remove the entire `archive/` directory.
- **Local review.** Let the family browse saved bursts, open the best photo and see visits once tracking is available. Saved video clips come later.
- **Learn from review.** The owner verifies labels and approves each model change. A development computer can pull approved data and corrections daily when enabled.
- **Optional species identification.** A species name can enrich a sighting. It cannot establish individual identity.
- **Outdoor camera.** Build a self-contained unit for feeders and birdhouses. Prefer a motion sensor to wake the solar-powered camera, with camera-based detection as the fallback.

## Project references

- [Indoor MVP tracker](https://github.com/louisbove84/birds_of_play/issues/6) — tasks and results
- [Architecture](ARCHITECTURE.md) — how the camera works
- [Activity data](DATA.md) — saved bursts, individual sightings and optional replay
