"""Security and regression checks for the installed YOLOX-S video wheel."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

FIXTURE = Path(__file__).parent / "fixtures" / "detection"
MODEL_SHA = "c5c2d13e59ae883e6af3b45daea64af4833a4951c92d116ec270d9ddbe998063"
CLIP_SHA = "fa443bb77c3c81ad542c49a4bf8f09805d4e1f232be8e09270dfcfc5891a579d"
FRAMES = 12
BASELINES = {
    ("Darwin", "arm64"): FIXTURE / "yolox-s-macos-arm64.jsonl",
    ("Linux", "x86_64"): FIXTURE / "yolox-s-linux-x86_64.jsonl",
}


def report(message):
    print(message, flush=True)
    if path := os.getenv("GITHUB_STEP_SUMMARY"):
        with open(path, "a") as summary:
            print(message, end="\n\n", file=summary)


def check_scan(result, size):
    if not (result["success"] is True and result["has_errors"] is False
            and result["incomplete_coverage"] is False and result["issues"] == []
            and "onnx" in result["scanner_names"] and result["files_scanned"] == 1
            and result["bytes_scanned"] == size and result["failed_checks"] == 0
            and result["total_checks"] == result["passed_checks"] > 0):
        raise ValueError("ModelAudit reported findings or incomplete ONNX coverage")


def scan(model, scanner, output):
    with model.open("rb") as file:
        if hashlib.file_digest(file, "sha256").hexdigest() != MODEL_SHA:
            raise ValueError("YOLOX-S SHA-256 mismatch")
    subprocess.run([scanner, "scan", model, "--no-cache", "--no-triage",
                    "--format", "json", "--output", output], check=True,
                   env={**os.environ, "PROMPTFOO_DISABLE_TELEMETRY": "1"})
    result = json.loads(output.read_text())
    check_scan(result, model.stat().st_size)
    report(f"**Security** · {result['passed_checks']} ModelAudit checks passed, "
           f"no findings. YOLOX-S SHA-256 `{MODEL_SHA}`")


def compare(records, baseline):
    total = 0
    for i, frame, expected in zip(range(FRAMES), records, baseline, strict=True):
        if (frame["status"] != "ok" or frame["frame_index"] != i
                or expected["frame_index"] != i or (frame["width"], frame["height"]) != (640, 480)):
            raise ValueError(f"Invalid frame or gap at excerpt frame {i}")
        actual, saved = frame["detections"], expected["detections"]
        if len(actual) != len(saved):
            raise ValueError(f"Frame {i}: expected {len(saved)} boxes, got {len(actual)}")
        # This adapter returns detections in descending score order.
        for rank, (a, b) in enumerate(zip(actual, saved)):
            if (a["class"] != b["class"]
                    or not math.isclose(a["confidence"], b["confidence"], abs_tol=0.005)
                    or len(a["box"]) != 4 or len(b["box"]) != 4
                    or any(not math.isclose(x, y, abs_tol=1) for x, y in zip(a["box"], b["box"]))):
                raise ValueError(f"Frame {i}, detection {rank}: expected {b}, got {a}")
        total += len(actual)
    if not total:
        raise ValueError("Empty regression sample")
    return total


def inspect(model, scanner, work):
    scan(model, scanner, work / "scan.json")
    output = work / "fresh"
    # Isolated mode keeps the source checkout off the installed detector's path.
    subprocess.run([sys.executable, "-I", "-m", "video.detect", FIXTURE / "ducks.mp4",
                    model, output, "--source", "commons", "--sequence", "ducks",
                    "--classes", "bird"], check=True)
    run = json.loads((output / "run.json").read_text())
    if (run["source_sha256"] != CLIP_SHA or run["detector"]["weights_sha256"] != MODEL_SHA
            or run["frames"] != FRAMES or run["gaps"] != 0):
        raise ValueError("Unexpected model, clip or frame coverage")
    target = (platform.system(), platform.machine())
    if target not in BASELINES:
        raise ValueError(f"No reviewed MP4 baseline for {target}")
    with (output / "frames.jsonl").open() as rows, BASELINES[target].open() as baseline:
        total = compare(map(json.loads, rows), map(json.loads, baseline))
    report(f"**Fresh inference** · {FRAMES} frames, 0 gaps, {total} boxes matched "
           f"`{BASELINES[target].name}`. This checks repeatability only.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("scanner", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as temp:
        inspect(args.model, args.scanner, Path(temp))
