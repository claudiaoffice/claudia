"""The colours of a chart's series, for the screen and for every file format alike (D206, D1864)."""

from __future__ import annotations

from dataclasses import dataclass

#: A fixed, validated categorical order (D206, D1864): teal, iris, rose, a darkened "chart-safe" apricot, then brick,
#: blue, olive and plum. The first four are the suite's own app/brand hues, with apricot darkened from the brand
#: `#F2A057`, which is too light for the categorical lightness band. All eight pass the dataviz skill's
#: `validate_palette.js --mode light` in this exact order (lightness, chroma, colour blindness and normal vision between
#: neighbours, contrast).
SERIES_COLOURS: tuple[str, ...] = (
    "#13917F", "#5B4BC4", "#D6477A", "#C97A33", "#B03A2E", "#2A78D6", "#7A5A00", "#A02D7A",
)  # fmt: skip
#: The patterns the ninth and later series are told apart by: one for each further round of the colours, named as Plotly
#: names them. A chart of more than 64 series begins again.
PATTERNS: tuple[str, ...] = ("", "/", "\\", "x", "-", "|", "+", ".")


@dataclass(frozen=True)
class SeriesFill:
    """What a series is filled with: a colour, and the pattern it is drawn in (``""``: solid)."""

    colour: str
    pattern: str = ""

    def plotly(self) -> dict:
        """As Plotly's ``marker`` says it."""
        return {"color": self.colour, "pattern": {"shape": self.pattern}} if self.pattern else {"color": self.colour}


def series_fill(number: int) -> SeriesFill:
    """The fill of the series ``number``, counted from 0."""
    turn, place = divmod(number, len(SERIES_COLOURS))
    return SeriesFill(SERIES_COLOURS[place], PATTERNS[turn % len(PATTERNS)])
