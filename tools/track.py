"""Replay preselected boxes. Only unambiguous, same-class overlaps continue a track."""

import argparse
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
from tempfile import NamedTemporaryFile


def natural(value):
    return type(value) is int and value >= 0


def name(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("source_id, sequence_id and labels must be nonempty strings")
    return value


@dataclass(frozen=True)
class Detection:
    label: str
    bbox: tuple[int, int, int, int]

    @classmethod
    def parse(cls, raw):
        if not isinstance(raw, dict):
            raise ValueError("expected a detection object")
        box = raw.get("bbox")
        if not isinstance(box, list) or len(box) != 4 or not all(map(natural, box)):
            raise ValueError("bbox needs four nonnegative integer coordinates")
        x1, y1, x2, y2 = box
        if x2 <= x1 or y2 <= y1:
            raise ValueError("bbox must have positive area")
        return cls(name(raw.get("label")), tuple(box))

    def overlaps(self, other):
        x1, y1, x2, y2 = self.bbox
        a, b, c, d = other.bbox
        return self.label == other.label and x1 < c and a < x2 and y1 < d and b < y2


@dataclass(frozen=True)
class Frame:
    index: int
    timestamp_ms: int | None
    detections: list[Detection] | None


@dataclass(frozen=True)
class Track:
    track_id: int
    last: Detection


def parse_frames(rows):
    if not isinstance(rows, list):
        raise ValueError("frames must be a list")
    previous_index = previous_time = -1
    frames = []
    for row in rows:
        if not isinstance(row, dict) or "detections" not in row:
            raise ValueError("each frame needs detections, including null for a gap")
        index = row.get("index")
        if not natural(index) or index <= previous_index:
            raise ValueError("frame indices must be strictly increasing nonnegative integers")
        previous_index = index
        time = row.get("timestamp_ms")
        if time is not None:
            if not natural(time) or time < previous_time:
                raise ValueError("timestamps must be nonnegative and nondecreasing")
            previous_time = time
        boxes = row["detections"]
        if boxes is not None:
            if not isinstance(boxes, list):
                raise ValueError("detections must be a list or null")
            # Allocate new IDs independently of detector output order.
            boxes = sorted(map(Detection.parse, boxes), key=lambda d: (d.bbox, d.label))
        frames.append(Frame(index, time, boxes))
    return frames


def associate(active: list[Track], boxes: list[Detection], next_id: int):
    # Require a unique match in both directions. Never guess through a crossing.
    matches = [[t.track_id for t in active if d.overlaps(t.last)] for d in boxes]
    uses = Counter(n for group in matches for n in group)
    ids = []
    for candidates in matches:
        if len(candidates) == 1 and uses[candidates[0]] == 1:
            ids.append(candidates[0])
        else:
            ids.append(next_id)
            next_id += 1
    return ids


def fingerprint(value):
    return sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def load_progress(path, key):
    if not path.exists():
        return []
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise ValueError("unreadable checkpoint") from error
    if not isinstance(saved, dict) or saved.get("key") != key:
        raise ValueError("checkpoint belongs to different input or tracking rules")
    ids = saved.get("assignments")
    if not isinstance(ids, list) or saved.get("checksum") != fingerprint(ids):
        raise ValueError("damaged checkpoint assignments")
    return ids


def save_progress(path, key, assignments):
    # One small snapshot per frame. Never publish a partially written file.
    snapshot = {"key": key, "assignments": assignments, "checksum": fingerprint(assignments)}
    with NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as tmp:
        json.dump(snapshot, tmp)
    Path(tmp.name).replace(path)


def replay(data, checkpoint: Path | None = None, stop_after: int | None = None):
    if not isinstance(data, dict):
        raise ValueError("expected a recording object")
    source = name(data.get("source_id"))
    sequence = name(data.get("sequence_id"))
    frames = parse_frames(data.get("frames"))
    if stop_after is not None and not 0 <= stop_after <= len(frames):
        raise ValueError("stop-after must be a frame count within the recording")

    key = "overlap-v1:" + fingerprint(data)
    assignments = load_progress(checkpoint, key) if checkpoint else []
    if stop_after is not None and len(assignments) > stop_after:
        raise ValueError("checkpoint already exceeds stop-after")

    active = []
    next_id = 1
    output = []
    # Restore the output prefix and active tracks without matching those frames again.
    for pos, frame in enumerate(frames[:stop_after]):
        boxes = frame.detections
        if pos == len(assignments):
            assignments.append(None if boxes is None else associate(active, boxes, next_id))
            if checkpoint:
                save_progress(checkpoint, key, assignments)

        # A gap preserves active tracks. An observed empty frame closes them.
        observations = None
        if boxes is not None:
            active = [Track(n, box) for n, box in zip(assignments[pos], boxes, strict=True)]
            observations = []
            for track in active:
                next_id = max(next_id, track.track_id + 1)
                observations.append({
                    "track_id": track.track_id,
                    "label": track.last.label,
                    "bbox": list(track.last.bbox),
                })
        output.append({
            "index": frame.index,
            "timestamp_ms": frame.timestamp_ms,
            "detections": observations,
        })
    return {"source_id": source, "sequence_id": sequence, "frames": output}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recording", type=Path)
    parser.add_argument("--checkpoint", type=Path, help="save or resume local replay progress")
    parser.add_argument("--stop-after", type=int, help="stop after this many input frames")
    args = parser.parse_args()
    try:
        if args.checkpoint and args.recording.resolve() == args.checkpoint.resolve():
            raise ValueError("checkpoint must be separate from the input")
        data = json.loads(args.recording.read_text(encoding="utf-8"))
        print(json.dumps(replay(data, args.checkpoint, args.stop_after), indent=2))
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
