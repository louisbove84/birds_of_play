import json
import unittest
from pathlib import Path

from tools.replay import group_hits


class ReplayTests(unittest.TestCase):
    def test_documented_recording(self):
        path = Path(__file__).parent / "fixtures" / "activity.json"
        recording = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(group_hits(**recording), [
            {"first_hit_ms": 1000, "last_hit_ms": 3200},
            {"first_hit_ms": 6200, "last_hit_ms": 6500},
        ])

    def test_empty_and_isolated_hits(self):
        for hits in ([], [0], [0, 501, 1002]):
            with self.subTest(hits=hits):
                self.assertEqual(group_hits(hits, 500, 3000), [])

    def test_exact_confirmation_and_just_before_quiet_timeout(self):
        self.assertEqual(group_hits([0, 500, 3499, 6498], 500, 3000), [
            {"first_hit_ms": 0, "last_hit_ms": 6498},
        ])

    def test_hit_at_timeout_starts_a_fresh_candidate(self):
        self.assertEqual(group_hits([1, 2, 3002, 3502], 500, 3000), [
            {"first_hit_ms": 1, "last_hit_ms": 2},
            {"first_hit_ms": 3002, "last_hit_ms": 3502},
        ])

    def test_invalid_timelines(self):
        for hits in (None, [-1], [3, 2], [0, 0], [0.5], [True], ["7"]):
            with self.subTest(hits=hits), self.assertRaises(ValueError):
                group_hits(hits, 500, 3000)

    def test_invalid_windows(self):
        for windows in ((0, 1), (1, -1), (0.5, 1), (1, True)):
            with self.subTest(windows=windows), self.assertRaises(ValueError):
                group_hits([], *windows)
