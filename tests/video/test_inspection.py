import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tests.video import inspect_model as inspector


class SecurityTests(unittest.TestCase):
    def test_wrong_digest_stops_before_scanner_or_detector(self):
        with TemporaryDirectory() as directory, patch.object(inspector.subprocess, "run") as run:
            work = Path(directory)
            model = work / "model.onnx"
            model.write_bytes(b"wrong file")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                inspector.inspect(model, "modelaudit", work)
            run.assert_not_called()

    def test_failed_scan_stops_inference(self):
        with patch.object(inspector, "scan", side_effect=ValueError("failed scan")), \
                patch.object(inspector.subprocess, "run") as run:
            with self.assertRaisesRegex(ValueError, "failed scan"):
                inspector.inspect(Path("model.onnx"), "modelaudit", Path("."))
            run.assert_not_called()

    def test_require_complete_clean_onnx_scan(self):
        clean = dict(success=True, has_errors=False, incomplete_coverage=False, issues=[],
                     scanner_names=["onnx"], files_scanned=1, bytes_scanned=42,
                     total_checks=10, passed_checks=10, failed_checks=0)
        inspector.check_scan(clean, 42)
        for change in (dict(success=False), dict(has_errors=True), dict(incomplete_coverage=True),
                       dict(issues=["warning"]), dict(scanner_names=["generic"]), dict(files_scanned=0),
                       dict(bytes_scanned=41), dict(failed_checks=1), dict(passed_checks=9),
                       dict(total_checks=0, passed_checks=0)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                inspector.check_scan(clean | change, 42)


class RegressionTests(unittest.TestCase):
    def setUp(self):
        fixture = inspector.BASELINES[("Linux", "x86_64")]
        self.baseline = [json.loads(line) for line in fixture.read_text().splitlines()]
        self.frames = [dict(row, status="ok", width=640, height=480) for row in self.baseline]

    def test_distinct_platform_baselines(self):
        mac = inspector.BASELINES[("Darwin", "arm64")]
        reference = [json.loads(line) for line in mac.read_text().splitlines()]
        with self.assertRaisesRegex(ValueError, "Frame 0"):
            inspector.compare(self.frames, reference)
        frames = [dict(row, status="ok", width=640, height=480) for row in reference]
        self.assertEqual(inspector.compare(frames, reference), 24)

    def test_require_exact_frame_coverage(self):
        for frames in ([], self.frames[:-1], self.frames * 2, self.frames[::-1]):
            with self.subTest(length=len(frames)), self.assertRaises(ValueError):
                inspector.compare(frames, self.baseline)
        for change in (dict(status="gap"), dict(width=320), dict(detections=[])):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "[Ff]rame 0"):
                inspector.compare([self.frames[0] | change, *self.frames[1:]], self.baseline)

    def test_allow_roundoff_but_reject_drift(self):
        first, *others = self.frames[0]["detections"]
        left, *edges = first["box"]

        def compare(**change):
            self.frames[0]["detections"] = [first | change, *others]
            return inspector.compare(self.frames, self.baseline)

        self.assertEqual(compare(box=[left + 1, *edges], confidence=first["confidence"] + 0.001), 24)
        for change in ({"class": "dog"}, dict(confidence=float("nan")),
                       dict(confidence=first["confidence"] + 0.006), dict(box=edges),
                       dict(box=[left + 1.1, *edges])):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "Frame 0"):
                compare(**change)
