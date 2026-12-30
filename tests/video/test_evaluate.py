"""Independent synthetic cases for saved-run scoring, separate from detector regression."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory
import unittest

from video.evaluate import evaluate, main

EXAMPLE = Path(__file__).parent / "fixtures" / "evaluation"


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        """Copy the synthetic labels and saved runs so each test can change them safely."""
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = copytree(EXAMPLE, Path(temp.name) / "example")
        self.config = self.root / "evaluation.json"

    def update_evaluation_config(self, **changes):
        """Override selected fields in this test's copy of the evaluation file."""
        config = json.loads(self.config.read_text())
        self.config.write_text(json.dumps(config | changes))

    def test_cli_compares_only_common_reviewed_frames_and_preserves_results(self):
        """Exclude gaps and incomplete reviews across runs and refuse to overwrite results."""
        output = self.root / "results.json"
        with redirect_stdout(StringIO()):
            main([str(self.config), str(output)])
        original = output.read_bytes()
        report = json.loads(original)
        self.assertEqual(report["scored_frames"], [0, 1, 2])
        self.assertEqual(report["unreviewed_count"], 1)
        self.assertEqual(report["excluded_gap_frames"], [3])
        self.assertEqual(report["uncertain_frames"], [4])
        self.assertEqual(report["runs"]["baseline"]["gap_frames"], [3])
        candidate = report["runs"]["candidate"]
        self.assertEqual(candidate["gap_frames"], [])
        self.assertIsNone(candidate["per_class"]["person"]["recall"])
        self.assertEqual(candidate["map_at_iou"], 1.0)
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            main([str(self.config), str(output)])
        self.assertEqual(output.read_bytes(), original)

    def test_ranked_duplicates_empty_frame_and_wrong_class_have_distinct_costs(self):
        """Check precision, recall and ranking penalties against hand-counted mistakes."""
        run = evaluate(self.config)["runs"]["baseline"]
        car, dog, person = (run["per_class"][name] for name in ("car", "dog", "person"))
        self.assertEqual((car["tp"], car["fp"], car["fn"]), (1, 2, 1))
        self.assertEqual(car["precision"], 1 / 3)
        self.assertEqual(car["recall"], 0.5)
        # Empty frame FP, higher scoring duplicate wins, lower scoring duplicate loses.
        self.assertEqual(
            [
                (p["frame_index"], p["prediction_index"], p["label_index"])
                for p in car["predictions"]
            ],
            [(1, 0, None), (0, 2, 0), (0, 0, None)],
        )
        self.assertEqual(car["missed_labels"], [{"frame_index": 2, "label_index": 0}])
        self.assertEqual((dog["fn"], person["fp"]), (1, 1))
        self.assertIsNone(dog["precision"])
        self.assertIsNone(person["ap"])
        # Only one recall step (1/2) at precision 1/2. The missed dog contributes zero AP.
        self.assertEqual(car["ap"], 0.25)
        self.assertEqual(run["map_at_iou"], 0.125)

    def test_rescoring_saved_predictions_respects_threshold_boundaries(self):
        """Rescore fixed predictions at and around the confidence and overlap boundaries."""
        self.update_evaluation_config(classes=["car"], runs={"one": "candidate"})
        for confidence, iou, expected in [
            (0.5, 0.5, (2, 0, 0)),
            (0.51, 0.5, (1, 0, 1)),
            (0.5, 0.51, (1, 1, 1)),
        ]:
            with self.subTest(confidence=confidence, iou=iou):
                self.update_evaluation_config(confidence_threshold=confidence, iou_threshold=iou)
                car = evaluate(self.config)["runs"]["one"]["per_class"]["car"]
                self.assertEqual((car["tp"], car["fp"], car["fn"]), expected)
                if confidence == 0.5:
                    self.assertEqual(car["predictions"][1]["best_available_iou"], 0.5)

    def test_new_class_and_two_overlapping_objects_use_best_remaining_label(self):
        """Match each prediction once even when two objects of a custom class overlap."""
        self.update_evaluation_config(classes=["widget"], runs={"custom": "candidate"})
        for path in (
            self.root / "candidate/run.json",
            self.root / "candidate/frames.jsonl",
            self.root / "labels.jsonl",
        ):
            path.write_text(path.read_text().replace('"car"', '"widget"'))
        labels = self.root / "labels.jsonl"
        row = json.loads(labels.read_text().splitlines()[0])
        row["boxes"] = [{"class": "widget", "box": [0, 0, 12, 20]}, row["boxes"][0]]
        labels.write_text(json.dumps(row) + "\n")
        log = self.root / "candidate/frames.jsonl"
        rows = log.read_text().splitlines()
        first = json.loads(rows[0])
        first["detections"][1] = {"class": "widget", "box": [0, 0, 16, 20], "confidence": 0.7}
        rows[0] = json.dumps(first)
        log.write_text("\n".join(rows) + "\n")
        result = evaluate(self.config)["runs"]["custom"]["per_class"]["widget"]
        self.assertEqual([p["label_index"] for p in result["predictions"]], [1, 0])

    def test_rejects_unsupported_or_impossible_scoring_requests(self):
        """Reject unknown fields, invalid thresholds and classes missing from review."""
        cases: list[tuple[dict, str]] = [
            ({"classes": ["missing"]}, "not reviewed"),
            ({"confidence_threshold": 0.1}, "lower saved"),
            ({"iou_threshold": 0}, "IoU"),
            ({"iou_threshold": True}, "IoU"),
            ({"classses": ["car"]}, "unknown config"),
        ]
        for changes, message in cases:
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, message):
                self.config.write_bytes((EXAMPLE / "evaluation.json").read_bytes())
                self.update_evaluation_config(**changes)
                evaluate(self.config)

    def test_rejects_target_excluded_by_the_saved_detector(self):
        """A run filtered to other classes cannot establish misses for a requested class."""
        path = self.root / "candidate/run.json"
        manifest = json.loads(path.read_text())
        manifest["detector"]["classes"].remove("dog")
        path.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "unavailable.*dog"):
            evaluate(self.config)

    def test_rejects_mismatched_evidence_instead_of_counting_a_miss(self):
        """Reject broken links between frames, labels and predictions before scoring."""
        for file, field, value, message in [
            ("labels.jsonl", "source_sha256", "a" * 64, "source mismatch"),
            ("labels.jsonl", "width", 101, "Size mismatch"),
            ("labels.jsonl", "reviewed_classes", ["car", "dog"], "not reviewed"),
            ("labels.jsonl", "boxes", [{"class": "car", "box": [0, 0, 101, 20]}], "Invalid box"),
            ("baseline/frames.jsonl", "run_id", "another", "identity mismatch"),
            ("baseline/frames.jsonl", "frame_index", 1, "unordered"),
            ("baseline/frames.jsonl", "detections", None, "box list"),
        ]:
            with self.subTest(field=field):
                path = self.root / file
                original = path.read_text()
                rows = original.splitlines()
                rows[0] = json.dumps(json.loads(rows[0]) | {field: value})
                path.write_text("\n".join(rows) + "\n")
                with self.assertRaisesRegex(ValueError, message):
                    evaluate(self.config)
                path.write_text(original)
