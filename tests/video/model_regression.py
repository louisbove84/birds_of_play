"""Scan a pinned ONNX model, run the installed detector and compare fresh predictions."""

import argparse
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from tests.video.detection_regression import compare_detections
from tests.video.onnx_security import scan_onnx

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests/video/fixtures"


def resolve_fixture_path(path: str) -> Path:
    """Resolve a relative path and reject attempts to leave the fixture directory."""
    file = (FIXTURES / path).resolve()
    if (
        not file.is_relative_to(FIXTURES)
        or not re.fullmatch(r"[\w./-]+", path)
        or Path(path).is_absolute()
    ):
        raise ValueError(f"Expected a path under tests/video/fixtures: {path}")
    return file


def reject_duplicate_fields(pairs):
    """Reject repeated JSON fields before a later value can replace an earlier one."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate case field: {key}")
        result[key] = value
    return result


def validate_thresholds_and_tolerances(confidence, nms, tolerances):
    """Check detector thresholds and allowed score and pixel differences."""
    if not isinstance(tolerances, dict) or set(tolerances) != {"confidence", "pixels"}:
        raise ValueError("Expected confidence and pixels tolerances")
    for value in (confidence, nms, *tolerances.values()):
        if type(value) not in (float, int) or not math.isfinite(value) or value < 0:
            raise ValueError("Expected finite nonnegative thresholds and tolerances")
    if not 0 < confidence <= 1 or nms > 1 or tolerances["confidence"] > 1:
        raise ValueError("Invalid confidence or suppression setting")


@dataclass(frozen=True)
class Case:
    """Describe one detector run and its reviewed predictions for each platform."""

    detector: str
    model_url: str
    model_sha256: str
    clip: str
    clip_sha256: str
    source: str
    sequence: str
    classes: list[str]
    confidence: float
    nms: float
    expected_frames: int
    width: int
    height: int
    tolerances: dict[str, float]
    baselines: dict[str, str]

    def __post_init__(self):
        """Validate the class list, recording identifiers and expected frame geometry."""
        if (
            not isinstance(self.classes, list)
            or not self.classes
            or len(set(self.classes)) != len(self.classes)
        ):
            raise ValueError("Expected a nonempty list of distinct classes")
        for name in (self.detector, self.source, self.sequence, *self.classes):
            if not isinstance(name, str) or not name.strip() or name.startswith("-"):
                raise ValueError("Invalid adapter, source, sequence or class")
        for value in (self.expected_frames, self.width, self.height):
            if type(value) is not int or value <= 0:
                raise ValueError("Frame count and dimensions must be positive integers")
        validate_thresholds_and_tolerances(self.confidence, self.nms, self.tolerances)
        self.validate_input_references()

    def validate_input_references(self):
        """Check the model URL, hash formats, clip path and platform filenames."""
        resolve_fixture_path(self.clip)
        url = urlsplit(self.model_url)
        if url.scheme != "https" or not url.hostname or url.username is not None:
            raise ValueError("Expected a public HTTPS model URL")
        for digest in (self.model_sha256, self.clip_sha256):
            if not re.fullmatch("[a-f0-9]{64}", digest):
                raise ValueError("Expected lowercase SHA-256")
        if not isinstance(self.baselines, dict) or not self.baselines:
            raise ValueError("Missing platform baselines")
        for key, path in self.baselines.items():
            if resolve_fixture_path(path).name != f"{key}.jsonl":
                raise ValueError(f"Baseline filename must match platform {key}")

    def baseline_for_platform(self, image: str | None) -> Path:
        """Select the reference for the platform running inference, including Docker."""
        # Docker runs the Linux x86-64 image even on Apple silicon.
        system = platform.system().lower()
        native = f"{'macos' if system == 'darwin' else system}-{platform.machine()}"
        target = "linux-x86_64" if image else native
        if target not in self.baselines:
            raise ValueError(f"No reviewed baseline for {target}")
        path = resolve_fixture_path(self.baselines[target])
        if not path.is_file():
            raise ValueError(f"Missing baseline: {path.name}")
        return path


def load_case(path: Path) -> Case:
    """Read and validate one JSON regression case before running any tools."""
    return Case(**json.loads(path.read_text(), object_pairs_hook=reject_duplicate_fields))


def report_result(message):
    """Print a result and include it in the GitHub Actions summary when available."""
    print(message, flush=True)
    if path := os.getenv("GITHUB_STEP_SUMMARY"):
        with open(path, "a") as summary:
            print(message, end="\n\n", file=summary)


def fetch_clip_and_model(case, model):
    """Fetch the case's clip from Git LFS and download the model over HTTPS."""
    clip = resolve_fixture_path(case.clip).relative_to(ROOT)
    subprocess.run(["git", "lfs", "pull", f"--include={clip}"], cwd=ROOT, check=True)
    subprocess.run(
        [
            "curl",
            "--disable",
            "--globoff",
            "--fail",
            "--silent",
            "--show-error",
            "--location",
            "--proto",
            "=https",
            "--retry",
            "3",
            "--max-time",
            "120",
            "--output",
            model,
            case.model_url,
        ],
        check=True,
    )


