import unittest

from tools.ml.detection_regression import compare_detections


def make_detection(label):
    """Build a synthetic detection with a fixed box and score for the requested class.

    Priority: P3 - Routine
    """
    return {"class": label, "box": [8, 6, 24, 18], "confidence": 0.8}


def make_frame(index, *detections):
    """Build a successful frame record with zero or more detections.

    Priority: P3 - Routine
    """
    return {
        "frame_index": index,
        "detections": list(detections),
        "width": 32,
        "height": 24,
        "status": "ok",
    }


class DetectionRegressionTests(unittest.TestCase):
    def compare_to_baseline(self, frames, expected_label="object"):
        """Compare against one expected detection followed by an empty frame.

        Priority: P2 - Important
        """
        baseline = [
            {"frame_index": 0, "detections": [make_detection(expected_label)]},
            {"frame_index": 1, "detections": []},
        ]
        return compare_detections(
            frames, baseline, frame_count=2, size=(32, 24), score_tolerance=0.01, pixel_tolerance=1
        )

    def test_matching_class_names_are_accepted(self):
        """Matching labels must work even outside the built-in detector vocabulary.

        Priority: P2 - Important
        Protects: tools.ml.detection_regression.compare_detections
        """
        for label in ("car", "person", "bird", "custom_object"):
            with self.subTest(label=label):
                frames = [make_frame(0, make_detection(label)), make_frame(1)]
                self.assertEqual(self.compare_to_baseline(frames, expected_label=label), 1)

    def test_different_class_names_are_rejected(self):
        """A class change must fail even when the box and score match exactly.

        Priority: P1 - Critical
        Protects: tools.ml.detection_regression.compare_detections
        """
        for expected, actual in (
            ("car", "dog"),
            ("dog", "car"),
            ("bird", "person"),
            ("custom_object", "another_object"),
        ):
            with self.subTest(expected=expected, actual=actual):
                frames = [make_frame(0, make_detection(actual)), make_frame(1)]
                with self.assertRaisesRegex(ValueError, "Frame 0, detection 0"):
                    self.compare_to_baseline(frames, expected_label=expected)

    def test_regression_requires_complete_ordered_frames(self):
        """Require both frames in order with the expected dimensions, status and box counts.

        Priority: P1 - Critical
        Protects: tools.ml.detection_regression.compare_detections
        """
        a, b = make_frame(0, make_detection("object")), make_frame(1)
        for frames in ([], [a], [a, b, b], [b, a], [a, a]):
            with self.subTest(frames=frames), self.assertRaises(ValueError):
                self.compare_to_baseline(frames)
        changes: list[dict] = [{"status": "gap"}, {"width": 31}, {"detections": []}]
        for change in changes:
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "[Ff]rame 0"):
                self.compare_to_baseline([a | change, b])

    def test_allow_roundoff_but_reject_score_or_box_drift(self):
        """Permit small differences while rejecting invalid or out-of-tolerance predictions.

        Priority: P1 - Critical
        Protects: tools.ml.detection_regression.compare_detections
        """

        def compare_modified_detection(**change):
            """Change one detection while keeping the baseline and second frame fixed.

            Priority: P3 - Routine
            """
            return self.compare_to_baseline(
                [make_frame(0, make_detection("object") | change), make_frame(1)]
            )

        self.assertEqual(compare_modified_detection(box=[9, 6, 24, 18], confidence=0.807), 1)
        for change in (
            dict(confidence=float("nan")),
            dict(confidence=0.82),
            dict(box=[8, 6, 24]),
            dict(box=[9.1, 6, 24, 18]),
        ):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "Frame 0"):
                compare_modified_detection(**change)
