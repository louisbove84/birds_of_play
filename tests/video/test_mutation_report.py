"""Exercise the reporter against a tiny independent test and a disposable source file."""

from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from tools.ci import mutation_report


class MutationReportTests(unittest.TestCase):
    def test_only_new_assertion_failures_count_as_caught(self):
        """A passing test, broken import or failing baseline must never earn credit."""
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "tools/ci").mkdir(parents=True)
            copyfile(mutation_report.__file__, root / "tools/ci/mutation_report.py")
            (root / "tests/video").mkdir(parents=True)
            (root / "tests/video/test_sample.py").write_text(
                "import unittest\n"
                "from sample import value\n"
                "class Sample(unittest.TestCase):\n"
                "    def test_positive(self):\n"
                "        self.assertGreater(value, 0)\n"
            )
            for original, changed, expected in (
                ("1", "0", "Caught"),
                ("1", "2", "Survived"),
                ("1", "undefined_name", "Inconclusive"),
                ("0", "1", "Inconclusive"),
            ):
                with self.subTest(original=original, changed=changed):
                    source = root / "sample.py"
                    source.write_text(f"value = {original}\n")
                    fault = mutation_report.Fault(
                        "Change value", "sample.py", original, changed, "test_sample.py"
                    )
                    outcome, _ = mutation_report.check_fault(root, fault)
                    self.assertEqual(outcome, expected)
                    self.assertEqual(source.read_text(), f"value = {original}\n")
