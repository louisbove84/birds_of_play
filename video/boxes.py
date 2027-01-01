"""Intersection over union for source-pixel boxes with exclusive right and bottom edges."""


def overlap(a, b):
    """Return the intersection area divided by the union area of the two boxes."""
    left, top, right, bottom = a
    x, y, r, s = b
    intersection = max(0, min(right, r) - max(left, x)) * max(0, min(bottom, s) - max(top, y))
    return intersection / ((right - left) * (bottom - top) + (r - x) * (s - y) - intersection)
