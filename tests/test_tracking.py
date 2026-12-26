import json
from copy import deepcopy
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from tools.track import replay

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/tracking.json"


def paths(result):
    by_id = {}
    for frame in result["frames"]:
        for box in frame["detections"] or []:
            by_id.setdefault(box["track_id"], []).append((frame["index"], box["bbox"][0]))
    return by_id


class TrackingTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(FIXTURE.read_text())
        self.frames = self.data["frames"]

    def test_paths_follow_geometry_even_after_order_and_class_change(self):
        expected = {
            1: [(i, 12 + 56 * i) for i in range(10)],
            2: [(i, 510 - 56 * min(i, 6)) for i in range(11)],
        }
        self.assertEqual(paths(replay(self.data)), expected)
        for frame in self.frames:
            if frame["detections"]:
                frame["detections"].reverse()
                for box in frame["detections"]:
                    box["label"] = "other"
        self.assertEqual(paths(replay(self.data)), expected)

    def test_gap_has_no_sighting_and_empty_closes_tracks(self):
        self.frames[1]["detections"] = None
        self.frames[2]["detections"] = self.frames[0]["detections"]
        self.frames[3]["detections"] = []
        self.frames[4]["detections"] = self.frames[0]["detections"]
        result = replay(self.data)["frames"]
        self.assertIsNone(result[1]["detections"])
        self.assertEqual(result[3]["detections"], [])
        self.assertEqual([d["track_id"] for d in result[2]["detections"]], [1, 2])
        self.assertEqual([d["track_id"] for d in result[4]["detections"]], [3, 4])

    def test_touching_edges_and_different_labels_start_new_tracks(self):
        self.frames[1]["detections"] = [
            {"label": "object", "bbox": [120, 50, 228, 120]},
            {"label": "other", "bbox": [510, 190, 618, 260]},
        ]
        second = replay(self.data)["frames"][1]
        self.assertEqual([d["track_id"] for d in second["detections"]], [3, 4])

    def test_ambiguous_overlap_never_reuses_an_id_twice(self):
        # Both new boxes overlap the same old box.
        self.frames[1]["detections"] = [
            {"label": "object", "bbox": [12, 50, 60, 120]},
            {"label": "object", "bbox": [70, 50, 120, 120]},
        ]
        del self.frames[1]["timestamp_ms"]
        second = replay(self.data)["frames"][1]
        self.assertEqual([d["track_id"] for d in second["detections"]], [3, 4])
        self.assertIsNone(second["timestamp_ms"])

    def test_corrupt_checkpoint_does_not_change_history(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.json"
            replay(self.data, path, 3)
            state = json.loads(path.read_text())
            state["assignments"][0] = [1, 1]
            path.write_text(json.dumps(state))
            with self.assertRaisesRegex(ValueError, "damaged checkpoint"):
                replay(self.data, path)

    def test_invalid_inputs(self):
        for field, value in (("index", 0), ("timestamp_ms", -1), ("detections", {})):
            with self.subTest(field=field), self.assertRaises(ValueError):
                invalid = deepcopy(self.data)
                invalid["frames"][1][field] = value
                replay(invalid)
        for bbox in ([0, 0, 0, 1], [-1, 0, 1, 1], [1, 2, 3], [0, 0, True, 1]):
            with self.subTest(bbox=bbox), self.assertRaises(ValueError):
                self.frames[0]["detections"][0]["bbox"] = bbox
                replay(self.data)

    def test_resume_in_fresh_process(self):
        with TemporaryDirectory() as tmp:
            checkpoint = Path(tmp) / "progress.json"
            clip = Path(tmp) / "input.json"
            clip.write_bytes(FIXTURE.read_bytes())
            cmd = [sys.executable, str(ROOT / "tools/track.py"), str(clip)]
            full = subprocess.check_output(cmd)
            cmd += ["--checkpoint", str(checkpoint)]
            partial = json.loads(subprocess.check_output(cmd + ["--stop-after", "5"]))
            self.assertEqual(len(partial["frames"]), 5)
            self.assertTrue(checkpoint.is_file())
            self.assertEqual(subprocess.check_output(cmd), full)
            self.assertEqual(subprocess.check_output(cmd), full)
            self.data["source_id"] = "another"
            clip.write_text(json.dumps(self.data))
            failure = subprocess.run(cmd, capture_output=True)
            self.assertNotEqual(failure.returncode, 0)
            self.assertIn(b"checkpoint", failure.stderr)