def run_detector(case, model, output, image):
    """Run the installed detector with the case settings locally or in Docker."""
    clip = resolve_fixture_path(case.clip)
    command = [sys.executable]
    if image:
        command = [
            "docker",
            "run",
            "--rm",
            "--pull=never",
            "--platform",
            "linux/amd64",
            "--network=none",
            "--read-only",
            "--tmpfs",
            "/tmp",
            "--user",
            f"{os.getuid()}:{os.getgid()}",
            "--mount",
            f"type=bind,src={clip},dst=/clip.mp4,readonly",
            "--mount",
            f"type=bind,src={model.resolve()},dst=/model.onnx,readonly",
            "--mount",
            f"type=bind,src={output.parent.resolve()},dst=/results",
            image,
            "python",
        ]
        clip, model, output = Path("/clip.mp4"), Path("/model.onnx"), Path("/results") / output.name
    # Isolated mode keeps the source checkout off the installed detector's path.
    subprocess.run(
        [
            *command,
            "-I",
            "-m",
            "video.detect",
            clip,
            model,
            output,
            "--detector",
            case.detector,
            "--source",
            case.source,
            "--sequence",
            case.sequence,
            "--confidence",
            str(case.confidence),
            "--nms",
            str(case.nms),
            "--classes",
            *case.classes,
        ],
        check=True,
    )


def compare_run_to_baseline(case, output, baseline):
    """Verify the run metadata and count detections matching the platform baseline."""
    run = json.loads((output / "run.json").read_text())
    detector = run["detector"]
    expected = {
        "adapter": case.detector,
        "weights_sha256": case.model_sha256,
        "classes": case.classes,
        "confidence": case.confidence,
        "nms": case.nms,
    }
    if any(detector[key] != value for key, value in expected.items()):
        raise ValueError("Unexpected detector, weights or inference settings")
    if (
        run["source_sha256"] != case.clip_sha256
        or run["frames"] != case.expected_frames
        or run["gaps"] != 0
        or run["source_id"] != case.source
        or run["sequence_id"] != case.sequence
    ):
        raise ValueError("Unexpected clip or frame coverage")
    with (output / "frames.jsonl").open() as rows, baseline.open() as saved:
        return compare_detections(
            map(json.loads, rows),
            map(json.loads, saved),
            frame_count=case.expected_frames,
            size=(case.width, case.height),
            score_tolerance=case.tolerances["confidence"],
            pixel_tolerance=case.tolerances["pixels"],
        )


def run_regression_case(case, scanner, work, *, model=None, image=None):
    """Verify the inputs, scan the model and compare fresh predictions with the baseline."""
    baseline = case.baseline_for_platform(image)
    if model is None:
        model = work / "model.onnx"
        fetch_clip_and_model(case, model)
    with resolve_fixture_path(case.clip).open("rb") as clip:
        if hashlib.file_digest(clip, "sha256").hexdigest() != case.clip_sha256:
            raise ValueError("Clip SHA-256 mismatch")
    checks = scan_onnx(model, scanner, work / "scan.json", case.model_sha256)
    report_result(
        f"**Security** · {checks} ModelAudit checks passed, no findings. Model SHA-256 `{case.model_sha256}`"
    )
    output = work / "results" / "fresh"
    output.parent.mkdir()
    run_detector(case, model, output, image)
    total = compare_run_to_baseline(case, output, baseline)
    report_result(
        f"**Fresh inference** · {case.expected_frames} frames, 0 gaps, {total} boxes matched "
        f"`{baseline.name}`. This checks repeatability only."
    )


def main():
    """Run one regression case in a temporary directory using local or fetched weights."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("--scanner", required=True, type=Path)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--model", type=Path, help="Local weights and an already available clip")
    source.add_argument(
        "--fetch", action="store_true", help="Fetch public weights and Git LFS clip"
    )
    parser.add_argument("--image", help="Local Linux x86-64 image containing the installed wheel")
    args = parser.parse_args()
    try:
        case = load_case(args.case)
        report_result(f"### Regression · {args.case.stem}")
        with TemporaryDirectory() as temp:
            run_regression_case(case, args.scanner, Path(temp), model=args.model, image=args.image)
    except (KeyError, TypeError, ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.error(f"{args.case}: {exc}")


if __name__ == "__main__":
    main()
