"""The pie chart: parts of a whole (E6.33 #607, D1940, D1943, D1944).

One column of values; the categories name the slices, in the order of the rows, clockwise from the top. Only a positive
number makes a slice. A slice takes the colour of its category's name cell, the others the first free of the eight
colours; with more than eight the seven largest keep their slices and the rest are one grey "Other"."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from claudia_core import N_

from ..chart_colours import OUTLINE, SERIES_COLOURS, NameCell, colouring
from .base import ChannelDef, ChartKind, OptionDef, OptionValue, Traces
from .binder import HARD_TO_SEE, Bound, Problem
from .columns import columns_of

#: The colour of "Other", a grey that is none of the eight (D1943).
OTHER_COLOUR = "#9A97A6"
#: A slice smaller than this share of the pie is named in the legend only (D1944, R9).
LABELLED = 0.10
#: How many slices a pie has at most, "Other" among them (D1943).
MOST_SLICES = len(SERIES_COLOURS)
#: The surface gap between slices, the colour of the page (the dataviz skill's spacer).
GAP = "#FFFFFF"
OTHER = N_("Other")
#: How a slice of a pie says its name and its share of the whole.
LABEL = "%{label}<br>%{percent}"


@dataclass(frozen=True)
class Slice:
    """One slice of a pie: the category it stands for, its positive value and the cell its name is read from, which
    gives the slice its colour."""

    name: str
    value: float
    cell: NameCell | None
    #: The names folded into "Other", empty for any other slice.
    folded: tuple[str, ...] = ()


def slices(bound: Bound) -> tuple[list[Slice], int]:
    """The slices of a pie in the order they are drawn, and how many rows have none (no positive number)."""
    if not bound.series:  # (a source with no rows)
        return [], 0
    one = bound.series[0]
    cells = bound.category_cells or (None,) * len(bound.categories)
    found = [
        Slice(name, value, cell)
        for name, value, cell in zip(bound.categories, one.values, cells, strict=False)
        if value is not None and value > 0
    ]
    without = len(bound.categories) - len(found)
    if len(found) <= MOST_SLICES:
        return found, without
    kept = set(sorted(range(len(found)), key=lambda index: -found[index].value)[: MOST_SLICES - 1])
    rest = [piece for index, piece in enumerate(found) if index not in kept]
    other = Slice(bound.translate(OTHER), sum(piece.value for piece in rest), None, tuple(p.name for p in rest))
    return [piece for index, piece in enumerate(found) if index in kept] + [other], without


def slice_colours(pieces: Sequence[Slice]) -> tuple[list[str], list[bool]]:
    """The colour of each slice and whether it is outlined, hard to see on white (D1878): "Other" is grey."""
    own = [piece for piece in pieces if not piece.folded]
    looks = iter(colouring([piece.cell for piece in own]).looks)
    colours, outlined = [], []
    for piece in pieces:
        if piece.folded:
            colours.append(OTHER_COLOUR)
            outlined.append(False)
            continue
        look = next(looks)
        colours.append(look.colour)
        outlined.append(look.outline)
    return colours, outlined


def _draw(bound: Bound, options: Mapping[str, OptionValue], axis_titles: Mapping[str, str]) -> Traces:
    pieces, without = slices(bound)
    if not bound.series:  # (nothing to draw: no trace, as every kind)
        return Traces([], {}, legend=False)
    total = sum(piece.value for piece in pieces) or 1.0
    colours, outlined = slice_colours(pieces)
    hover = [
        f"{', '.join(piece.folded)}: {piece.value:g}" if piece.folded else f"{piece.name}: {piece.value:g}"
        for piece in pieces
    ]
    trace = {
        "type": "pie",
        "labels": [piece.name for piece in pieces],
        "values": [piece.value for piece in pieces],
        "sort": False,
        "direction": "clockwise",
        "rotation": 0,
        "hole": 0.5 if options["hole"] else 0,
        "texttemplate": [LABEL if piece.value / total >= LABELLED else "" for piece in pieces],
        "textposition": "inside",
        "hovertext": hover,
        "hoverinfo": "text+percent",
        "marker": {
            "colors": colours,
            "line": {
                "color": [OUTLINE if out else GAP for out in outlined],
                "width": [1 if out else 2 for out in outlined],
            },
        },
    }
    problems: list[Problem] = []
    if without:
        problems.append(Problem(NO_SLICE, {"count": str(without)}))
    own = [piece for piece in pieces if not piece.folded]
    for later, first in colouring([piece.cell for piece in own]).same_as.items():
        problems.append(Problem(PIE.same_colour, {"series": own[later].name, "first": own[first].name}))
    problems.extend(
        Problem(HARD_TO_SEE, {"series": piece.name}) for piece, out in zip(pieces, outlined, strict=True) if out
    )
    return Traces([trace], {}, legend=True, problems=tuple(problems))


NO_SLICE = N_("Rows without a slice, since a slice needs a positive number: {count}")

PIE = ChartKind(
    id="pie",
    purpose=N_("Show parts of a whole"),
    name=N_("Pie"),
    channels=(
        ChannelDef("category", N_("Category"), leads=True),
        ChannelDef(
            "value",
            N_("Value"),
            many=True,
            accepts=frozenset({"number"}),
            missing="gap",
            most=1,
            too_many=N_("A pie shows one column of values: choose {columns}"),
        ),
    ),
    options=(OptionDef("hole", N_("Hole"), default=False),),
    axes=(),
    colours="categorical",
    files={"xlsx": "native", "ods": "native"},
    print_as="svg",
    module="basic",
    sample=columns_of(("", "category", ("A", "B", "C")), ("1", "number", (50.0, 30.0, 20.0))),
    draw=_draw,
    same_colour=N_("{series} has the same colour as {first}"),
    splits=False,
)
