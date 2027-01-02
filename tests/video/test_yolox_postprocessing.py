"""Check how YOLOX turns a raw grid into filtered boxes in source pixels.

Priority: P1 - Critical
Risk: Wrong scores or suppression can drop objects or count them twice.
"""

import unittest

import numpy as np

from video.frames import Resize
from video.yolox import CLASSES, GRID, select


class YoloXTests(unittest.TestCase):
    def test_raw_grid_class_filter_and_suppression(self):
        """Check source coordinates, combined scores and per-class suppression on a raw grid."""
        rows = np.zeros((8400, 85), dtype=np.float32)
        for i, name in enumerate(["car", "car", "bird", "bird"]):
            x, y, stride = GRID[i]
            rows[i, :2] = [10 - x, 10 - y]
            rows[i, 2:4] = np.log(40 / stride)
            rows[i, 4] = 0.5 if i != 3 else 0.1
            rows[i, 5 + CLASSES.index(name)] = 0.9
        scale = Resize((320, 240), (640, 480), 640)
        result = select(rows, scale, CLASSES, 0.25, 0.45)
        self.assertEqual([r["class"] for r in result], ["car", "bird"])
        self.assertAlmostEqual(result[0]["confidence"], 0.45)
        np.testing.assert_allclose(result[0]["box"], [30, 30, 50, 50])
        self.assertEqual(select(rows, scale, ["bird"], 0.25, 0.45), result[1:])
        self.assertEqual(select(rows, scale, CLASSES, 0.5, 0.45), [])
