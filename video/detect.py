"""Write a local, replayable prediction log for one recording."""

import argparse
from dataclasses import asdict
import hashlib
from importlib.metadata import entry_points
import json
from pathlib import Path
from typing import Protocol, TypedDict
from uuid import uuid4

from PIL import Image

from .frames import Recording


class RunManifest(TypedDict):
    """Tie a completed prediction log to its recording, detector settings and frame counts."""

    run_id: str
    source_id: str
    sequence_id: str
    source_sha256: str
    detector: dict
    frames: int
    gaps: int


class Detector(Protocol):
    """Adapters own preprocessing and return boxes in source pixels."""

    settings: dict

    def predict(self, image: Image.Image) -> list[dict]:
        """Return class names, confidence scores and boxes in original image pixels.

        Priority: P2 - Important
        """
        ...


def load_detector(args, plugins) -> Detector:
    """Load only the chosen factory. The built-in name is reserved.

    Priority: P2 - Important
    """
    if args.detector == "yolox":
        from .yolox import YoloX

        factory = YoloX
    else:
        matches = plugins.select(name=args.detector)
        if len(matches) != 1:
            raise ValueError(f"Expected one installed adapter, found {len(matches)}")
        (plugin,) = matches
        factory = plugin.load()
    detector = factory(args.model, classes=args.classes, confidence=args.confidence, nms=args.nms)
    if not callable(getattr(detector, "predict", None)):
        raise ValueError("Detector must provide predict(image)")
    if not isinstance(getattr(detector, "settings", None), dict):
        raise ValueError("Detector must provide a settings dictionary")
    json.dumps(detector.settings, allow_nan=False)
    return detector


def checked_predictions(detector, image):
    """Validate and normalize predictions so the caller can log invalid output as a gap.

    Priority: P1 - Critical
    Risk: Malformed predictions can make a failed frame appear valid.
    """
    boxes = detector.predict(image)
    if not isinstance(boxes, list):
        raise ValueError("Expected a list of detections")
    records = []
    for detection in boxes:
        label = detection["class"]
        score = detection["confidence"]
        left, top, right, bottom = detection["box"]
        if not (
            isinstance(label, str)
            and label
            and 0 <= score <= 1
            and 0 <= left < right <= image.width
            and 0 <= top < bottom <= image.height
        ):
            raise ValueError("Invalid detection in source coordinates")
        # Convert model-specific scalar types to JSON numbers.
        records.append(
            {
                "class": label,
                "confidence": float(score),
                "box": [float(edge) for edge in (left, top, right, bottom)],
            }
        )
    return records


def file_sha256(path: Path) -> str:
    """Compute the file hash used to verify the recording during replay.

    Priority: P2 - Important
    """
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def detect_recording(
    recording: Recording, detector: Detector, output: Path, *, adapter=None
) -> RunManifest:
    """Log detections or gaps for each frame and save a manifest if any frame succeeded.

    Priority: P1 - Critical
    Risk: Recording a failure as an empty frame creates false evidence of absence.
    """
    manifest: RunManifest = {
        "run_id": uuid4().hex,
        "source_id": recording.source_id,
        "sequence_id": recording.sequence_id,
        "source_sha256": file_sha256(recording.path),
        "detector": dict(detector.settings),
        "frames": 0,
        "gaps": 0,
    }
    if adapter is not None:
        manifest["detector"]["adapter"] = adapter
    output.mkdir(parents=True, exist_ok=False)
    with (output / "frames.jsonl").open("x") as log:
        for frame in recording.frames():
            reason = frame.reason
            boxes = None
            if frame.image is not None:
                try:
                    boxes = checked_predictions(detector, frame.image)
                except Exception as exc:
                    # Keep the error category without writing paths or model inputs.
                    reason = f"inference failed: {type(exc).__name__}"
            record = {
                **asdict(frame.ref),
                "run_id": manifest["run_id"],
                "status": "gap" if reason else "ok",
                "reason": reason,
                "detections": boxes,
            }
            log.write(json.dumps(record, allow_nan=False) + "\n")
            manifest["frames"] += 1
            manifest["gaps"] += int(reason is not None)
    if manifest["frames"] == manifest["gaps"]:
        raise RuntimeError("No usable predictions. Inspect frames.jsonl for failures.")
    # A missing manifest identifies a partial run.
    (output / "run.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


def main(argv=None):
    """Run the selected adapter on a clip and print the frame and gap counts.

    Priority: P2 - Important
    """
    plugins = entry_points(group="birds_of_play.detectors")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clip", type=Path)
    parser.add_argument("model", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--source", required=True)
    parser.add_argument("--sequence", required=True)
    parser.add_argument(
        "--detector",
        choices=sorted({"yolox", *plugins.names}),
        default="yolox",
        help="Installed adapter (default: yolox)",
    )
    parser.add_argument("--classes", nargs="+", help="Detector class names, default all")
    parser.add_argument("--confidence", type=float, default=0.25)
    parser.add_argument("--nms", type=float, default=0.45)
    args = parser.parse_args(argv)
    try:
        detector = load_detector(args, plugins)
    except (ImportError, AttributeError, TypeError, ValueError, OSError) as exc:
        parser.error(f"Cannot load detector {args.detector!r}: {exc}")
    recording = Recording(args.clip, args.source, args.sequence)
    result = detect_recording(recording, detector, args.output, adapter=args.detector)
    print(f"{result['frames']} frames, {result['gaps']} gaps")


# Preserve existing Python imports.
digest = file_sha256
run = detect_recording

if __name__ == "__main__":
    main()
