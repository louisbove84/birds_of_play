# Birds of Play

Build a small, 3D-printed camera that lets a family follow visits to a backyard feeder. Start indoors with a fixed camera looking through a window in daylight.

## Indoor MVP

**Capture first.** Each timer wake starts a short photo burst. Saving the photos requires no motion or bird detection.

1. **Save one burst.** Keep the JPEGs and one `event.json` together on microSD. Reopen the record and photos after a restart.
2. **Check the view through glass.** Measure image quality, capture time, memory use and storage per burst. Review empty frames and missed arrivals.
3. **Demonstrate offline capture.** Photograph a real feeder visit. Confirm that saving continues during a Wi-Fi outage.

- **Optional motion filtering.** Try frame comparisons or grouping only if measurements show a problem they could solve.
- **Local control.** The owner controls the data. Capture and storage require no subscription, cloud service, external AI API or dedicated home server.

## How we count visits

Once capture works, add one capability at a time. Several bursts can show the same visit.

1. **Bird presence.** Check the saved images for a bird, an empty feeder or an unclear view.
2. **Occupancy.** Count one visit from confirmed presence until the feeder is confirmed empty. Keep the same visit open when a bird sits still or another bird joins it.
3. **Individual tracks.** Follow each visible bird within that visit. Record when each track starts and ends.
4. **Returning birds.** Optionally explore matching an individual across visits. Leave identity unknown when the evidence is insufficient.

See the [occupancy tracker](ARCHITECTURE.md#occupancy-tracker) for the counting rules and a two-bird example.

## After the MVP works

- **Repository cleanup.** Remove the entire `archive/` directory.
- **Local review.** Let the family browse saved bursts, open the best photo and see visits once tracking is available. Saved video clips come later.
- **Species identification.** Add predictions and let the owner correct them. When enabled, a development computer pulls new records and corrections daily for training.
- **Outdoor camera.** Build a self-contained unit for feeders and birdhouses. Prefer a motion sensor to wake the solar-powered camera, with camera-based detection as the fallback.

## Project references

- [Indoor MVP tracker](https://github.com/louisbove84/birds_of_play/issues/6) — tasks and results
- [Architecture](ARCHITECTURE.md) — how the camera works
- [Activity data](DATA.md) — saved bursts and optional motion replay
