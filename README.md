# Birds of Play

A local-first wildlife camera for watching a backyard feeder through a window. The first question is whether a small USB-powered camera can consistently capture a useful photograph through the glass.

**Status** · Hardware evaluation is next. This repository contains the design, a desktop activity replay check and an earlier web demo. No camera firmware, species model or field results have shipped.

## Start here

1. Read the [roadmap](PLAN.md) and [camera design](ARCHITECTURE.md).
2. Run the [window test](EVALUATION.md) before committing to a board or printing a case.
3. Use [recorded observations](DATA.md) to check how bursts of motion become events.

## Try the activity example

From the repository root, with Python 3.10 or later and no additional packages installed, run

```sh
python3 tools/replay.py tests/fixtures/activity.json
python3 -m unittest discover -s tests -v
```

The synthetic example produces **two activity events**. It exercises timing and grouping only. It cannot tell you how many birds visited or how well a camera sees through glass.

## Project boundaries

- The device should capture and store photographs without a subscription, internet access or a second computer.
- The [legacy web demo](https://birds-of-play.vercel.app/) shows an earlier desktop experiment. Its sample figures are historical. The new camera will serve its own local interface.
- The `archive/` tree preserves that history. Follow the current [contribution guidance](AGENTS.md) for new work. Use GitHub Issues for the backlog.
