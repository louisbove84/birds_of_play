"""Check frame order, timestamps, decoding failures and coordinate transforms.

Priority: P1 - Critical
Risk: An incorrect reference or scale can silently shift later observations.
"""

from dataclasses import replace
from fractions import Fraction
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

import av
from PIL import Image

from video.frames import Recording, elapsed_ms, prepare

FIXTURES = Path(__file__).parent / "fixtures" / "frames"
SPEC = json.loads((FIXTURES / "numbered.json").read_text())
CLIP = Recording(FIXTURES / SPEC["file"], SPEC["source_id"], SPEC["sequence_id"])


class FrameTests(unittest.TestCase):
    def test_repeatable_presentation_order(self):
        self.assertEqual(hashlib.sha256(CLIP.path.read_bytes()).hexdigest(), SPEC["sha256"])
        first = list(CLIP.frames())
        self.assertEqual([f.ref.frame_index for f in first], list(range(10)))
        self.assertEqual([f.ref.timestamp_ms for f in first], SPEC["timestamps_ms"])
        for a, b in zip(first, CLIP.frames(), strict=True):
            self.assertEqual(a.ref, b.ref)
            self.assertEqual(a.image.tobytes(), b.image.tobytes())

    def test_reopen(self):
        original = list(CLIP.frames())[3]
        ref = original.ref
        self.assertEqual((ref.width, ref.height, ref.timestamp_ms), (480, 270, 600))
        reopened = CLIP.reopen(ref).image
        if reopened is None or original.image is None:
            self.fail("Expected the original and reopened frame to decode")
        self.assertEqual(reopened.tobytes(), original.image.tobytes())
        for invalid in (
            replace(ref, source_id="other"),
            replace(ref, sequence_id="other"),
            replace(ref, timestamp_ms=601),
            replace(ref, width=ref.width + 1),
            replace(ref, height=ref.height + 1),
        ):
            with self.assertRaises(ValueError):
                CLIP.reopen(invalid)
        with self.assertRaises(IndexError):
            CLIP.reopen(replace(ref, frame_index=10))

    def test_unknown_time(self):
        self.assertIsNone(elapsed_ms(None, Fraction(0)))
        self.assertIsNone(elapsed_ms(Fraction(1), None))

    def test_damaged_packet_preserves_later_references(self):
        damage = SPEC["corruption"]
        content = bytearray(CLIP.path.read_bytes())
        offset = damage["offset_bytes"]
        value = bytes.fromhex(damage["replace_hex"])
        content[offset : offset + len(value)] = value
        with TemporaryDirectory() as temp:
            copy = replace(CLIP, path=Path(temp) / "copy.mp4")
            copy.path.write_bytes(content)
            for good, test in zip(CLIP.frames(), copy.frames(), strict=True):
                self.assertEqual(good.ref, test.ref)
                if test.ref.frame_index == damage["gap_index"]:
                    self.assertIsNone(test.image)
                    self.assertEqual(test.reason, "decode failed")
                else:
                    self.assertEqual(good.image.tobytes(), test.image.tobytes())

    def test_fixed_rectangle(self):
        for frame in CLIP.frames():
            padded, geometry = prepare(frame.image, 640)
            self.assertEqual(padded.size, (640, 640))
            self.assertEqual(padded.getpixel((0, 360)), (114, 114, 114))
            self.assertEqual(
                list(geometry.source_box([72, 272 / 3, 368, 848 / 3])), SPEC["source_box"]
            )

    def test_portrait_rounding_and_clipping(self):
        _, scale = prepare(Image.new("RGB", (301, 500)), 640)
        self.assertEqual(scale.resized, (385, 640))
        # Half of the actual 385-pixel width maps to half of the original 301.
        self.assertEqual(scale.source_box((0, 0, 192.5, 320)), (0, 0, 150.5, 250))
        self.assertEqual(scale.source_box((-1, 0, 385, 640)), (0, 0, 301, 500))
        self.assertEqual(scale.source_box((0, 0, 640, 640)), (0, 0, 301, 500))

    def test_recovered_frame_sets_time_zero_without_a_duplicate_gap(self):
        """Recover a failed packet at 2 s, then read another image 250 ms later."""
        clock = Fraction(1, 1000)
        failed = Mock(pts=2000, time_base=clock)
        failed.decode.side_effect = av.error.InvalidDataError(1, "damaged packet")
        recovered = Mock(pts=2000, time_base=clock, is_corrupt=False)
        later = Mock(pts=2250, time_base=clock, is_corrupt=False)
        recovered.to_image.return_value = Image.new("RGB", (2, 2), "red")
        later.to_image.return_value = Image.new("RGB", (2, 2), "blue")
        packet = Mock()
        packet.decode.return_value = [recovered, later]
        with patch("video.frames.av.open") as open_clip:
            container = open_clip.return_value.__enter__.return_value
            container.streams.video = [Mock(start_time=None)]
            container.demux.return_value = [failed, packet]
            frames = list(CLIP.frames())

        self.assertEqual([f.ref.timestamp_ms for f in frames], [0, 250])
        self.assertEqual([f.reason for f in frames], [None, None])
        self.assertEqual(frames[0].image.getpixel((0, 0)), (255, 0, 0))
