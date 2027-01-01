"""Check whether focused offline tests notice deliberate faults in disposable copies."""

from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


@dataclass(frozen=True)
class Fault:
    """One uniquely located change and the test module expected to catch it."""

    name: str
    source: str
    before: str
    after: str
    tests: str


FAULTS = (
    Fault(
        "Misstate media time",
        "video/frames.py",
        "float((time - start) * 1000)",
        "float((time - start) * 100)",
        "test_frame_reader.py",
    ),
    Fault(
        "Scale by the padded edge",
        "video/frames.py",
        "value * limit / scaled",
        "value * limit / self.side",
        "test_frame_reader.py",
    ),
    Fault(
        "Log a failed frame as empty",
        "video/detect.py",
        '"detections": boxes,',
        '"detections": boxes or [],',
        "test_detection_logging.py",
    ),
    Fault(
        "Ignore objectness in the score",
        "video/yolox.py",
        "rows[:, 4] * rows[np.arange(len(rows)), best + 5]",
        "rows[np.arange(len(rows)), best + 5]",
        "test_yolox_postprocessing.py",
    ),
    Fault(
        "Drop an exact cutoff match",
        "video/yolox.py",
        "scores >= confidence",
        "scores > confidence",
        "test_yolox_postprocessing.py",
    ),
    Fault(
        "Accept a changed class",
        "tools/ml/detection_regression.py",
        'a["class"] != b["class"]',
        "False",
        "test_detection_regression.py",
    ),
)


def probe(pattern: str) -> None:
    """Run one module in a fresh interpreter and separate assertion failures from errors."""
    suite = unittest.defaultTestLoader.discover("tests/video", pattern=pattern)
    result = unittest.TestResult()
    suite.run(result)
    if (
        not result.testsRun
        or result.skipped
        or result.errors
        or result.unexpectedSuccesses
        or result.expectedFailures
    ):
        raise RuntimeError("Missing, skipped or broken tests")
    # Subtest parameters can contain input data. Report only the method name.
    failures = [test.id().split(" ", 1)[0] for test, _ in result.failures]
    print(json.dumps([result.testsRun, failures]))


def run_tests(directory: Path, pattern: str) -> tuple[int, list[str]]:
    """Read the test count and failed assertions without importing mutated code here."""
    run = subprocess.run(
        [sys.executable, "-E", "-s", "-B", "-m", "tools.ci.mutation_report", "--probe", pattern],
        cwd=directory,
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    count, failures = json.loads(run.stdout)
    return count, failures


def check_fault(directory: Path, fault: Fault) -> tuple[str, str]:
    """Compare the same tests before and after one change in an isolated workspace."""
    path = directory / fault.source
    source = path.read_text()
    if source.count(fault.before) != 1 or fault.before == fault.after:
        return "Inconclusive", "Missing, ambiguous or unchanged target"
    phase = "Baseline"
    try:
        count, failures = run_tests(directory, fault.tests)
        if failures:
            return "Inconclusive", "Baseline failed"
        phase = "Mutation"
        path.write_text(source.replace(fault.before, fault.after))
        changed_count, failures = run_tests(directory, fault.tests)
        if changed_count != count:
            return "Inconclusive", "Test count changed"
        if failures:
            return "Caught", failures[0]
        return "Survived", fault.tests
    except subprocess.TimeoutExpired:
        return "Inconclusive", f"{phase} timed out"
    except (subprocess.CalledProcessError, ValueError):
        return "Inconclusive", f"{phase} test error or invalid result"
    finally:
        path.write_text(source)


def inspect_fault(fault: Fault) -> tuple[str, str]:
    """Copy only the offline code and synthetic fixture needed by these tests."""
    with TemporaryDirectory() as temp:
        directory = Path(temp)
        for folder in ("video", "tools/ci", "tools/ml", "tests/video"):
            (directory / folder).mkdir(parents=True)
            for file in Path(folder).glob("*.py"):
                shutil.copyfile(file, directory / file)
        frames = Path("tests/video/fixtures/frames")
        shutil.copytree(frames, directory / frames)
        return check_fault(directory, fault)


def main() -> None:
    """Print an advisory Markdown report without imposing a mutation score threshold."""
    totals: Counter[str] = Counter()
    print("## Critical video mutations\n")
    print("Informational only. Each change requires a passing baseline.\n")
    print("| Fault | Source | Outcome | First failing test or detail |")
    print("| --- | --- | --- | --- |")
    for fault in FAULTS:
        try:
            outcome, detail = inspect_fault(fault)
        except OSError as exc:
            outcome, detail = "Inconclusive", type(exc).__name__
        totals[outcome] += 1
        print(f"| {fault.name} | `{fault.source}` | **{outcome}** | `{detail}` |")
    print(
        f"\n{totals['Caught']} caught · {totals['Survived']} survived · {totals['Inconclusive']} inconclusive"
    )
    print(
        "\nReview survivors for missing assertions or equivalent behavior. Investigate inconclusive runs separately."
    )


if __name__ == "__main__":
    if sys.argv[1:2] == ["--probe"]:
        probe(sys.argv[2])
    else:
        main()
