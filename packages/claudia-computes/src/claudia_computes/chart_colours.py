"""The colours of a chart's series, for the screen and for every file format alike (D206, D1864)."""

from __future__ import annotations

from dataclasses import dataclass

#: A fixed, validated categorical order (D206): teal, iris, rose, then a darkened "chart-safe" apricot. The suite's own
#: four app/brand hues, reordered for adjacency and with apricot darkened from the brand `#F2A057`, which is too light
#: for the categorical lightness band. Checked with the dataviz skill's `validate_palette.js --mode light` in this exact
#: order; another order of the same four fails on colour blindness.
SERIES_COLOURS: tuple[str, ...] = ("#13917F", "#5B4BC4", "#D6477A", "#C97A33")


@dataclass(frozen=True)
class SeriesFill:
    """What a series is filled with."""

    colour: str

    def plotly(self) -> dict:
        """As Plotly's ``marker`` says it."""
        return {"color": self.colour}


def series_fill(number: int) -> SeriesFill:
    """The fill of the series ``number``, counted from 0."""
    return SeriesFill(SERIES_COLOURS[number % len(SERIES_COLOURS)])
