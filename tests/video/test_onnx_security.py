"""Check that model verification rejects bad weights and incomplete scans.

Priority: P1 - Critical
Risk: A false pass can allow an unverified model into the pipeline.
"""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools.ml import onnx_security


class OnnxSecurityTests(unittest.TestCase):
    def test_wrong_digest_stops_before_scanner(self):
        """A model with the wrong hash must never reach the scanner."""
        with (
            TemporaryDirectory() as directory,
            patch.object(onnx_security.subprocess, "run") as run,
        ):
            work = Path(directory)
            model = work / "model.onnx"
            model.write_bytes(b"wrong file")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                onnx_security.scan_onnx(model, "modelaudit", work / "scan.json", "0" * 64)
            run.assert_not_called()

    def test_require_complete_clean_onnx_scan(self):
        """Vary one scan result at a time to catch findings or partial coverage."""
        clean = dict(
            success=True,
            has_errors=False,
            incomplete_coverage=False,
            issues=[],
            scanner_names=["onnx"],
            files_scanned=1,
            bytes_scanned=42,
            total_checks=10,
            passed_checks=10,
            failed_checks=0,
        )
        onnx_security.validate_onnx_scan(clean, 42)
        for change in (
            dict(success=False),
            dict(has_errors=True),
            dict(incomplete_coverage=True),
            dict(issues=["warning"]),
            dict(scanner_names=["generic"]),
            dict(files_scanned=0),
            dict(bytes_scanned=41),
            dict(failed_checks=1),
            dict(passed_checks=9),
            dict(total_checks=0, passed_checks=0),
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                onnx_security.validate_onnx_scan(clean | change, 42)
