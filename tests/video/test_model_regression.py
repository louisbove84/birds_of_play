"""Check case selection and safety independently of any particular detector."""

from dataclasses import asdict, replace
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tests.video import model_regression as regression


class RegressionCases(unittest.TestCase):
    def test_checked_in_cases_have_reviewed_references_and_a_linux_ci_target(self):
        """Every case must have a Linux CI baseline and all listed reference files."""
        configs = sorted((regression.FIXTURES / "regression").glob("*.json"))
        self.assertTrue(configs, "CI needs at least one regression case")
        for config in configs:
            with self.subTest(case=config.stem):
                case = regression.load_case(config)
                self.assertEqual(
                    case.baseline_for_platform("local:test").name, "linux-x86_64.jsonl"
                )
                for path in case.baselines.values():
                    self.assertTrue(regression.resolve_fixture_path(path).is_file(), path)


class SyntheticRegression(unittest.TestCase):
    def setUp(self):
        """Create a synthetic clip, two platform references and a custom detector case."""
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.enterContext(patch.object(regression, "FIXTURES", self.root))
        for platform in ("linux-x86_64", "macos-arm64"):
            (self.root / f"{platform}.jsonl").touch()
        clip = b"synthetic clip"
        (self.root / "sample.mp4").write_bytes(clip)
        self.case = regression.Case(
            detector="custom",
            model_url="https://example.org/custom.onnx",
            model_sha256="a" * 64,
            clip="sample.mp4",
            clip_sha256=hashlib.sha256(clip).hexdigest(),
            source="lab",
            sequence="objects",
            classes=["marker", "test object"],
            confidence=0.6,
            nms=0.3,
            expected_frames=1,
            width=80,
            height=40,
            tolerances={"pixels": 0.5, "confidence": 0.01},
            baselines={"linux-x86_64": "linux-x86_64.jsonl", "macos-arm64": "macos-arm64.jsonl"},
        )

    def test_target_follows_execution_platform_and_rejects_swapped_references(self):
        """Distinguish native Mac and Docker runs and reject unknown or swapped baselines."""
        with (
            patch("platform.system", return_value="Darwin"),
            patch("platform.machine", return_value="arm64"),
        ):
            self.assertEqual(self.case.baseline_for_platform(None), self.root / "macos-arm64.jsonl")
            self.assertEqual(
                self.case.baseline_for_platform("local:test"), self.root / "linux-x86_64.jsonl"
            )
        with (
            patch("platform.system", return_value="Linux"),
            patch("platform.machine", return_value="arm64"),
        ):
            with self.assertRaisesRegex(ValueError, "No reviewed baseline"):
                self.case.baseline_for_platform(None)
        swapped = {"linux-x86_64": "macos-arm64.jsonl", "macos-arm64": "linux-x86_64.jsonl"}
        with self.assertRaisesRegex(ValueError, "filename must match"):
            replace(self.case, baselines=swapped)

    def test_unverified_clip_or_failed_scan_prevents_inference(self):
        """A clip mismatch must stop the scan and a failed scan must stop the detector."""
        for image in (None, "local:test"):
            with (
                self.subTest(image=image),
                patch.object(
                    regression, "scan_onnx", side_effect=ValueError("failed scan")
                ) as scan,
                patch.object(regression.subprocess, "run") as run,
            ):
                with self.assertRaisesRegex(ValueError, "Clip SHA-256 mismatch"):
                    regression.run_regression_case(
                        replace(self.case, clip_sha256="b" * 64),
                        "scanner",
                        self.root,
                        model=Path("model.onnx"),
                        image=image,
                    )
                scan.assert_not_called()
                with self.assertRaisesRegex(ValueError, "failed scan"):
                    regression.run_regression_case(
                        self.case, "scanner", self.root, model=Path("model.onnx"), image=image
                    )
                run.assert_not_called()

    def test_nonfinite_tolerance_cannot_disable_drift_check(self):
        """Reject a nonfinite tolerance before it can mask prediction changes."""
        with self.assertRaisesRegex(ValueError, "finite"):
            replace(self.case, tolerances={"pixels": float("inf"), "confidence": 0.01})

    def test_custom_settings_drive_inference_and_comparison(self):
        """Check that custom classes, thresholds and tolerances reach the right steps."""
        config = self.root / "alternative.json"
        config.write_text(json.dumps(asdict(self.case)))
        case = regression.load_case(config)
        with patch.object(regression.subprocess, "run") as run:
            regression.run_detector(case, Path("weights.onnx"), self.root, None)
        command = run.call_args.args[0]
        for flag, value in [("--detector", "custom"), ("--confidence", "0.6"), ("--nms", "0.3")]:
            self.assertEqual(command[command.index(flag) + 1], value)
        self.assertEqual(command[command.index("--classes") + 1 :], ["marker", "test object"])

        manifest = {
            "source_id": "lab",
            "sequence_id": "objects",
            "source_sha256": case.clip_sha256,
            "frames": 1,
            "gaps": 0,
            "detector": {
                "adapter": "custom",
                "weights_sha256": case.model_sha256,
                "classes": case.classes,
                "confidence": 0.6,
                "nms": 0.3,
            },
        }
        (self.root / "run.json").write_text(json.dumps(manifest))
        expected = {"class": "marker", "box": [0, 0, 20, 20], "confidence": 0.8}
        baseline = self.root / "linux-x86_64.jsonl"
        baseline.write_text(json.dumps({"frame_index": 0, "detections": [expected]}))
        actual = dict(expected, box=[0, 0, 20.4, 20], confidence=0.809)
        row = {"frame_index": 0, "status": "ok", "width": 80, "height": 40, "detections": [actual]}
        (self.root / "frames.jsonl").write_text(json.dumps(row))
        self.assertEqual(regression.compare_run_to_baseline(case, self.root, baseline), 1)
        for key, limit in [("pixels", 0.3), ("confidence", 0.008)]:
            strict = replace(case, tolerances=case.tolerances | {key: limit})
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "Frame 0, detection 0"):
                regression.compare_run_to_baseline(strict, self.root, baseline)
