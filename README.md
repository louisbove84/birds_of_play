# Birds of Play

A local-first wildlife camera for watching a backyard feeder through a window.

**Can a small USB-powered camera consistently capture a useful photo through the glass?**

- **In this repo** — the camera design, a desktop activity replay and an earlier web demo.
- **Next** — test the camera and lens at the actual feeder distance.
- **Pending** — camera firmware, a species model and field results.

## Start here

1. Read the [roadmap](PLAN.md) and [camera design](ARCHITECTURE.md).
2. Run the [window test](EVALUATION.md#first-five-hours) before choosing a board or printing a case.
3. Follow the [worked example](DATA.md#worked-example) to see how motion becomes an event.

## Try the activity example

Run both commands from the repository root with Python 3.10 or later. No extra packages are needed.

```sh
python3 tools/replay.py tests/fixtures/activity.json
python3 -m unittest discover -s tests -v
```

Expect **two activity events**. This synthetic example checks timing and grouping. It cannot tell you how many birds visited or how well the camera sees through glass.

## Project boundaries

- **Camera** — capture and store photos locally without a subscription, internet access or a second computer. The camera will serve its own local interface.
- **[Legacy web demo](https://birds-of-play.vercel.app/)** — the sample figures come from an earlier desktop experiment. The `archive/` tree preserves that work.
- **Contributing** — read the [project instructions](AGENTS.md) and use GitHub Issues for the backlog.
