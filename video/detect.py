"""Write a local, replayable prediction log for one recording."""

import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
from typing import Protocol
from uuid import uuid4

from PIL import Image

from .frames import Recording


class Detector(Protocol):
    """Adapters own preprocessing and return boxes in source pixels."""

    settings: dict

    def predict(self, image: Image.Image) -> list[dict]: ...


def digest(path: Path) -> str:
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def run(recording: Recording, detector: Detector, output: Path) -> dict:
    manifest = {
        "run_id": uuid4().hex,
        "source_id": recording.source_id,
        "sequence_id": recording.sequence_id,
        "source_sha256": digest(recording.path),
        "detector": detector.settings,
        "frames": 0,
        "gaps": 0,
    }
    output.mkdir(parents=True, exist_ok=False)
    with (output / "frames.jsonl").open("x") as log:
        for frame in recording.frames():
            reason = frame.reason
            boxes = None
            if frame.image is not None:
                try:
                    boxes = detector.predict(frame.image)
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


def main():
    from .yolox import YoloX

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clip", type=Path)
    parser.add_argument("model", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--source", required=True)
    parser.add_argument("--sequence", required=True)
    parser.add_argument("--classes", nargs="+", help="COCO names, default all")
    parser.add_argument("--confidence", type=float, default=0.25)
    parser.add_argument("--nms", type=float, default=0.45)
    args = parser.parse_args()
    detector = YoloX(args.model, args.classes, args.confidence, args.nms)
    recording = Recording(args.clip, args.source, args.sequence)
    result = run(recording, detector, args.output)
    print(f"{result['frames']} frames, {result['gaps']} gaps")


if __name__ == "__main__":
    main()
