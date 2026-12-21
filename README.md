# Birds of Play

A local-first camera for watching birds at a backyard feeder through a window.

## Start here

- **Project scope** — [Indoor MVP and later work](PLAN.md).
- **Hardware** — [Window trial and results](https://github.com/louisbove84/birds_of_play/issues/7) for when the camera is available.
- **Camera design** — [Wake, capture and detection](ARCHITECTURE.md#wake-capture-and-detection).
- **Activity grouping** — [Follow a recording hit by hit](DATA.md#worked-example).

## Try the activity example

The replay works without a camera. Run these commands from the repository root with Python 3.10 or later. No extra packages are needed.

```sh
python3 tools/replay.py tests/fixtures/activity.json
python3 -m unittest discover -s tests -v
```

Expect two events, **1,000–3,200 ms** and **6,200–6,500 ms**. This synthetic recording checks event timing only. Camera performance is untested.

## Contributing

Read the [project instructions](AGENTS.md). The [indoor MVP tracker](https://github.com/louisbove84/birds_of_play/issues/6) links the work and test results.

The [legacy web demo](https://birds-of-play.vercel.app/) shows results from an earlier desktop experiment.
