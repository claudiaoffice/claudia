"""What the kinds that draw along an axis of values share (line, area and scatter; E6.33 slice B, D1880 to D1885):
where a value lies along X, the axis that says it, a value that has no neighbour, and names at the ends of lines."""

from __future__ import annotations

from collections.abc import Sequence
from html import escape

from .binder import Bound, BoundSeries

#: The most dates written under an axis of time; more are thinned to every second, third, … one.
MAX_TICKS = 12
#: How long a name at the end of a line may be (D1885, Q24); a longer one is cut with "…".
MAX_END_NAME = 16
#: How far apart two names at the ends of lines are at least, as a share of what the values span.
END_NAME_GAP = 0.07
#: How wide a character of a name at the end of a line is about, in pixels, for the room right of the plot.
CHARACTER_WIDTH = 7


def x_of(bound: Bound) -> list:
    """What each value lies at along X: its place by time or value, else its category, one step each."""
    return list(bound.places) if bound.places is not None else list(bound.categories)


#: The room left and right of a line along time as a share of the time it spans, so that its first and last date are
#: written whole.
PADDING = 0.04


def x_axis(bound: Bound, title: str, *, grid: bool = False, padded: bool = False) -> dict:
    """The X axis: categories one step each (Plotly would read some texts as numbers or dates of its own), or a line
    of numbers; dates are written as the sheet shows them (D1872) at the days they are. ``padded``: with room left and
    right, which Plotly leaves points but not a line."""
    axis: dict = {"title": {"text": title}, "showgrid": grid}
    if bound.places is None:  # (in their order: Plotly would order them as the traces first name them)
        axis |= {"type": "category", "categoryorder": "array", "categoryarray": list(bound.categories)}
        return axis
    axis["type"] = "linear"
    known = [place for place in bound.places if place is not None]
    if padded and len(known) > 1:
        room = PADDING * (max(known) - min(known))
        axis["range"] = [min(known) - room, max(known) + room]
    if bound.dated:
        ticks = sorted(
            {
                place: text for place, text in zip(bound.places, bound.categories, strict=True) if place is not None
            }.items()
        )
        step = -(-len(ticks) // MAX_TICKS) or 1
        axis["tickvals"] = [place for place, _ in ticks[::step]]
        axis["ticktext"] = [text for _, text in ticks[::step]]
    return axis


def hover_dates(bound: Bound, trace: dict, texts: Sequence[str] | None = None) -> None:
    """Pointing at a value along time says its date as the sheet shows it, not its number."""
    if bound.places is not None and bound.dated:
        trace["text"] = list(bound.categories if texts is None else texts)
        trace["hovertemplate"] = "%{text}: %{y}"


def lone(values: Sequence[float | None]) -> list[bool]:
    """Which values have no neighbour: a line draws nothing of them unless they are a dot (Q16)."""
    return [
        value is not None
        and (index == 0 or values[index - 1] is None)
        and (index == len(values) - 1 or values[index + 1] is None)
        for index, value in enumerate(values)
    ]


def last_value(one: BoundSeries) -> int | None:
    """The place of the last value of a series that is there."""
    return next((index for index in reversed(range(len(one.values))) if one.values[index] is not None), None)


def short(name: str) -> str:
    """A name as the end of a line writes it."""
    return name if len(name) <= MAX_END_NAME else name[: MAX_END_NAME - 1] + "…"


def end_names(bound: Bound, x: Sequence) -> tuple[list[dict], dict]:
    """The names at the ends of lines (D1885): each beside its last value, moved apart where two would lie on each
    other, cut when long (pointing at one says it whole); and the room right of the plot they need."""
    ends = [(index, one, at) for index, one in enumerate(bound.series) if (at := last_value(one)) is not None]
    values = [value for one in bound.series for value in one.values if value is not None]
    gap = END_NAME_GAP * ((max(values) - min(values)) or abs(values[0]) or 1) if values else 0
    heights: dict[int, float] = {}
    below: float | None = None
    for index, one, at in sorted(ends, key=lambda end: (end[1].values[end[2]], end[0])):
        value = one.values[at]
        assert value is not None
        below = value if below is None else max(value, below + gap)
        heights[index] = below
    notes = [
        {
            "x": x[at],
            "y": heights[index],
            "xref": "x",
            "yref": "y",
            "text": escape(short(one.name)),
            "hovertext": escape(one.name),
            "showarrow": False,
            "xanchor": "left",
            "xshift": 6,
        }
        for index, one, at in ends
    ]
    room = max((len(short(one.name)) for _, one, _ in ends), default=0)
    return notes, {"r": 16 + CHARACTER_WIDTH * room}


def see_through(colour: str, alpha: float) -> str:
    """A colour ``#RRGGBB`` as Plotly's ``rgba``."""
    red, green, blue = (int(colour[place : place + 2], 16) for place in (1, 3, 5))
    return f"rgba({red},{green},{blue},{alpha})"
