"""Run offline tests and report branch coverage locally and in CI.

Priority: P2 - Important
Risk: A failed or empty suite must never look like a successful test run.
"""

import json
import os
from pathlib import Path
import unittest

import coverage


def main():
    """Report branch coverage and fail if the suite fails or runs no unskipped tests."""
    measured = coverage.Coverage()
    with measured.collect():
        suite = unittest.defaultTestLoader.discover("tests/video")
        result = unittest.TextTestRunner(verbosity=2).run(suite)

    passed = result.testsRun > len(result.skipped) and result.wasSuccessful()
    summary = (
        f"{result.testsRun} tests · {len(result.failures)} failures · "
        f"{len(result.errors)} errors · {len(result.skipped)} skipped"
    )
    report = Path("build/video-coverage.json")
    report.parent.mkdir(exist_ok=True)
    measured.save()
    measured.json_report(outfile=str(report))
    totals = json.loads(report.read_text())["totals"]
    branches = f"{totals['covered_branches']} of {totals['num_branches']} branch exits covered"
    print(branches)
    measured.report()

    if path := os.getenv("GITHUB_STEP_SUMMARY"):
        with open(path, "a") as output:
            print("## Offline video tests", file=output)
            print("Passed" if passed else "Failed", file=output)
            print(f"\n{summary}\n\nSynthetic clip and controlled predictions.", file=output)
            print(f"\n### Video branch coverage\n\n{branches}\n", file=output)
            measured.report(file=output, output_format="markdown")
            print(
                "\nBrPart counts partial branches. Cover combines statements and branches. "
                "No minimum is enforced.",
                file=output,
            )
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
