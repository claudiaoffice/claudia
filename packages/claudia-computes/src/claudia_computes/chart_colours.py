"""The colours of a chart's series, for the screen and for every file format alike (D206, D1864, D1878, D1879, D1888).

A series takes the background of the cell that names it (its *name cell*) when that cell has a style of its own: not a
built-in one, and one no other series name of the chart shares (D1878, D1879). The others get the eight colours by
position, the first that no name cell's colour equals. A series whose colour an earlier one has is marked as its kind
marks it (D1888), and a colour hard to see on white gets a dark outline. Nothing of it is stored: :func:`colouring`
works it out from the name cells each time a chart is drawn, and every format draws from what it says.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from claudia_core.palette import contrast

#: A fixed, checked categorical order (D206, D1864) of teal, iris, rose, a darkened "chart-safe" apricot, then brick,
#: blue, olive and plum. The first four are the suite's own app/brand hues, with apricot darkened from the brand
#: `#F2A057`, which is too light for the categorical lightness band. All eight pass the dataviz skill's
#: `validate_palette.js --mode light` in this exact order (lightness, chroma, colour blindness and normal vision between
#: neighbours, contrast).
SERIES_COLOURS: tuple[str, ...] = (
    "#13917F", "#5B4BC4", "#D6477A", "#C97A33", "#B03A2E", "#2A78D6", "#7A5A00", "#A02D7A",
)  # fmt: skip
#: The hatches of a bar or an area that repeats a colour, one for each further time (D1888), named as Plotly names
#: them; the first is none. A chart of more than 64 series begins again.
PATTERNS: tuple[str, ...] = ("", "/", "\\", "x", "-", "|", "+", ".")
#: The dashes of a line that repeats a colour, as Plotly names them (lengths where it has no name for one).
DASHES: tuple[str, ...] = (
    "solid", "dash", "dot", "dashdot", "longdash", "longdashdot", "8px,3px,2px,3px,2px,3px", "3px,2px",
)  # fmt: skip
#: The shapes of the points of a scatter chart that repeat a colour, as Plotly names them.
SHAPES: tuple[str, ...] = ("circle", "square", "diamond", "triangle-up", "x", "cross", "star", "line-ew")
#: What a colour hard to see is outlined with, the palette's text colour (D1888).
OUTLINE = "#1F1A33"
#: Under this contrast to white a series is hard to see (D1878).
HARD_TO_SEE = 3.0
WHITE = "#FFFFFF"

_HEX = re.compile(r"#([0-9a-f]{3}|[0-9a-f]{4}|[0-9a-f]{6}|[0-9a-f]{8})")
_RGB = re.compile(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*([\d.]+)(%?)\s*)?\)")
_ROLE = re.compile(r"@([a-z0-9][a-z0-9-]{0,39})(?:/(\d{1,3}))?")


@dataclass(frozen=True)
class NameCell:
    """The cell that names a series, as far as its colour goes: the style of its box, and the colour the box shows
    (``None``: no background, one nobody sees, or white). A cell with a built-in style is no name cell."""

    style: str
    colour: str | None


@dataclass(frozen=True)
class SeriesLook:
    """How a series is drawn: its colour, the how-manieth mark of its kind it has (0: none; a hatch, a dash or a shape,
    D1888), and whether it has a dark outline because it is hard to see on white."""

    colour: str
    mark: int = 0
    outline: bool = False

    @property
    def pattern(self) -> str:
        """The hatch of a bar or an area, ``""`` for none."""
        return PATTERNS[self.mark % len(PATTERNS)]

    @property
    def dash(self) -> str:
        """The dash of a line."""
        return DASHES[self.mark % len(DASHES)]

    @property
    def shape(self) -> str:
        """The shape of a point."""
        return SHAPES[self.mark % len(SHAPES)]


@dataclass(frozen=True)
class Colouring:
    """The looks of a chart's series, and what the panel says of them: ``same_as`` maps a series whose name cell gives
    the colour an earlier one's gave to that earlier one; ``hard_to_see`` are the series outlined."""

    looks: tuple[SeriesLook, ...]
    same_as: Mapping[int, int]
    hard_to_see: tuple[int, ...]


def colouring(names: Sequence[NameCell | None]) -> Colouring:
    """The looks of the series whose name cells are ``names`` (``None``: a series without one, as a split one is)."""
    styles = [name.style for name in names if name is not None]
    own = [
        None if name is None or name.colour is None or styles.count(name.style) > 1 else name.colour for name in names
    ]
    taken = {colour for colour in own if colour is not None}
    # (the free ones of the eight first, then rounds of all eight, each with the next mark: D1879, D1888)
    queue = [(colour, 0) for colour in SERIES_COLOURS if colour not in taken]
    queue += [(colour, turn) for turn in range(1, len(PATTERNS)) for colour in SERIES_COLOURS]
    free = iter(queue)
    looks: list[SeriesLook] = []
    used: set[tuple[str, int]] = set()
    first: dict[str, int] = {}
    same_as: dict[int, int] = {}
    for number, colour in enumerate(own):
        drawn, mark = (colour, 0) if colour is not None else next(free, (SERIES_COLOURS[0], 0))
        if colour is not None:  # (only two names say "the same colour": a repeat by position is no clash)
            if colour in first:
                same_as[number] = first[colour]
            first.setdefault(colour, number)
        while (drawn, mark) in used:
            mark += 1
        used.add((drawn, mark))
        looks.append(SeriesLook(drawn, mark, colour is not None and hard_to_see(colour)))
    return Colouring(tuple(looks), same_as, tuple(number for number, look in enumerate(looks) if look.outline))


def hard_to_see(colour: str) -> bool:
    """Whether a colour has a contrast under 3 to white (D1878)."""
    return contrast(colour, WHITE) < HARD_TO_SEE


def shown_colour(value: str | None, palette: Mapping[str, str]) -> str | None:
    """The colour a background shows, as ``#RRGGBB`` at full strength (D1878): a palette colour (``@accent/14``) as the
    palette has it. ``None`` for no background, one nobody sees (``transparent``, none of it) or white (D1879), and for
    a colour this does not know (one named by a word: the menus give colours as numbers)."""
    found = _colour_of(value.strip().lower(), palette) if value else None
    return None if found is None or found == WHITE else found


def _colour_of(value: str, palette: Mapping[str, str]) -> str | None:
    if (role := _ROLE.fullmatch(value)) is not None:
        colour = palette.get(role.group(1))
        return None if colour is None or role.group(2) == "0" else _colour_of(colour.strip().lower(), {})
    if (found := _HEX.fullmatch(value)) is not None:
        digits = found.group(1)
        if len(digits) in (3, 4):
            digits = "".join(digit * 2 for digit in digits)
        return None if digits[6:] == "00" else "#" + digits[:6].upper()
    if (found := _RGB.fullmatch(value)) is not None:
        if found.group(4) is not None and float(found.group(4)) == 0:
            return None
        return "#" + "".join(f"{min(int(found.group(place)), 255):02X}" for place in (1, 2, 3))
    return None
