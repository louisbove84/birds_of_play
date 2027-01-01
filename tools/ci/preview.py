"""Rebuild the phone preview from a fixed public sample and saved detections."""

import json
from pathlib import Path
from shutil import copyfile

from PIL import GifImagePlugin, Image, ImageDraw, ImageFont, ImageSequence

from video.frames import Recording
from video.render import draw_detection_overlay

FIXTURE = Path(__file__).resolve().parents[2] / "tests/video/fixtures/detection"
REFERENCE = Path("docs/assets/detection/replay.gif")
OUTPUT = Path("build/video-review")
# The excerpt preserves original frame IDs in the log, not in the retimed MP4.
FRAMES = range(720, 853, 12)
NOTES = {720: "Both birds detected", 780: "Left bird missed", 840: "Extra box on the ground"}


def make_preview_card(image, record, step):
    """Add a frame number, box count and review note to one preview image.

    Priority: P3 - Routine
    """
    index = record["frame_index"]
    count = len(record["detections"])
    panel = Image.new("RGB", (480, 322), "#101c2b")
    # Crop unused sky and foreground only after rendering in source pixels.
    panel.paste(image.crop((0, 40, 640, 360)).resize((480, 240)), (0, 40))
    draw = ImageDraw.Draw(panel)
    font = ImageFont.load_default(19)
    draw.text((14, 8), f"Frame {index}", font=font, fill="white")
    draw.text(
        (466, 8),
        f"{count} box" if count == 1 else f"{count} boxes",
        font=font,
        fill="#40f5bc",
        anchor="ra",
    )
    draw.text(
        (14, 288),
        NOTES.get(index, "Saved detections"),
        font=font,
        fill="#ffc975" if index in (780, 840) else "white",
    )
    for i in range(len(FRAMES)):
        x = 328 + i * 12
        draw.rectangle((x, 298, x + 8, 303), fill="#40f5bc" if i <= step else "#3d5067")
    return panel


def generate_preview(directory):
    """Build the review GIF, comparison image and log from saved predictions.

    Priority: P3 - Routine
    """
    directory.mkdir(parents=True, exist_ok=True)
    log = FIXTURE / "predictions.jsonl"
    records = [json.loads(line) for line in log.read_text().splitlines()]
    clip = Recording(FIXTURE / "ducks.mp4", "commons", "ducks")
    cards, durations = [], []
    for step, (frame, record, index) in enumerate(zip(clip.frames(), records, FRAMES, strict=True)):
        if (
            frame.reason
            or record["frame_index"] != index
            or (record["width"], record["height"]) != frame.image.size
            or record["status"] != "ok"
        ):
            raise ValueError(f"Unexpected input at source frame {index}")
        result = draw_detection_overlay(frame.image, record)
        cards.append(make_preview_card(result, record, step))
        durations.append(1400 if index in NOTES else 260)
        if index == 840:
            pair = Image.new("RGB", (640, 960))
            pair.paste(frame.image)
            pair.paste(result, (0, 480))
            pair.save(directory / "comparison.png")
    cards[0].save(
        directory / "replay.gif",
        save_all=True,
        append_images=cards[1:],
        duration=durations,
        loop=0,
        optimize=False,
    )
    copyfile(log, directory / "predictions.jsonl")


def verify_preview(preview, expected=REFERENCE):
    """Compare the images a reviewer sees, tolerating small codec differences.

    Priority: P2 - Important
    """
    import numpy as np

    with Image.open(preview) as actual, Image.open(expected) as reference:
        if not isinstance(actual, GifImagePlugin.GifImageFile):
            raise ValueError("Expected a GIF preview")
        if actual.info.get("loop") != 0 or actual.n_frames != len(FRAMES):
            raise ValueError("Expected a continuous loop with all sample frames")
        pairs = zip(ImageSequence.Iterator(actual), ImageSequence.Iterator(reference), strict=True)
        for index, (new, old) in zip(FRAMES, pairs, strict=True):
            if new.size != old.size or new.info["duration"] != old.info["duration"]:
                raise ValueError(f"Preview dimensions or timing changed at frame {index}")
            delta = np.abs(
                np.asarray(new.convert("RGB"), dtype=np.int16)
                - np.asarray(old.convert("RGB"), dtype=np.int16)
            )
            if (delta.max(axis=2) > 48).mean() > 0.002:
                raise ValueError(f"Preview changed at frame {index}. Inspect the generated GIF.")


if __name__ == "__main__":
    generate_preview(OUTPUT)
    verify_preview(OUTPUT / "replay.gif")
    print(f"Verified {len(FRAMES)} replay frames against {REFERENCE}")
