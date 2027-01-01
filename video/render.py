"""Recreate a silent MP4 or one PNG from a recording and its saved predictions."""

import argparse
from dataclasses import asdict
from fractions import Fraction
import json
from pathlib import Path

import av
from PIL import Image, ImageDraw, ImageFont

from .detect import file_sha256
from .frames import Recording


def draw_detection_overlay(image, record):
    """Draw the saved boxes and scores or explain why this frame has no prediction.

    Priority: P3 - Routine
    """
    canvas = image.copy() if image else Image.new("RGB", (record["width"], record["height"]))
    draw = ImageDraw.Draw(canvas)
    font_size = max(13, min(28, canvas.width // 40))
    font = ImageFont.load_default(size=font_size)
    if record["status"] == "gap":
        draw.text(
            (8, 8),
            "Gap: " + record["reason"],
            font=font,
            fill="#ffcb74",
            stroke_width=2,
            stroke_fill="black",
        )
        return canvas
    for detection in record["detections"]:
        left, top, right, bottom = detection["box"]
        label = f"{detection['class']}  {detection['confidence']:.0%}"
        w = int(draw.textlength(label, font=font)) + 12
        h = font_size + 9
        x = max(0, min(int(left), canvas.width - w))
        y = int(top) - h if top >= h else int(top)
        color = "#40f5bc"
        draw.rectangle(
            (left, top, max(left, right - 1), max(top, bottom - 1)), outline=color, width=2
        )
        draw.rectangle((x, y, x + w, y + h), fill=color)
        draw.text((x + 6, y + 2), label, fill="#071a26", font=font)
    return canvas


def iter_annotated_frames(clip, directory):
    """Match log entries to source frames and yield each reference with its overlay.

    Priority: P1 - Critical
    Risk: A mismatched log can draw plausible boxes on the wrong recording.
    """
    manifest = json.loads((directory / "run.json").read_text())
    if file_sha256(clip) != manifest["source_sha256"]:
        raise ValueError("Source recording changed")
    recording = Recording(clip, manifest["source_id"], manifest["sequence_id"])
    count = 0
    with (directory / "frames.jsonl").open() as log:
        for frame, line in zip(recording.frames(), log, strict=True):
            record = json.loads(line)
            expected = {**asdict(frame.ref), "run_id": manifest["run_id"]}
            if any(record[k] != value for k, value in expected.items()):
                raise ValueError("Prediction does not match its source frame or run")
            if frame.reason and record["status"] != "gap":
                raise ValueError("Source frame no longer decodes")
            count += 1
            yield frame.ref, draw_detection_overlay(frame.image, record)
    if count != manifest["frames"]:
        raise ValueError("Incomplete prediction log")


def write_video(frames, output, rate):
    """Encode a silent MP4 using the original presentation times.

    Priority: P2 - Important
    """
    # Use media time rather than an assumed frame rate. Never silently speed
    # up a recording with unknown timestamps. PNG replay still works for it.
    clock = Fraction(1, 90000)
    last = -1
    with av.open(output, mode="w", format="mp4") as target:
        stream = target.add_stream("libx264", rate=rate)
        stream.codec_context.time_base = clock
        stream.codec_context.pix_fmt = "yuv420p"
        stream.codec_context.options = {"crf": "18", "preset": "fast"}
        for ref, image in frames:
            if ref.timestamp_ms is None:
                raise ValueError("Missing media time. Use --frame for PNG output.")
            pts = round(ref.timestamp_ms * 90)
            if pts <= last:
                raise ValueError("Expected increasing presentation times")
            if last == -1:
                stream.codec_context.width, stream.codec_context.height = image.size
                if image.width % 2 or image.height % 2:
                    stream.codec_context.pix_fmt = "yuv444p"
            elif image.size != (stream.codec_context.width, stream.codec_context.height):
                raise ValueError("Video dimensions changed during playback")
            frame = av.VideoFrame.from_image(image)
            frame.pts, frame.time_base = pts, clock
            target.mux(stream.encode(frame))
            last = pts
        if last == -1:
            raise ValueError("No frames to render")
        target.mux(stream.encode())


def render(clip, directory, output, index=None):
    """Replay saved predictions as a video or a single PNG without running a detector.

    Priority: P2 - Important
    """
    frames = iter_annotated_frames(clip, directory)
    with output.open("xb") as file:
        try:
            if index is None:
                with av.open(str(clip), options={"protocol_whitelist": "file"}) as source:
                    stream = source.streams.video[0]
                    rate = stream.guessed_rate or stream.average_rate
                if not rate:
                    raise ValueError("Unknown video rate. Use --frame for PNG output.")
                write_video(frames, file, rate)
            else:
                for ref, image in frames:
                    if ref.frame_index == index:
                        image.save(file, format="PNG")
                        return
                raise IndexError(index)
        except Exception:
            output.unlink(missing_ok=True)
            raise
        finally:
            frames.close()


def main():
    """Read a clip and run directory, then render the requested video or frame.

    Priority: P3 - Routine
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clip", type=Path)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--frame", type=int, help="Save one zero-based frame as PNG")
    args = parser.parse_args()
    render(args.clip, args.directory, args.output, args.frame)


# Preserve existing Python imports.
overlay = draw_detection_overlay
annotated = iter_annotated_frames

if __name__ == "__main__":
    main()
