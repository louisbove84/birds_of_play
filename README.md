# Birds of Play

Birds of Play is a local-first computer vision project. The goal is to follow multiple subjects through a sequence of images. Changing the subject should require a different detector or configuration, while the tracking logic stays the same.

**First milestone** — Run a pretrained detector on a recorded clip. Review the boxes, predicted classes and confidence scores in an annotated video alongside a matching frame log. [Review detection errors](ARCHITECTURE.md#detection-review) before starting tracking.

**Working today** — Read a recording, [run a detector and replay the log](#detect-and-replay) locally. Tracking awaits detection review. The [motion example](#try-the-activity-example) remains separate.

## Start here

- [Current context](CONTEXT.md) — where work stopped, what we measured and what to check next. Start here with a new assistant.
- [Project plan](PLAN.md) — what to build first and what can wait.
- [Architecture](ARCHITECTURE.md#overview) — how observations become tracks, visits and profiles.
- [Data guide](DATA.md#detection-records) — how to trace a prediction back to its original frame.
- [Indoor camera trial](PLAN.md#indoor-mvp) — a separate experiment for capture and storage.

## Read recorded frames

Use Python 3.13 and Git LFS. From the repository root on macOS or Linux run

```sh
git lfs pull --include="tests/video/fixtures/numbered.mp4"
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r video/requirements.txt
python -m video.frames tests/video/fixtures/numbered.mp4 --source synthetic --sequence numbered
python -m unittest discover -s tests/video -v
```

Expect ten records numbered 0–9, 200 ms apart. Keep each source and sequence pair tied to one unchanged recording. The reader preserves media timestamps when available. A reported decode failure has a reason. The reader cannot reconstruct frames lost before recording or silently omitted by the decoder.

## Detect and replay

After the setup above, download the [official YOLOX-S ONNX weights](https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_s.onnx) once. Keep the model, clip and results in the ignored `build/` directory. These commands use the public [Ducks.ogv](https://commons.wikimedia.org/wiki/File:Ducks.ogv) sample by Tvabutzku1234 (CC0).

```sh
mkdir -p build
curl -fL https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_s.onnx -o build/yolox_s.onnx
curl -fL https://upload.wikimedia.org/wikipedia/commons/5/58/Ducks.ogv -o build/Ducks.ogv
python -m video.detect build/Ducks.ogv build/yolox_s.onnx build/ducks --source commons --sequence ducks --classes bird
python -m video.render build/Ducks.ogv build/ducks build/annotated.mp4
python -m video.render build/Ducks.ogv build/ducks build/frame840.png --frame 840
```

- **Detect** — Omit `--classes` to keep all supported COCO classes. Defaults are `--confidence 0.25` and `--nms 0.45` for same-class overlap suppression. A different detector can implement the [adapter interface](video/detect.py). The current CLI loads YOLOX-S.
- **Inspect** — `run.json` records the source and model hashes, settings and frame counts. Each line of `frames.jsonl` links [predictions](DATA.md#detection-records) to a frame. An empty list means no selected boxes. A gap has a reason and null detections.
- **Replay** — Rendering needs only the unchanged clip and log. The silent MP4 requires fixed dimensions and increasing media times. Use a PNG for a single frame with unknown time. Choose new output names for each run to preserve prior results.

See [three example frames](tests/video/fixtures/overlay.jpg) alongside the saved predictions. The bottom row illustrates a false detection.

## Try the activity example

This legacy example is separate from the video pipeline. Its [CI workflow](.github/workflows/build-test.yml) still runs the required `replay` check.

**Separate retirement plan** — Verify a replacement check on a PR and switch the required check before retiring the replay workflow. Remove the old script, test, fixture and related instructions together. Leave the archive untouched.

<details>
<summary>Run the existing motion timing check</summary>

The existing desktop replay tests [optional motion grouping](DATA.md#worked-example) without a camera. It reads hit times and produces intervals. It does not take or save photos.

Run these commands from the repository root with Python 3.10 or later. No extra packages are needed.

```sh
python3 tools/replay.py tests/fixtures/activity.json
python3 -m unittest discover -s tests -v
```

Expect two events, **1,000–3,200 ms** and **6,200–6,500 ms**. These are motion intervals. The input contains no images or subject locations.

</details>

## Contributing

Follow the [scope check](AGENTS.md#check-scope-on-every-task) for every change. Use [PLAN.md](PLAN.md) for sequence, [ARCHITECTURE.md](ARCHITECTURE.md) for responsibilities and [DATA.md](DATA.md) for evidence. Agree on any changes to those decisions before implementation.

Agents can [resume prior work](AGENTS.md#resume-work-with-optional-basic-memory) with optional local memory. The repository and linked issues are sufficient on their own.

The [indoor MVP tracker](https://github.com/louisbove84/birds_of_play/issues/6) covers the separate camera trial.

### Hand off work to an agent

Open the [task template](.github/ISSUE_TEMPLATE/agent-task.md) or use an existing PR. In Cursor or Codex, replace `N` with the issue or PR number and send one of these prompts.

- **I’ll review and merge** — “Take PR #N in `agent-ready` mode. Use its branch, address the requested changes, run the checks and post a screenshot or short video. Leave it open for me.”
- **The agent may finish** — “Take issue #N in `agent-finish` mode. Follow AGENTS.md. Post visual proof. Merge and verify closure only if the whole task qualifies. Otherwise tell me what needs my attention.”

Either prompt works for an issue or a PR. A handoff without a mode defaults to human review. The [eligibility guide](AGENTS.md#who-needs-to-be-involved) explains when the owner stays involved.

### Legacy demo

The [legacy web demo](https://birds-of-play.vercel.app/) shows results from an earlier desktop experiment.
