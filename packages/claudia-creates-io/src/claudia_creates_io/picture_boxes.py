"""A picture in a slide's picture box fills the box, cut to fill and never stretched (E10.27): what the files are told
to cut off it. PowerPoint keeps a crop in fractions of the picture, LibreOffice a clip in lengths of the picture at its
own size; both come from :func:`cut_to_fill`."""

from __future__ import annotations

#: What a picture's pixels measure in a file that says no resolution: 96 to the inch, as LibreOffice reads them.
CM_PER_PIXEL = 2.54 / 96


def cut_to_fill(width: int, height: int, w: float, h: float) -> tuple[float, float, float, float]:
    """The fractions of a picture of ``width`` × ``height`` pixels cut off its left, top, right and bottom so that what
    is left has the proportions of a box of ``w`` × ``h``: the middle of it, as wide or as tall as the box needs."""
    if min(width, height, w, h) <= 0:
        return (0.0, 0.0, 0.0, 0.0)
    picture, box = width / height, w / h
    if picture > box:  # wider than the box: the sides go
        side = (1 - box / picture) / 2
        return (side, 0.0, side, 0.0)
    end = (1 - picture / box) / 2  # taller than the box: the top and the bottom go
    return (0.0, end, 0.0, end)


def clip_of(width: int, height: int, w: float, h: float) -> str:
    """``fo:clip`` for a picture of ``width`` × ``height`` pixels cut to fill a box of ``w`` × ``h`` (ODF's order: top,
    right, bottom, left, in lengths of the picture at its own size)."""
    left, top, right, bottom = cut_to_fill(width, height, w, h)
    across, down = width * CM_PER_PIXEL, height * CM_PER_PIXEL
    lengths = (top * down, right * across, bottom * down, left * across)
    return "rect(" + ", ".join(f"{round(length, 3):g}cm" for length in lengths) + ")"
