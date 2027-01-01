"""CPU adapter for the official YOLOX-S 640 ONNX export (raw heads)."""

import hashlib

import numpy as np
import onnxruntime as ort  # type: ignore[import-untyped]  # No stubs in the pinned wheel.

from .frames import prepare

CLASSES = (
    "person|bicycle|car|motorcycle|airplane|bus|train|truck|boat|traffic light|"
    "fire hydrant|stop sign|parking meter|bench|bird|cat|dog|horse|sheep|cow|"
    "elephant|bear|zebra|giraffe|backpack|umbrella|handbag|tie|suitcase|frisbee|"
    "skis|snowboard|sports ball|kite|baseball bat|baseball glove|skateboard|"
    "surfboard|tennis racket|bottle|wine glass|cup|fork|knife|spoon|bowl|banana|"
    "apple|sandwich|orange|broccoli|carrot|hot dog|pizza|donut|cake|chair|couch|"
    "potted plant|bed|dining table|toilet|tv|laptop|mouse|remote|keyboard|cell phone|"
    "microwave|oven|toaster|sink|refrigerator|book|clock|vase|scissors|teddy bear|"
    "hair drier|toothbrush"
).split("|")

# Output rows are ordered by stride, then row, then column.
GRID = np.array(
    [
        (x, y, stride)
        for stride in (8, 16, 32)
        for y in range(640 // stride)
        for x in range(640 // stride)
    ]
)


def overlap(a, b):
    left, top, right, bottom = a
    x, y, r, s = b
    intersection = max(0, min(right, r) - max(left, x)) * max(0, min(bottom, s) - max(top, y))
    return intersection / ((right - left) * (bottom - top) + (r - x) * (s - y) - intersection)


def select(rows, geometry, classes, confidence, nms):
    """Decode raw boxes, filter by class and score, then suppress same-class duplicates.

    Priority: P1 - Critical
    Risk: Incorrect filtering can discard valid objects or count the same object twice.
    """
    if rows.shape != (len(GRID), 5 + len(CLASSES)) or not np.isfinite(rows).all():
        raise ValueError("Unexpected YOLOX output")
    best = rows[:, 5:].argmax(axis=1)
    scores = rows[:, 4] * rows[np.arange(len(rows)), best + 5]
    candidates = np.flatnonzero(scores >= confidence)
    kept: list[dict] = []
    for i in candidates[np.argsort(-scores[candidates], kind="stable")]:
        label = CLASSES[best[i]]
        if label not in classes:
            continue
        col, row, stride = GRID[i]
        center = (rows[i, :2] + (col, row)) * stride
        half = np.exp(rows[i, 2:4]) * stride / 2
        box = geometry.source_box([*(center - half), *(center + half)])
        if box[2] <= box[0] or box[3] <= box[1]:
            continue  # padding only
        if any(p["class"] == label and overlap(p["box"], box) > nms for p in kept):
            continue
        kept.append(
            {"class": label, "confidence": float(scores[i]), "box": [float(edge) for edge in box]}
        )
    return kept


class YoloX:
    """Run the raw YOLOX-S model on the CPU and report boxes in source pixels."""

    def __init__(self, model, classes=None, confidence=0.25, nms=0.45):
        """Validate the filters and model shapes before recording the detector settings.

        Priority: P2 - Important
        """
        if not 0 < confidence <= 1 or not 0 <= nms <= 1:
            raise ValueError("Invalid confidence or suppression threshold")
        if classes is not None and (not classes or set(classes) - set(CLASSES)):
            raise ValueError("Expected COCO class names")
        ort.disable_telemetry_events()
        with model.open("rb") as weights:
            model_sha = hashlib.file_digest(weights, "sha256").hexdigest()
        self.session = ort.InferenceSession(str(model), providers=["CPUExecutionProvider"])
        self.input = self.session.get_inputs()[0]
        if self.input.shape != [1, 3, 640, 640] or self.session.get_outputs()[0].shape != [
            1,
            8400,
            85,
        ]:
            raise ValueError("Expected a raw YOLOX-S 640 COCO model")
        self.settings = {
            "name": "YOLOX-S",
            "weights_sha256": model_sha,
            "runtime": f"onnxruntime {ort.__version__} CPU",
            "classes": classes or CLASSES,
            "confidence": confidence,
            "nms": nms,
            "preprocessing": "640 square, bilinear fit floor, pad right/bottom 114, BGR float32 0-255",
        }

    def predict(self, image):
        """Convert one image to a BGR tensor and return filtered detections.

        Priority: P1 - Critical
        Risk: Incorrect channel order can change predictions without a runtime error.
        """
        canvas, geometry = prepare(image, 640)
        bgr = np.asarray(canvas)[:, :, ::-1]
        tensor = np.ascontiguousarray(bgr.transpose(2, 0, 1)[None], dtype=np.float32)
        rows = self.session.run(None, {self.input.name: tensor})[0][0]
        return select(
            rows,
            geometry,
            self.settings["classes"],
            self.settings["confidence"],
            self.settings["nms"],
        )
