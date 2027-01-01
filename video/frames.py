"""Read local recordings in presentation order, preserving known decode gaps."""

import argparse
from dataclasses import asdict, dataclass
from fractions import Fraction
import heapq
import json
from pathlib import Path

import av
from PIL import Image


@dataclass(frozen=True)
class Reference:
    """Identify one frame by recording, index, media time and original dimensions."""

    source_id: str
    sequence_id: str
    frame_index: int
    timestamp_ms: float | None
    width: int
    height: int


@dataclass
class Frame:
    """Pair a frame reference with decoded pixels or the reason they are missing."""

    ref: Reference
    image: Image.Image | None
    reason: str | None = None


@dataclass(frozen=True)
class Resize:
    """Fit the whole frame at top left, padding the right and bottom edges."""

    original: tuple[int, int]
    resized: tuple[int, int]
    side: int

    def source_box(self, box):
        """Undo the actual integer resize. Edges are exclusive at right/bottom.

        Priority: P1 - Critical
        Risk: Using the padded size shifts boxes in the original image.
        """
        return tuple(
            max(0.0, min(limit, value * limit / scaled))
            for value, limit, scaled in zip(box, self.original * 2, self.resized * 2, strict=True)
        )


def resize_and_pad(image: Image.Image, side: int) -> tuple[Image.Image, Resize]:
    """Fit an image into a square and return the transform back to source pixels.

    Priority: P1 - Critical
    Risk: Incorrect geometry changes both the model input and the mapped boxes.
    """
    if side <= 0:
        raise ValueError("Input size must be positive")
    longest = max(image.size)
    size = (max(1, image.width * side // longest), max(1, image.height * side // longest))
    canvas = Image.new("RGB", (side, side), (114, 114, 114))
    canvas.paste(image.resize(size, Image.Resampling.BILINEAR))
    return canvas, Resize(image.size, size, side)


def _decode_in_presentation_order(container, stream):
    """Yield images and known decode failures in presentation order.

    Priority: P1 - Critical
    Risk: A misplaced gap can associate later predictions with the wrong frame.
    """
    # A packet error can arrive *before* earlier B-frames leave the decoder.
    # Queue only failures with known presentation times, never synthesize
    # missing frames from the nominal rate (which can vary within a clip).
    pending: list[Fraction] = []
    for packet in container.demux(stream):
        # Theora uses zero-byte packets to extend a still picture. Like
        # ffprobe, count decoded images only. Keep the final decoder flush.
        if stream.codec_context.name == "theora" and packet.size == 0 and packet.pts is not None:
            continue
        try:
            decoded = packet.decode()
        except av.error.InvalidDataError:
            if packet.pts is None:
                yield None, None, "decode failed without presentation time"
            else:
                heapq.heappush(pending, packet.pts * packet.time_base)
            continue
        for frame in decoded:
            time = None if frame.pts is None else frame.pts * frame.time_base
            while pending and time is not None and pending[0] < time:
                yield heapq.heappop(pending), None, "decode failed"
            if pending and pending[0] == time:
                heapq.heappop(pending)  # the decoder recovered this frame
            if frame.is_corrupt:
                yield time, None, "corrupt frame"
            else:
                yield time, frame.to_image(), None
    for time in sorted(pending):
        yield time, None, "decode failed"


def elapsed_ms(time: Fraction | None, start: Fraction | None) -> float | None:
    """Return milliseconds from the start, or None if either timestamp is unknown.

    Priority: P1 - Critical
    Risk: An invented timestamp changes the time between observations.
    """
    if time is None or start is None:
        return None
    return round(float((time - start) * 1000), 6)


@dataclass(frozen=True)
class Recording:
    """A local clip and the identifiers used to find its frames in saved logs."""

    path: Path
    source_id: str
    sequence_id: str

    def frames(self):
        """Read the first video stream, giving each image or gap a stable frame index.

        Priority: P1 - Critical
        Risk: A shifted frame index breaks the link between predictions and pixels.
        """
        with av.open(str(self.path), options={"protocol_whitelist": "file"}) as container:
            if not container.streams.video:
                raise ValueError("Recording has no video stream")
            stream = container.streams.video[0]
            start = None if stream.start_time is None else stream.start_time * stream.time_base
            for index, (time, image, reason) in enumerate(
                _decode_in_presentation_order(container, stream)
            ):
                if index == 0 and start is None:
                    start = time
                width, height = (
                    image.size
                    if image
                    else (stream.codec_context.width, stream.codec_context.height)
                )
                ref = Reference(
                    self.source_id, self.sequence_id, index, elapsed_ms(time, start), width, height
                )
                yield Frame(ref, image, reason)

    def reopen(self, ref: Reference) -> Frame:
        """Decode a saved frame again and reject changes to its reference metadata.

        Priority: P1 - Critical
        Risk: Accepting a stale reference can return a different observation.
        """
        if (ref.source_id, ref.sequence_id) != (self.source_id, self.sequence_id):
            raise ValueError("Different recording")
        for frame in self.frames():
            if frame.ref.frame_index == ref.frame_index:
                if frame.ref != ref:
                    raise ValueError("Source frame metadata changed")
                return frame
        raise IndexError(ref.frame_index)


def main():
    """Print one JSON record per frame, including the reason for any gap.

    Priority: P3 - Routine
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clip", type=Path)
    parser.add_argument("--source", required=True)
    parser.add_argument("--sequence", required=True)
    args = parser.parse_args()
    for frame in Recording(args.clip, args.source, args.sequence).frames():
        print(json.dumps({**asdict(frame.ref), "reason": frame.reason}))


# Preserve existing Python imports.
prepare = resize_and_pad

if __name__ == "__main__":
    main()
