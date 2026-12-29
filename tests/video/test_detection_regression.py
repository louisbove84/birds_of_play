import unittest

from tests.video.detection_regression import compare_detections


class DetectionRegressionTests(unittest.TestCase):
    def setUp(self):
        self.car = {"class": "car", "box": [8, 6, 24, 18], "confidence": 0.8}
        self.baseline = [{"frame_index": 0, "detections": [self.car]},
                         {"frame_index": 1, "detections": []}]
        self.first, self.empty = [dict(row, width=32, height=24, status="ok")
                                  for row in self.baseline]

    def compare(self, frames):
        return compare_detections(frames, self.baseline, frame_count=2, size=(32, 24),
                                  score_tolerance=0.01, pixel_tolerance=1)

    def test_require_exact_frame_coverage(self):
        a, b = self.first, self.empty
        for frames in ([], [a], [a, b, b], [b, a], [a, a]):
            with self.subTest(frames=frames), self.assertRaises(ValueError):
                self.compare(frames)
        for change in (dict(status="gap"), dict(width=31), dict(detections=[])):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "[Ff]rame 0"):
                self.compare([a | change, b])

    def test_allow_roundoff_but_reject_class_score_or_box_drift(self):
        def compare(**change):
            return self.compare([self.first | {"detections": [self.car | change]}, self.empty])

        self.assertEqual(compare(box=[9, 6, 24, 18], confidence=0.807), 1)
        for change in ({"class": "dog"}, dict(confidence=float("nan")), dict(confidence=0.82),
                       dict(box=[8, 6, 24]), dict(box=[9.1, 6, 24, 18])):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "Frame 0"):
                compare(**change)
