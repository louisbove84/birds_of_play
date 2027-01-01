"""Compare saved detector runs with independent full-frame labels using a JSON specification."""

import argparse
import hashlib
import json
from pathlib import Path

from .scoring import score_all_classes


def require(condition, message):
    """Raise a validation error with the supplied message if the condition fails."""
    if not condition:
        raise ValueError(message)


def reject_duplicate_keys(pairs):
    """Reject repeated keys so a JSON field cannot silently override another."""
    result = {}
    for key, value in pairs:
        require(key not in result, f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def parse_json_object(raw, source):
    """Read one JSON object and include its source in any validation error."""
    try:
        data = json.loads(raw, object_pairs_hook=reject_duplicate_keys)
        require(isinstance(data, dict), "Expected a JSON object")
        return data
    except ValueError as exc:
        raise ValueError(f"{source}: {exc}") from exc


def is_nonblank_string(value):
    """Check for a string with at least one non-whitespace character."""
    return isinstance(value, str) and bool(value.strip())


def is_in_unit_interval(value):
    """Accept numbers from zero through one, excluding booleans."""
    return type(value) in (int, float) and 0 <= value <= 1


def validate_class_names(values):
    """Convert a nonempty list of distinct class names to a set."""
    require(
        isinstance(values, list) and values and all(map(is_nonblank_string, values)),
        "Expected class names",
    )
    require(len(set(values)) == len(values), "Duplicate class names")
    return set(values)


def read_config(path: Path) -> dict:
    """Validate the evaluation version, input paths, target classes and thresholds."""
    config = parse_json_object(path.read_bytes(), path)
    keys = {"version", "name", "labels", "runs", "classes", "confidence_threshold", "iou_threshold"}
    require(set(config) == keys, f"Missing or unknown config keys: {sorted(keys ^ set(config))}")
    require(type(config["version"]) is int and config["version"] == 1, "Expected config version 1")
    require(
        is_nonblank_string(config["name"]) and is_nonblank_string(config["labels"]),
        "Expected name and labels path",
    )
    runs = config["runs"]
    require(
        isinstance(runs, dict)
        and runs
        and all(map(is_nonblank_string, runs))
        and all(map(is_nonblank_string, runs.values())),
        "Expected named run directories",
    )
    validate_class_names(config["classes"])
    require(is_in_unit_interval(config["confidence_threshold"]), "Confidence must be in [0, 1]")
    require(
        is_in_unit_interval(config["iou_threshold"]) and config["iou_threshold"] > 0,
        "IoU must be in (0, 1]",
    )
    return config


def iter_jsonl_records(path, digest):
    """Yield JSON objects with line-specific errors while hashing the original bytes."""
    with path.open("rb") as file:
        for line, raw in enumerate(file, 1):
            digest.update(raw)
            yield parse_json_object(raw, f"{path}:{line}")


def validate_boxes(items, row, *, predictions):
    """Check class names and source coordinates, requiring scores only for predictions."""
    require(isinstance(items, list), "Expected a box list")
    for item in items:
        require(
            isinstance(item, dict) and is_nonblank_string(item.get("class")), "Expected a class"
        )
        if predictions:
            require(is_in_unit_interval(item.get("confidence")), "Invalid prediction confidence")
        else:
            require(set(item) == {"class", "box"}, "Labels must contain only class and box")
        box = item.get("box")
        require(
            isinstance(box, list) and len(box) == 4 and all(type(n) in (int, float) for n in box),
            "Expected four box coordinates",
        )
        left, top, right, bottom = box
        require(
            0 <= left < right <= row["width"] and 0 <= top < bottom <= row["height"],
            f"Invalid box at frame {row['frame_index']}",
        )


def read_labels(path, targets):
    """Index independent reviews by frame and return the label file hash."""
    digest = hashlib.sha256()
    labels: dict[int, dict] = {}
    for row in iter_jsonl_records(path, digest):
        index = row["frame_index"]
        require(
            type(index) is int and index >= 0 and index not in labels,
            f"Invalid or duplicate label frame {index}",
        )
        require(
            all(type(row[k]) is int and row[k] > 0 for k in ("width", "height")),
            "Invalid frame dimensions",
        )
        require("detections" not in row, "Predictions cannot serve as labels")
        if row["status"] == "reviewed":
            reviewed = validate_class_names(row["reviewed_classes"])
            require(targets <= reviewed, f"Target classes not reviewed at frame {index}")
            validate_boxes(row["boxes"], row, predictions=False)
            require(
                all(b["class"] in reviewed for b in row["boxes"]), "Label outside reviewed classes"
            )
        else:
            require(
                row["status"] == "uncertain" and row["boxes"] is None,
                "Expected reviewed boxes or uncertain with null boxes",
            )
        labels[index] = row
    require(labels, "Empty label file")
    return labels, digest.hexdigest()


def validate_run_manifest(manifest, config, labels):
    """Verify the saved detector could evaluate the requested classes and recording."""
    detector = manifest["detector"]
    unsupported = set(config["classes"]) - validate_class_names(detector["classes"])
    require(not unsupported, f"Classes unavailable in saved run: {sorted(unsupported)}")
    floor = detector["confidence"]
    require(
        is_in_unit_interval(floor) and floor <= config["confidence_threshold"],
        "Cannot lower saved confidence threshold",
    )
    source = manifest["source_sha256"]
    require(
        is_nonblank_string(source)
        and len(source) == 64
        and all(c in "0123456789abcdef" for c in source),
        "Invalid source SHA-256",
    )
    require(all(row["source_sha256"] == source for row in labels.values()), "Label source mismatch")
    require(
        all(is_nonblank_string(manifest[k]) for k in ("run_id", "source_id", "sequence_id")),
        "Invalid run identity",
    )
    require(type(manifest["frames"]) is int and type(manifest["gaps"]) is int, "Invalid run counts")
    require(max(labels) < manifest["frames"], "Label frame outside recording")


def read_run(directory, config, labels):
    """Check log order and identity, record gaps and collect predictions for labeled frames."""
    path = directory / "run.json"
    manifest = parse_json_object(path.read_bytes(), path)
    validate_run_manifest(manifest, config, labels)
    digest = hashlib.sha256()
    predictions = {}
    gaps = []
    count = 0
    for row in iter_jsonl_records(directory / "frames.jsonl", digest):
        require(
            type(row["frame_index"]) is int and row["frame_index"] == count,
            f"Missing or unordered frame {count}",
        )
        require(
            all(row[k] == manifest[k] for k in ("run_id", "source_id", "sequence_id")),
            f"Run identity mismatch at frame {count}",
        )
        if row["status"] == "gap":
            require(
                row["detections"] is None and is_nonblank_string(row["reason"]),
                f"Invalid gap at frame {count}",
            )
            gaps.append(count)
        else:
            require(row["status"] == "ok", f"Invalid status at frame {count}")
            if count in labels:
                require(
                    all(row[k] == labels[count][k] for k in ("width", "height")),
                    f"Size mismatch at frame {count}",
                )
                validate_boxes(row["detections"], row, predictions=True)
                predictions[count] = row["detections"]
        count += 1
    require(
        count == manifest["frames"] and len(gaps) == manifest["gaps"], "Manifest count mismatch"
    )
    return {
        "manifest": manifest,
        "frames_sha256": digest.hexdigest(),
        "gap_frames": gaps,
    }, predictions


def evaluate(path: Path) -> dict:
    """Score every run on the same reviewed frames and report excluded frames separately."""
    config = read_config(path)
    labels, label_hash = read_labels(path.parent / config["labels"], set(config["classes"]))
    reports = {}
    predictions = {}
    reviewed = {i for i, row in labels.items() if row["status"] == "reviewed"}
    common = reviewed.copy()
    for name, directory in config["runs"].items():
        reports[name], predictions[name] = read_run(path.parent / directory, config, labels)
        common.intersection_update(predictions[name])
    lengths = {report["manifest"]["frames"] for report in reports.values()}
    require(len(lengths) == 1, "Inconsistent recording lengths")
    require(common, "No common reviewed frames to score")
    frames = sorted(common)
    for name, report in reports.items():
        report.update(score_all_classes(config, frames, labels, predictions[name]))
    return {
        "config": config,
        "labels_sha256": label_hash,
        "scored_frames": frames,
        "unreviewed_count": lengths.pop() - len(labels),
        "uncertain_frames": sorted(labels.keys() - reviewed),
        "excluded_gap_frames": sorted(reviewed - common),
        "runs": reports,
    }


def main(argv=None):
    """Write a new results file and print coverage and per-class detection counts."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("output", type=Path, help="New results JSON file")
    args = parser.parse_args(argv)
    try:
        result = evaluate(args.config)
        data = json.dumps(result, indent=2, allow_nan=False)
        with args.output.open("x", encoding="utf-8") as output:
            print(data, file=output)
    except (KeyError, TypeError, ValueError, OSError) as exc:
        parser.error(f"Cannot evaluate: {exc}")
    print(
        f"Scored {len(result['scored_frames'])} common reviewed frames. "
        f"Excluded {len(result['excluded_gap_frames'])} with gaps, "
        f"{len(result['uncertain_frames'])} uncertain and {result['unreviewed_count']} unreviewed."
    )
    for name, report in result["runs"].items():
        value = report["map_at_iou"]
        print(
            f"{name}: mAP at IoU {result['config']['iou_threshold']} = "
            f"{value if value is not None else 'undefined'}"
        )
        for target, row in report["per_class"].items():
            print(f"  {target}: {row['tp']} TP, {row['fp']} FP, {row['fn']} FN")


if __name__ == "__main__":
    main()
