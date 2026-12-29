from pathlib import Path
import unittest
from unittest.mock import patch

from tests.video import yolox_s_ducks as ducks


class YoloXSDucksTests(unittest.TestCase):
    def test_selects_the_recorded_baseline_for_each_platform(self):
        root = ducks.FIXTURE / "yolox-s" / "ducks"
        for system, cpu, filename in [
            ("Linux", "x86_64", "linux-x86_64.jsonl"),
            ("Darwin", "arm64", "macos-arm64.jsonl"),
        ]:
            with self.subTest(system=system, cpu=cpu):
                path = ducks.ducks_baseline(system, cpu)
                self.assertEqual(path, root / filename)
                self.assertTrue(path.is_file())
        with self.assertRaisesRegex(ValueError, "No reviewed"):
            ducks.ducks_baseline("Linux", "arm64")

    def test_failed_scan_stops_yolox_inference(self):
        with (
            patch.object(ducks, "ducks_baseline", return_value=Path("baseline.jsonl")),
            patch.object(ducks, "scan_onnx", side_effect=ValueError("failed scan")),
            patch.object(ducks.subprocess, "run") as run,
        ):
            for image in (None, "local:test"):
                with self.subTest(image=image):
                    with self.assertRaisesRegex(ValueError, "failed scan"):
                        ducks.inspect_yolox_s_ducks(
                            Path("model.onnx"), "modelaudit", Path("."), image
                        )
                    run.assert_not_called()
