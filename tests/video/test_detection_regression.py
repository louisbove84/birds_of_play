import unittest

from tests.video.detection_regression import compare_detections


def detection(label):
    return {"class": label, "box": [8, 6, 24, 18], "confidence": 0.8}


def frame(index, *detections):
    return {
        "frame_index": index,
        "detections": list(detections),
        "width": 32,
        "height": 24,
        "status": "ok",
    }


class DetectionRegressionTests(unittest.TestCase):
    def compare(self, frames, expected_label="object"):
        baseline = [
            {"frame_index": 0, "detections": [detection(expected_label)]},
            {"frame_index": 1, "detections": []},
        ]
        return compare_detections(
            frames, baseline, frame_count=2, size=(32, 24), score_tolerance=0.01, pixel_tolerance=1
        )

    def test_matching_class_names_are_accepted(self):
        for label in ("car", "person", "bird", "custom_object"):
            with self.subTest(label=label):
                frames = [frame(0, detection(label)), frame(1)]
                self.assertEqual(self.compare(frames, expected_label=label), 1)

    def test_different_class_names_are_rejected(self):
        for expected, actual in (
            ("car", "dog"),
            ("dog", "car"),
            ("bird", "person"),
            ("custom_object", "another_object"),
        ):
            with self.subTest(expected=expected, actual=actual):
                frames = [frame(0, detection(actual)), frame(1)]
                with self.assertRaisesRegex(ValueError, "Frame 0, detection 0"):
                    self.compare(frames, expected_label=expected)

    def test_require_exact_frame_coverage(self):
        a, b = frame(0, detection("object")), frame(1)
        for frames in ([], [a], [a, b, b], [b, a], [a, a]):
            with self.subTest(frames=frames), self.assertRaises(ValueError):
                self.compare(frames)
        changes: list[dict] = [{"status": "gap"}, {"width": 31}, {"detections": []}]
        for change in changes:
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "[Ff]rame 0"):
                self.compare([a | change, b])

    def test_allow_roundoff_but_reject_score_or_box_drift(self):
        def compare(**change):
            return self.compare([frame(0, detection("object") | change), frame(1)])

        self.assertEqual(compare(box=[9, 6, 24, 18], confidence=0.807), 1)
        for change in (
            dict(confidence=float("nan")),
            dict(confidence=0.82),
            dict(box=[8, 6, 24]),
            dict(box=[9.1, 6, 24, 18]),
        ):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "Frame 0"):
                compare(**change)
