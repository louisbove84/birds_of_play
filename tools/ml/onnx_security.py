"""Verify a pinned ONNX file and require a complete ModelAudit scan."""

import hashlib
import json
import os
import subprocess


def validate_onnx_scan(result, size):
    """Reject findings, failed checks or incomplete coverage of the ONNX file.

    Priority: P1 - Critical
    Risk: An incomplete scan could pass as a clean result.
    """
    if not (
        result["success"] is True
        and result["has_errors"] is False
        and result["incomplete_coverage"] is False
        and result["issues"] == []
        and "onnx" in result["scanner_names"]
        and result["files_scanned"] == 1
        and result["bytes_scanned"] == size
        and result["failed_checks"] == 0
        and result["total_checks"] == result["passed_checks"] > 0
    ):
        raise ValueError("ModelAudit reported findings or incomplete ONNX coverage")


def scan_onnx(model, scanner, output, expected_sha256):
    """Verify the model hash before scanning and return the number of passed checks.

    Priority: P1 - Critical
    Risk: A checksum mismatch must stop the scanner from reading unverified weights.
    """
    with model.open("rb") as file:
        if hashlib.file_digest(file, "sha256").hexdigest() != expected_sha256:
            raise ValueError("ONNX SHA-256 mismatch")
    subprocess.run(
        [
            scanner,
            "scan",
            model,
            "--no-cache",
            "--no-triage",
            "--format",
            "json",
            "--output",
            output,
        ],
        check=True,
        env={**os.environ, "PROMPTFOO_DISABLE_TELEMETRY": "1"},
    )
    result = json.loads(output.read_text())
    validate_onnx_scan(result, model.stat().st_size)
    return result["passed_checks"]
