"""Group recorded activity hits on a development machine. No camera required."""

import argparse
import json
from pathlib import Path


def group_hits(hits_ms: list[int], confirm_ms: int, quiet_ms: int) -> list[dict]:
    """Return first/last positive hits for each confirmed activity interval."""
    for name, value in (("confirm_ms", confirm_ms), ("quiet_ms", quiet_ms)):
        if type(value) is not int or value <= 0:
            raise ValueError(f"{name} must be a positive integer")
    if not isinstance(hits_ms, list):
        raise ValueError("hits_ms must be a list")

    events = []
    candidate = None
    previous = -1
    for hit in hits_ms:
        if type(hit) is not int or hit <= previous:
            raise ValueError("hits_ms must be strictly increasing nonnegative integers")
        previous = hit

        # A live camera closes on a timer. Here the next hit advances time.
        if events and hit - events[-1]["last_hit_ms"] < quiet_ms:
            events[-1]["last_hit_ms"] = hit
        elif candidate is not None and hit - candidate <= confirm_ms:
            events.append({"first_hit_ms": candidate, "last_hit_ms": hit})
            candidate = None
        else:
            candidate = hit
    return events


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recording", type=Path, help="One boot's JSON hit log")
    args = parser.parse_args()
    try:
        recording = json.loads(args.recording.read_text(encoding="utf-8"))
        events = group_hits(**recording)
    except (OSError, ValueError, TypeError) as error:
        parser.error(str(error))
    print(json.dumps(events, indent=2))


if __name__ == "__main__":
    main()
