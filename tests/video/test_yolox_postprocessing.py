"""Check how YOLOX turns a raw grid into filtered boxes in source pixels.

Priority: P1 - Critical
Risk: Wrong scores or suppression can drop objects or count them twice.
"""

import unittest
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import Mock, patch

import numpy as np
from PIL import Image

from video.frames import Resize
from video.yolox import CLASSES, GRID, YoloX, select


class YoloXTests(unittest.TestCase):
    def test_raw_grid_class_filter_and_suppression(self):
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

    def test_predict_preserves_resized_pixels_in_bgr_float32_order(self):
        """Inspect the actual input tensor at the ONNX boundary without loading weights."""
        model = Mock()
        model.open.return_value = BytesIO(b"synthetic weights")
        with patch("video.yolox.ort") as runtime:
            runtime.__version__ = "test"
            session = runtime.InferenceSession.return_value
            session.get_inputs.return_value = [
                SimpleNamespace(name="pixels", shape=[1, 3, 640, 640])
            ]
            session.get_outputs.return_value = [SimpleNamespace(shape=[1, 8400, 85])]
            session.run.return_value = [np.zeros((1, 8400, 85), dtype=np.float32)]
            detector = YoloX(model)
            detector.predict(Image.new("RGB", (2, 1), (10, 20, 30)))

        tensor = session.run.call_args.args[1]["pixels"]
        self.assertEqual(tensor.shape, (1, 3, 640, 640))
        self.assertEqual(tensor.dtype, np.float32)
        np.testing.assert_array_equal(tensor[0, :, 319, 639], [30, 20, 10])
        np.testing.assert_array_equal(tensor[0, :, 320, 639], [114, 114, 114])

    def test_invalid_grid_shape_and_nonfinite_scores_are_rejected(self):
        """Malformed model output must fail even when no box would pass the cutoff."""
        geometry = Resize((640, 640), (640, 640), 640)
        rows = np.zeros((8400, 85), dtype=np.float32)
        with self.assertRaisesRegex(ValueError, "Unexpected YOLOX output"):
            select(rows[:-1], geometry, CLASSES, 0.25, 0.45)
        rows[0, 4] = np.nan
        with self.assertRaisesRegex(ValueError, "Unexpected YOLOX output"):
            select(rows, geometry, CLASSES, 0.25, 0.45)
