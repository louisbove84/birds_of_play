"""Check frame coverage and drift against saved detector predictions."""

import math


def compare_detections(records, baseline, *, frame_count, size, score_tolerance, pixel_tolerance):
    """Compare ordered predictions from the same input. Never score them as labels."""
    total = 0
    for i, frame, expected in zip(range(frame_count), records, baseline, strict=True):
        if (
            frame["status"] != "ok"
            or frame["frame_index"] != i
            or expected["frame_index"] != i
            or (frame["width"], frame["height"]) != size
        ):
            raise ValueError(f"Invalid frame or gap at excerpt frame {i}")
        actual, saved = frame["detections"], expected["detections"]
        if len(actual) != len(saved):
            raise ValueError(f"Frame {i}: expected {len(saved)} boxes, got {len(actual)}")
        # The caller supplies detections in stable score order.
        for rank, (a, b) in enumerate(zip(actual, saved)):
            if (
                a["class"] != b["class"]
                or not math.isclose(a["confidence"], b["confidence"], abs_tol=score_tolerance)
                or len(a["box"]) != 4
                or len(b["box"]) != 4
                or any(
                    not math.isclose(x, y, abs_tol=pixel_tolerance)
                    for x, y in zip(a["box"], b["box"])
                )
            ):
                raise ValueError(f"Frame {i}, detection {rank}: expected {b}, got {a}")
        total += len(actual)
    if not total:
        raise ValueError("Empty regression sample")
    return total
