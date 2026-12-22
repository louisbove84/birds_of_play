# Birds of Play

Build a small, 3D-printed camera that lets a family follow visits to a backyard feeder. Start indoors with a fixed camera looking through a window.

## Indoor MVP

- **Watch the feeder in daylight.** Use the camera to detect activity through the glass.
- **Capture motion.** Group related motion into events and take a short burst of photos for each event.
- **Save locally.** Keep the photos and one JSON record per event on the camera’s microSD card. The owner controls the data.
- **Work offline.** Capture and storage require no subscription, cloud service, external AI API or dedicated home server.

Species identification and saved video clips come later.

## How we count visits

1. **Occupancy first.** Count one visit from confirmed presence until the feeder is confirmed empty. Keep the same visit open when a bird sits still or another bird joins it.
2. **Individual tracks next.** Follow each visible bird within that visit. Record when each track starts and ends.
3. **Returning birds later.** Explore matching an individual across visits. Leave identity unknown when the evidence is insufficient.

See the [occupancy tracker](ARCHITECTURE.md#occupancy-tracker) for the counting rules and a two-bird example.

## After the MVP works

- **Repository cleanup.** Remove the entire `archive/` directory.
- **Local review.** Let the family browse today's visits, open the best photo from a burst and look back at earlier events.
- **Species identification.** Add predictions and let the owner correct them. When enabled, a development computer pulls new records and corrections daily for training.
- **Outdoor camera.** Build a self-contained unit for feeders and birdhouses. Prefer a motion sensor to wake the solar-powered camera, with camera-based detection as the fallback.

## Project references

- [Indoor MVP tracker](https://github.com/louisbove84/birds_of_play/issues/6) — tasks and results
- [Architecture](ARCHITECTURE.md) — how the camera works
- [Activity data](DATA.md) — how to read an event
