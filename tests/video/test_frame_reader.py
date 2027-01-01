from dataclasses import replace
from fractions import Fraction
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

from video.frames import Recording, elapsed_ms, resize_and_pad

FIXTURES = Path(__file__).parent / "fixtures" / "frames"
SPEC = json.loads((FIXTURES / "numbered.json").read_text())
CLIP = Recording(FIXTURES / SPEC["file"], SPEC["source_id"], SPEC["sequence_id"])


class FrameTests(unittest.TestCase):
    def test_repeatable_presentation_order(self):
        """Repeated reads must reproduce the fixture timestamps, indices and pixels.

        Priority: P1 - Critical
        Protects: video.frames.Recording.frames
        """
        self.assertEqual(hashlib.sha256(CLIP.path.read_bytes()).hexdigest(), SPEC["sha256"])
        first = list(CLIP.frames())
        self.assertEqual([f.ref.frame_index for f in first], list(range(10)))
        self.assertEqual([f.ref.timestamp_ms for f in first], SPEC["timestamps_ms"])
        for a, b in zip(first, CLIP.frames(), strict=True):
            self.assertEqual(a.ref, b.ref)
            self.assertEqual(a.image.tobytes(), b.image.tobytes())

    def test_reopen_requires_matching_frame_metadata(self):
        """Reopening must reproduce the pixels and reject stale or out-of-range references.

        Priority: P1 - Critical
        Protects: video.frames.Recording.reopen
        """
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
        ):
            with self.assertRaises(ValueError):
                CLIP.reopen(invalid)
        with self.assertRaises(IndexError):
            CLIP.reopen(replace(ref, frame_index=10))

    def test_elapsed_time_stays_unknown_if_either_timestamp_is_missing(self):
        """Missing timestamps must stay unknown so they cannot look like time zero.

        Priority: P1 - Critical
        Protects: video.frames.elapsed_ms
        """
        self.assertIsNone(elapsed_ms(None, Fraction(0)))
        self.assertIsNone(elapsed_ms(Fraction(1), None))

    def test_damaged_packet_preserves_later_references(self):
        """Corrupt one packet and check that only its frame becomes a gap.

        Priority: P1 - Critical
        Protects: video.frames._decode_in_presentation_order
        """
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

    def test_padded_box_maps_back_to_source_pixels(self):
        """Check the padding color and map a known rectangle back to the original frame.

        Priority: P1 - Critical
        Protects: video.frames.resize_and_pad, video.frames.Resize.source_box
        """
        for frame in CLIP.frames():
            padded, geometry = resize_and_pad(frame.image, 640)
            self.assertEqual(padded.size, (640, 640))
            self.assertEqual(padded.getpixel((0, 360)), (114, 114, 114))
            self.assertEqual(
                list(geometry.source_box([72, 272 / 3, 368, 848 / 3])), SPEC["source_box"]
            )

    def test_portrait_rounding_and_clipping(self):
        """Use the rounded resize width and clip boxes at the original image boundaries.

        Priority: P1 - Critical
        Protects: video.frames.Resize.source_box
        """
        _, scale = resize_and_pad(Image.new("RGB", (301, 500)), 640)
        self.assertEqual(scale.resized, (385, 640))
        self.assertEqual(scale.source_box((-1, 0, 385, 640)), (0, 0, 301, 500))
        self.assertEqual(scale.source_box((0, 0, 640, 640)), (0, 0, 301, 500))
