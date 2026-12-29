"""Scan YOLOX-S and check the installed wheel on the public Ducks excerpt."""

import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

from tests.video.detection_regression import compare_detections
from tests.video.onnx_security import scan_onnx

FIXTURE = Path(__file__).parent / "fixtures" / "detection"
MODEL_SHA = "c5c2d13e59ae883e6af3b45daea64af4833a4951c92d116ec270d9ddbe998063"
CLIP_SHA = "fa443bb77c3c81ad542c49a4bf8f09805d4e1f232be8e09270dfcfc5891a579d"
FRAMES = 12
BASELINES = {
    ("Darwin", "arm64"): "macos-arm64.jsonl",
    ("Linux", "x86_64"): "linux-x86_64.jsonl",
}


def ducks_baseline(system, machine):
    target = (system, machine)
    if target not in BASELINES:
        raise ValueError(f"No reviewed YOLOX-S Ducks baseline for {target}")
    return FIXTURE / "yolox-s" / "ducks" / BASELINES[target]


def report(message):
    print(message, flush=True)
    if path := os.getenv("GITHUB_STEP_SUMMARY"):
        with open(path, "a") as summary:
            print(message, end="\n\n", file=summary)


def inspect_yolox_s_ducks(model, scanner, work):
    baseline_path = ducks_baseline(platform.system(), platform.machine())
    checks = scan_onnx(model, scanner, work / "scan.json", MODEL_SHA)
    report(f"**Security** · {checks} ModelAudit checks passed, "
           f"no findings. YOLOX-S SHA-256 `{MODEL_SHA}`")
    output = work / "fresh"
    # Isolated mode keeps the source checkout off the installed detector's path.
    subprocess.run([sys.executable, "-I", "-m", "video.detect", FIXTURE / "ducks.mp4",
                    model, output, "--detector", "yolox", "--source", "commons", "--sequence", "ducks",
                    "--classes", "bird"], check=True)
    run = json.loads((output / "run.json").read_text())
    if (run["source_sha256"] != CLIP_SHA or run["detector"]["weights_sha256"] != MODEL_SHA
            or run["frames"] != FRAMES or run["gaps"] != 0):
        raise ValueError("Unexpected model, clip or frame coverage")
    with (output / "frames.jsonl").open() as rows, baseline_path.open() as baseline:
        total = compare_detections(
            map(json.loads, rows), map(json.loads, baseline),
            frame_count=FRAMES, size=(640, 480), score_tolerance=0.005, pixel_tolerance=1,
        )
    report(f"**Fresh inference** · {FRAMES} frames, 0 gaps, {total} boxes matched "
           f"`{baseline_path.name}`. This checks repeatability only.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("scanner", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as temp:
        inspect_yolox_s_ducks(args.model, args.scanner, Path(temp))
