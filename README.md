# Birds of Play

Birds of Play is a local-first computer vision project. The goal is to follow multiple subjects through a sequence of images. Changing the subject should require a different detector or configuration, while the tracking logic stays the same.

**First milestone** — Run a pretrained detector on a recorded clip. Review the boxes, predicted classes and confidence scores in an annotated video alongside a matching frame log. [Review detection errors](ARCHITECTURE.md#detection-review) before starting tracking.

**Working today** — Read a recording, [run a detector and replay the log](#detect-and-replay) locally. Tracking awaits detection review.

## Start here

- [Current context](CONTEXT.md) — where work stopped, what we measured and what to check next. Start here with a new assistant.
- [Project plan](PLAN.md) — what to build first and what can wait.
- [Architecture](ARCHITECTURE.md#overview) — how observations become tracks, visits and profiles.
- [Data guide](DATA.md#detection-records) — how to trace a prediction back to its original frame.
- [Indoor camera trial](PLAN.md#indoor-mvp) — a separate experiment for capture and storage.

## Where to find the video code

Follow a recording through [frames.py](video/frames.py), [detect.py](video/detect.py) and [render.py](video/render.py). The detector writes predictions once. The renderer reads them back to draw the boxes.

| Folder | What to look for |
| --- | --- |
| [video/](video/) | Application code, including the [YOLOX adapter](video/yolox.py) |
| [tests/video/](tests/video/) | Automated tests and the [clips and saved predictions](tests/video/fixtures/) they use |
| [tools/ml/](tools/ml/) | Model security scans and comparisons of fresh predictions against saved results |
| [tools/ci/](tools/ci/) | Test coverage reports and the PR preview built from saved predictions |

## Read recorded frames

Use Python 3.13 and Git LFS. [pyproject.toml](pyproject.toml) defines the Python package, dependencies and tool settings. Use `python -m pip install .` for the application alone. For development, the editable install below includes Ruff and coverage.py and picks up source edits without reinstalling.

From the repository root on macOS or Linux run

```sh
git lfs pull --include="tests/video/fixtures/frames/numbered.mp4,tests/video/fixtures/detection/ducks.mp4"
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m video.frames tests/video/fixtures/frames/numbered.mp4 --source synthetic --sequence numbered
python -m unittest discover -s tests/video -v
```

Expect ten records numbered 0–9, 200 ms apart. Keep each source and sequence pair tied to one unchanged recording. The reader preserves media timestamps when available. A reported decode failure has a reason. The reader cannot reconstruct frames lost before recording or silently omitted by the decoder.

### Check Python quality

Use the clean video environment above and pip 25.1 or newer. The quality group adds mypy and pip-audit outside the runtime image.

```sh
python -m pip install --only-binary=:all: --group quality
ruff check video tests/video tools
ruff format --check video tests/video tools
mypy video tests/video tools
python -m tools.ci.run_with_coverage
python -m pip list --format freeze --exclude pip --exclude birds-of-play-video > build/deps.txt
pip-audit --strict --no-deps --disable-pip -r build/deps.txt
```

[Ruff](pyproject.toml) checks formatting, Python errors and functions with a McCabe complexity score above 10 (C901). Use `ruff format video tests/video` to apply formatting. mypy checks function bodies even when annotations are incomplete. Coverage reports missing lines and branch exits without enforcing a minimum. For workflow changes, run [actionlint](https://github.com/rhysd/actionlint) from the repository root.

The raw audit reports every advisory and exits nonzero on findings. The [video workflow](.github/workflows/video-tests.yml) warns only for [CVE-2026-137940](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) on Pillow 13.0.0 while no fix is listed. The video code does not use the affected ImageMath division or modulo operations. A published fix, another finding or a failed scan blocks the gate. Revisit this exception before introducing ImageMath.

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

- **Detect** — Omit `--classes` to keep all supported classes. Defaults are `--confidence 0.25` and `--nms 0.45` for same-class overlap suppression.
- **Inspect** — `run.json` records the source and model hashes, settings and frame counts. Each line of `frames.jsonl` links [predictions](DATA.md#detection-records) to a frame. An empty list means no selected boxes. A gap has a reason and null detections.
- **Replay** — Rendering needs only the unchanged clip and log. The silent MP4 requires fixed dimensions and increasing media times. Use a PNG for a single frame with unknown time. Choose new output names for each run to preserve prior results.

See [three example frames](docs/assets/detection/overlay.jpg) alongside the saved predictions. The bottom row illustrates a false detection.

### Choose a detector

The model path selects the **weights**. The `--detector` option selects the **adapter** that reads them. Run `python -m video.detect --help` to see installed choices. Omitting the option uses `yolox`, the built-in adapter for raw YOLOX-S 640 ONNX output with COCO class order.

```sh
python -m video.detect build/clip.mp4 build/yolox_s.onnx build/review \
  --source local --sequence clip --detector yolox \
  --classes person dog car truck bus motorcycle bicycle
```

For compatible retrained weights, change the model path and use a fresh output directory. A different class order or output format needs a matching adapter. Check `detector.adapter` and model settings in `run.json` before comparing runs.

The [selection example](docs/assets/detection/adapter-selection.png) compares the default and explicit YOLOX commands on the same excerpt. A test adapter supplies synthetic results, including one forced failure.

<details>
<summary>Register another detector</summary>

Install only trusted packages in the active environment. An adapter package advertises a unique name in its `pyproject.toml`. The name `yolox` is reserved.

```toml
[project.entry-points."birds_of_play.detectors"]
example = "my_detector:load"
```

With that example package installed, `--detector example` calls `load(model_path, classes=..., confidence=..., nms=...)` once. The factory returns a [Detector](video/detect.py) with two members.

- `settings` is a JSON-compatible dictionary with the model revision, preprocessing, classes and thresholds.
- `predict(image)` receives a PIL image. Return a list of [detections](DATA.md#detection-records) with class, confidence and source-pixel boxes. Return `[]` for no matches. Raise an exception for a failed frame so replay shows a gap.

</details>

### Review a video change

Look for the [preview GIF](docs/assets/detection/replay.gif) in the GitHub Actions comment on a project PR. The left bird loses its box at frame 780. At 840, a patch of ground gets a box. These are known errors in [saved predictions](https://github.com/louisbove84/birds_of_play/issues/29#issuecomment-8135912997). The check verifies replay and rendering. Evaluating a detector requires a separate run with independently reviewed labels.

After setup, run `python -m tools.ci.preview` to rebuild the loop and compare it with the reference. Inspect `build/video-review/` for the GIF, the full-frame comparison and the prediction log. Only these three files go into the 30-day Actions artifact.

The [fixture](tests/video/fixtures/detection/) pairs every twelfth source frame from 720 through 852 of the public Ducks clip with its original YOLOX-S log entry. The 640 × 480 excerpt plays at 3 fps. The cropped GIF pauses on three examples. Frame numbers and timestamps in the log refer to the original recording.

## Required video check

**Frame reader and detection** is one of the five jobs in the [PR Quality Gate](#what-ci-delivers). It checks frame order, source references, gaps and replay of saved predictions. Run the [video tests](#read-recorded-frames) locally with Python 3.13. The suite uses controlled inputs and needs no model weights.

### ML inspection and video wheel

After the code, dependency and video checks pass, CI builds the runtime and runs every [regression case](tests/video/fixtures/regression/) against the installed wheel. Open the Actions summary for results by case.

1. **Verify inputs.** The [shared runner](tools/ml/model_regression.py) checks the clip and model SHA-256 values. [ModelAudit](https://github.com/promptfoo/modelaudit) must complete the ONNX scan without findings before inference starts.
2. **Check repeatability.** Run fresh inference offline in Docker. Check the manifest, frame coverage, dimensions and ordered boxes against the reviewed platform reference. A missing reference, a gap or a difference beyond the case tolerances fails the check.

The [YOLOX-S Ducks case](tests/video/fixtures/regression/yolox_s_ducks.json) expects 24 bird detections across 12 frames of [ducks.mp4](tests/video/fixtures/detection/ducks.mp4). Each box edge may move by at most one pixel and confidence may differ by up to 0.005.

The two platforms gave different scores and coordinates on the same MP4 with the default YOLOX-S CPU settings and `--classes bird`. Each baseline starts at frame zero. The GIF uses the original recording's log, which differs in box count at source frames 720 and 768. Review any baseline change explicitly. These predictions do not measure accuracy against human labels.

To reproduce the inspection, use a clean Python 3.13 environment with the [downloaded model](#detect-and-replay) and Git LFS. Use an empty wheel directory. The scanner environment needs pip 25.1 or newer for dependency groups.

```sh
git lfs pull --include="tests/video/fixtures/detection/ducks.mp4"
python -m pip wheel . --no-deps --wheel-dir build/dist
python -m pip install --only-binary=:all: build/dist/*.whl
python -m venv build/scanner
build/scanner/bin/python -m pip install --only-binary=:all: --group scanner
python -m tools.ml.model_regression tests/video/fixtures/regression/yolox_s_ducks.json \
  --model build/yolox_s.onnx --scanner build/scanner/bin/modelaudit
```

Use `--fetch` in place of `--model build/yolox_s.onnx` to pull the configured Git LFS clip and download the public weights into a temporary directory. Review the URL and hashes first. Use `--image bop-video:local` to test the [Linux image](#run-the-video-pipeline-in-docker) instead of the local wheel.

<details>
<summary>Add a regression case</summary>

1. Copy the example to a new `.json` file directly under `tests/video/fixtures/regression/`. The filename identifies the case in CI. Clip and baseline paths are relative to `tests/video/fixtures/`.
2. Choose an installed detector adapter and compatible public ONNX weights. Pin the HTTPS URL and both SHA-256 values. Set the source and sequence IDs, class list, confidence cutoff, NMS threshold, expected frame count, source dimensions and comparison tolerances. The adapter must record the weights hash, classes, confidence and NMS in its manifest.
3. Store the permitted clip with Git LFS. Review the expected predictions separately. Supply a [Linux x86-64 reference](tests/video/fixtures/detection/yolox-s/ducks/linux-x86_64.jsonl) for CI and a reference for each additional execution platform, such as [Apple silicon](tests/video/fixtures/detection/yolox-s/ducks/macos-arm64.jsonl). Name each file after its platform key plus `.jsonl`. Each line needs a zero-based `frame_index` and the ordered `detections` for that frame.
4. Run the case locally before opening a PR. CI discovers the case automatically. The runner never writes references. Keep at least one detection in the sample so an empty detector cannot pass.

</details>

### Run the video pipeline in Docker

The [Dockerfile](Dockerfile) builds a Linux x86-64 CPU image. It includes the video package and its runtime dependencies. Supply the recording and model at run time. On Apple silicon, Docker needs x86-64 emulation. The container uses the Linux reference even on a Mac.

From the repository root, use Git LFS and the [downloaded weights](#detect-and-replay). Start with an empty output directory.

```sh
git lfs pull --include="tests/video/fixtures/detection/ducks.mp4"
docker build --platform linux/amd64 --target runtime -t bop-video:local .
mkdir -p build/docker-output
docker run --rm --platform linux/amd64 --network none --read-only --tmpfs /tmp \
  --user "$(id -u):$(id -g)" \
  -v "$PWD/tests/video/fixtures/detection/ducks.mp4:/clip.mp4:ro" \
  -v "$PWD/build/yolox_s.onnx:/model.onnx:ro" \
  -v "$PWD/build/docker-output:/results" \
  bop-video:local python -I -m video.detect /clip.mp4 /model.onnx /results/ducks \
  --source commons --sequence ducks --classes bird
```

The example mounts both inputs read-only and writes `run.json` and `frames.jsonl` to `build/docker-output/ducks/`. Expect 12 frames and zero gaps. To render frame zero, repeat the same Docker command with everything after `bop-video:local` replaced by `python -I -m video.render /clip.mp4 /results/ducks /results/first.png --frame 0`.

### What CI delivers

- **Each PR** tests the proposed merge with `main`. The **PR Quality Gate** requires success from all five jobs below. A failure, cancellation or skipped prerequisite prevents a pass. The preview comment is informational.

| Job | What it checks |
| --- | --- |
| Ruff and actionlint | Python errors, complexity, formatting and workflow definitions |
| mypy | Types in video code and tests |
| pip-audit | Resolved runtime, development and quality dependencies |
| Frame reader and detection | Docker tests, branch coverage report and saved replay |
| ML inspection and video wheel | Runtime build, [Trivy](https://github.com/aquasecurity/trivy) scan for fixable high or critical vulnerabilities, model scan and offline inference |

To repeat fresh inference locally, add `--image bop-video:local` to the [inspection command](#ml-inspection-and-video-wheel).

- **Successful pushes to main** keep the exact wheel from the runtime image in Actions artifacts for 30 days. Install the extracted wheel with `python -m pip install path/to/file.whl`. A separate job checks the image ID and publishes `ghcr.io/louisbove84/birds-of-play-video:sha-<full-commit-sha>`. Find the full image name in the Actions summary.
- **PRs and manual runs** do not publish packages. Delivery stops at the registry. Deployment and model promotion still require owner approval.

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
