from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from importlib.metadata import EntryPoint, EntryPoints
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import av
import numpy as np
from PIL import Image

from video.detect import main, run
from video.frames import Recording, Resize
from video.render import annotated, render
from video.yolox import CLASSES, GRID, select

CLIP = Recording(Path(__file__).parent / "fixtures/frames/numbered.mp4", "synthetic", "numbered")


class FakeDetector:
    settings = {"name": "controlled test"}
    calls = 0

    def predict(self, image):
        self.calls += 1
        if self.calls == 1:
            return [{"class": "car", "box": box, "confidence": 0.86}
                    for box in ([30, 50, 100, 135], [220, 75, 345, 160])]
        if self.calls == 3:
            raise RuntimeError("forced failure")
        return []


class SelectionTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.model = self.root / "weights"

    def invoke(self, output, *options):
        with redirect_stdout(StringIO()):
            main([str(CLIP.path), str(self.model), str(output), "--source", "synthetic",
                  "--sequence", "numbered", "--classes", "car",
                  "--confidence", "0.4", "--nms", "0.6", *options])

    def test_default_explicit_and_alternate_use_the_same_log_and_replay(self):
        plugin = EntryPoint(name="alternate", value=f"{__name__}:alternate",
                            group="birds_of_play.detectors")
        results = []
        with (
            patch("video.detect.entry_points", return_value=EntryPoints([plugin])) as discover,
            patch("video.yolox.YoloX", side_effect=[FakeDetector(), FakeDetector()]) as builtin,
            patch(f"{__name__}.alternate", create=True, return_value=FakeDetector()) as alternate,
        ):
            for name in ("default", "yolox", "alternate"):
                output = self.root / name
                options = [] if name == "default" else ["--detector", name]
                self.invoke(output, *options)
                manifest = json.loads((output / "run.json").read_text())
                expected = "yolox" if name == "default" else name
                self.assertEqual(manifest["detector"]["adapter"], expected)
                self.assertEqual(manifest["gaps"], 1)
                log = output / "frames.jsonl"
                rows = [json.loads(line) for line in log.read_text().splitlines()]
                for row in rows:
                    self.assertEqual(row.pop("run_id"), manifest["run_id"])
                self.assertEqual(len(list(annotated(CLIP.path, output))), 10)
                results.append(rows)
            discover.assert_called_with(group="birds_of_play.detectors")
            self.assertEqual(builtin.call_count, 2)
            for factory in (builtin, alternate):
                factory.assert_called_with(self.model, classes=["car"], confidence=0.4, nms=0.6)
            alternate.assert_called_once()
        self.assertEqual(results[0], results[1])
        self.assertEqual(results[0], results[2])

    def test_unknown_duplicate_and_broken_adapters_fail_before_writing(self):
        bad = EntryPoint(name="broken", value="missing_adapter:load", group="birds_of_play.detectors")
        output = self.root / "run"
        for name, entries, message in [("unknown", [], "invalid choice"),
                                      ("broken", [bad, bad], "found 2"),
                                      ("broken", [bad], "missing_adapter")]:
            error = StringIO()
            with (
                self.subTest(name=name, count=len(entries)),
                redirect_stderr(error),
                patch("video.detect.entry_points", return_value=EntryPoints(entries)),
            ):
                with self.assertRaises(SystemExit) as exc:
                    self.invoke(output, "--detector", name)
                self.assertEqual(exc.exception.code, 2)
                self.assertIn(message, error.getvalue())
                self.assertFalse(output.exists())


class DetectionTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.output = self.root / "run"
        self.detector = FakeDetector()
        self.manifest = run(CLIP, self.detector, self.output)
        self.log = self.output / "frames.jsonl"
        self.records = [json.loads(line) for line in self.log.read_text().splitlines()]

    def test_separate_empty_and_failed_inference(self):
        self.assertEqual(self.manifest["gaps"], 1)
        self.assertEqual(self.manifest["frames"], 10)
        self.assertEqual(self.detector.calls, 10)
        a, b, c = self.records[:3]
        self.assertEqual([d["class"] for d in a["detections"]], ["car", "car"])
        self.assertEqual((b["status"], b["detections"]), ("ok", []))
        self.assertEqual((c["status"], c["detections"]), ("gap", None))
        self.assertIn("inference failed", c["reason"])
        self.assertTrue(all(r["run_id"] == self.manifest["run_id"] for r in self.records))

    def test_failed_decode_skips_inference(self):
        data = bytearray(CLIP.path.read_bytes())
        spec = json.loads(CLIP.path.with_suffix(".json").read_text())["corruption"]
        offset = spec["offset_bytes"]
        data[offset:offset+4] = bytes.fromhex(spec["replace_hex"])
        damaged = replace(CLIP, path=self.root / "damaged.mp4")
        damaged.path.write_bytes(data)
        adapter = FakeDetector()
        directory = self.root / "damaged"
        run(damaged, adapter, directory)
        self.assertEqual(adapter.calls, 9)
        rec = json.loads((directory / "frames.jsonl").read_text().splitlines()[2])
        self.assertEqual((rec["status"], rec["detections"], rec["reason"]),
                         ("gap", None, "decode failed"))

    def test_replay_without_inference(self):
        png, mp4 = self.root / "frame.png", self.root / "overlay.mp4"
        render(CLIP.path, self.output, png, 0)
        render(CLIP.path, self.output, mp4)
        self.assertEqual(self.detector.calls, 10)
        with Image.open(png) as image:
            self.assertEqual(image.getpixel((30, 80)), (64, 245, 188))
            self.assertEqual(image.getpixel((344, 120)), (64, 245, 188))
            with av.open(str(mp4)) as video:
                frames = list(video.decode(video=0))
                self.assertEqual([round(f.time*1000) for f in frames], list(range(0, 2000, 200)))
                # The MP4 uses lossy compression. Compare the two label regions.
                delta = np.abs(np.array(frames[0].to_image(), dtype=float) - np.array(image))
                self.assertLess(delta[25:50, 30:100].mean(), 18)
                self.assertLess(delta[50:75, 220:290].mean(), 18)

    def test_incomplete_or_mismatched_logs_rejected(self):
        lines = self.log.read_text().splitlines(True)
        for invalid in (lines[:-1], lines[::-1], lines + lines[:1]):
            self.log.write_text("".join(invalid))
            with self.assertRaises(ValueError):
                list(annotated(CLIP.path, self.output))
        with self.assertRaises(ValueError):
            list(annotated(self.log, self.output))

    def test_no_overwrite(self):
        with self.assertRaises(FileExistsError):
            run(CLIP, self.detector, self.output)
        with self.assertRaises(FileExistsError):
            render(CLIP.path, self.output, self.log)

    def test_invalid_predictions_become_gaps(self):
        output = self.root / "invalid"
        outside = {"class": "dog", "confidence": 0.9, "box": [-1, 4, 10, 20]}
        with patch.object(self.detector, "predict", side_effect=[None, [outside]] + [[]] * 8):
            self.assertEqual(run(CLIP, self.detector, output)["gaps"], 2)
        rows = [json.loads(line) for line in (output / "frames.jsonl").read_text().splitlines()]
        self.assertEqual([row["detections"] for row in rows[:3]], [None, None, []])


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
