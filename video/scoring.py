"""Score one class at a time on a fixed set of reviewed frames."""

from math import fsum
from statistics import mean

from .boxes import overlap


def average_precision(hits: list[bool], positives: int) -> float | None:
    """Area under the interpolated precision envelope over all recall steps."""
    if not positives:
        return None
    correct = sum(hits)
    best = 0.0
    steps = []
    for rank in range(len(hits), 0, -1):
        best = max(best, correct / rank)
        if hits[rank - 1]:
            steps.append(best)
            correct -= 1
    return fsum(steps) / positives


def score_class(target, frames, labels, predictions, confidence, iou):
    """Match predictions in confidence order to the best unused label in each frame."""
    remaining = {
        f: {i: obj["box"] for i, obj in enumerate(labels[f]["boxes"]) if obj["class"] == target}
        for f in frames
    }
    positives = sum(map(len, remaining.values()))
    # Break equal confidence ties by frame index, then original prediction order.
    ranked = sorted(
        (-p["confidence"], f, i)
        for f in frames
        for i, p in enumerate(predictions[f])
        if p["class"] == target and p["confidence"] >= confidence
    )
    decisions = []
    hits = []
    for negative_score, f, i in ranked:
        box = predictions[f][i]["box"]
        available = remaining[f]
        best = max(available, key=lambda j: overlap(available[j], box), default=None)
        value = overlap(available[best], box) if best is not None else 0.0
        if best is not None and value >= iou:
            del available[best]
        else:
            best = None
        hits.append(best is not None)
        decisions.append(
            {
                "frame_index": f,
                "prediction_index": i,
                "confidence": -negative_score,
                "label_index": best,
                "best_available_iou": value,
            }
        )
    misses = [{"frame_index": f, "label_index": i} for f in frames for i in remaining[f]]
    tp = sum(hits)
    return {
        "tp": tp,
        "fp": len(hits) - tp,
        "fn": len(misses),
        "precision": tp / len(hits) if hits else None,
        "recall": tp / positives if positives else None,
        "ap": average_precision(hits, positives),
        "predictions": decisions,
        "missed_labels": misses,
    }


def score_all_classes(config: dict, frames: list[int], labels: dict, predictions: dict) -> dict:
    """Calculate per-class metrics and average precision across classes with labels."""
    classes = {
        target: score_class(
            target,
            frames,
            labels,
            predictions,
            config["confidence_threshold"],
            config["iou_threshold"],
        )
        for target in config["classes"]
    }
    defined = [row["ap"] for row in classes.values() if row["ap"] is not None]
    return {"per_class": classes, "map_at_iou": mean(defined) if defined else None}
