"""The binder (E6.33, D1870): which column of a source plays which role in a chart. Pure, with one way in, :func:`bind`;
what a channel takes, what a missing value does and what an axis is called by are the kind's declarations. Splitting
(D1871) is done here for every kind, and so is saying what is wrong."""

from __future__ import annotations

import itertools
from collections.abc import Callable, Hashable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from claudia_core import N_

from ..chart_colours import NameCell, SeriesLook, colouring
from .columns import Column, Columns, Pointer

if TYPE_CHECKING:
    from .base import ChannelDef, ChartKind

#: What a definition says of its channels: for each the columns it points to (``None``: one that was deleted); a channel
#: that is not in it is automatic, and the chart is not split without :data:`SPLIT`.
type Channels = Mapping[str, tuple[Pointer | None, ...]]

#: The channel every kind has beside its own (D1871).
SPLIT = "split"
SPLIT_NAME = N_("Split by")
#: How many series a split may make, as many as look different (D1864).
MAX_SPLIT = 64
EMPTY = N_("(empty)")


@dataclass(frozen=True)
class Problem:
    """Something to say of a chart: a template for the catalogue of translations, and what fills it in (``channel`` is a
    template too). ``blocks``: there is nothing to draw. ``hint`` is what to do about it, said where one can do it."""

    template: str
    params: Mapping[str, str] = field(default_factory=dict)
    blocks: bool = False
    hint: str = ""

    def said(self, translate: Callable[[str], str] = str) -> str:
        """The sentence, with its words run through ``translate``."""
        filled = {key: translate(value) if key == "channel" else value for key, value in self.params.items()}
        return translate(self.template).format(**filled)


@dataclass(frozen=True)
class BoundSeries:
    """One series: its name, the column its values are of, and those as the channel's rule for missing ones leaves
    them."""

    name: str
    column: Column
    values: tuple[float | None, ...]
    #: The cell that names it, for its colour, ``None`` for a series of a split, which has none (D1878).
    name_cell: NameCell | None = None


@dataclass(frozen=True)
class Bound:
    """A kind's channels filled. ``series`` are over ``categories``; ``axis_titles`` are the automatic ones."""

    channels: Mapping[str, tuple[Column, ...]] = field(default_factory=dict)
    categories: tuple[str, ...] = ()
    series: tuple[BoundSeries, ...] = ()
    left_out: tuple[Column, ...] = ()
    problems: tuple[Problem, ...] = ()
    axis_titles: Mapping[str, str] = field(default_factory=dict)
    #: Whether the categories are dates as the sheet writes them, which nobody may read as dates of their own.
    dated: bool = False
    #: Where each category lies along its axis when it lies by its value and not one step after the other, a date's
    #: day along time or a number along values (``None`` for a row that has none). ``None`` for steps.
    places: tuple[float | None, ...] | None = None
    #: How each series is drawn, its colour, its mark and its outline (D1878, D1879, D1928).
    looks: tuple[SeriesLook, ...] = ()
    #: The name cell of each category, ``None`` for one with none or a chart that is split (D1943).
    category_cells: tuple[NameCell | None, ...] = ()
    #: What runs the few words a kind draws that are in no cell through the catalogue of translations ("Other").
    translate: Callable[[str], str] = field(default=str, compare=False)

    @property
    def blocked(self) -> bool:
        """Whether there is nothing to draw."""
        return any(problem.blocks for problem in self.problems)


def bind(kind: ChartKind, columns: Columns, channels: Channels, translate: Callable[[str], str] = str) -> Bound:
    """The channels of ``kind`` filled from ``columns``: as ``channels`` says, else automatically. ``translate`` is for
    the one word a chart draws that is in no cell, the name of a series of empty cells."""
    filled: dict[str, tuple[Column, ...]] = {each: _chosen(columns, channels[each]) for each in channels}
    for channel in kind.channels:
        if channel.id not in channels:
            filled[channel.id] = _automatic(channel, columns, filled)
    lead = next((c for c in kind.channels if c.leads), None)
    leading = filled[lead.id] if lead is not None else ()
    texts = [(leading[0].text_at(index) if leading else None) or str(index + 1) for index in range(len(columns))]
    along = _along(lead, leading)
    numbers = [leading[0].number_at(index) for index in range(len(columns))] if along != "steps" else []
    split = filled.get(SPLIT, ())
    problems = [
        *_missing_columns(kind, columns, channels, filled),
        *_unfilled(kind, channels, filled),
        *_too_many(kind, filled, translate),
    ]
    if split and not problems and len(_values(kind, filled)) != 1:
        problems.append(_needs_one_value(kind))
    places: Sequence[float | None] = numbers
    blocked = any(problem.blocks for problem in problems)
    if blocked:
        categories: Sequence[str] = ()
        series: Sequence[BoundSeries] = ()
        places = []
    elif split:
        categories, places, series = _split(kind, filled, texts, numbers, split[0], translate, by_row=along == "value")
        if len(series) > MAX_SPLIT:
            problems.append(Problem(N_("A chart has at most {limit} series"), {"limit": str(MAX_SPLIT)}, blocks=True))
            categories, places, series = (), (), ()
    else:
        categories, series = texts, list(_plain(kind, filled))
    problems.extend(_along_problems(along, categories, places, series))
    coloured = colouring([one.name_cell for one in series])
    problems.extend(_colour_problems(kind, series, coloured.same_as, coloured.hard_to_see))
    used = {column for each in filled.values() for column in each}
    return Bound(
        channels=filled,
        categories=tuple(categories),
        series=tuple(series),
        left_out=tuple(column for column in columns.columns if column not in used),
        problems=tuple(problems),
        axis_titles={axis.id: _title(filled.get(axis.channel, ())) for axis in kind.axes},
        dated=bool(leading) and leading[0].type == "date",
        places=None if along == "steps" else tuple(places),
        looks=coloured.looks,
        category_cells=leading[0].cells or () if leading and not split and not blocked else (),
        translate=translate,
    )


def _colour_problems(
    kind: ChartKind, series: Sequence[BoundSeries], same_as: Mapping[int, int], hard: Sequence[int]
) -> Iterable[Problem]:
    """The two things the panel says of colours (D1878, D1926): two series with one background from two styles, and a
    colour hard to see on white."""
    for later, first in same_as.items():
        yield Problem(kind.same_colour, {"series": series[later].name, "first": series[first].name})
    for number in hard:
        yield Problem(HARD_TO_SEE, {"series": series[number].name})


#: What the panel says of a colour with a contrast under 3 to white (D1878).
HARD_TO_SEE = N_("{series} is hard to see on white")


def _along(lead: ChannelDef | None, leading: Sequence[Column]) -> str:
    """How the categories lie: by time only when they are dates."""
    if lead is None or not leading or lead.along == "steps":
        return "steps"
    return "steps" if lead.along == "time" and leading[0].type != "date" else lead.along


def _along_problems(
    along: str, categories: Sequence[str], places: Sequence[float | None], series: Sequence[BoundSeries]
) -> Iterable[Problem]:
    """What to say of how the rows lie: shared categories along steps, dates out of order along time, rows without a
    point along values (where two rows of one value are nothing to say)."""
    if along != "value" and len(set(categories)) < len(categories):
        yield Problem(_SHARED)
    known = [place for place in places if place is not None]
    if along == "time" and any(later < earlier for earlier, later in itertools.pairwise(known)):
        yield Problem(_UNSORTED, hint=_SORT)
    if along == "value":
        pointless = sum(
            1 for index, place in enumerate(places) if place is None or all(one.values[index] is None for one in series)
        )
        if pointless:
            yield Problem(N_("Rows without a number have no point: {count}"), {"count": str(pointless)})


_UNSORTED = N_("The dates are not in order")
_SORT = N_("Sorting the table by them draws the line from left to right")
_SHARED = N_("Several rows share a category: a chart does not add them up, a pivot table does")
_GONE = N_("The column for “{channel}” is gone")
_ONE_GONE = N_("A column for “{channel}” is gone")
_NO_SUCH_NAME = N_("“{table}” has no column “{column}”")
_USE_AS = N_("Write AS in the query to give a column that name")


def _needs_one_value(kind: ChartKind) -> Problem:
    many = next(channel for channel in kind.channels if channel.many)
    return Problem(N_("Splitting needs one column for “{channel}”"), {"channel": many.name}, blocks=True)


# ----------------------------------------------------------------------------------------------- filling
def _chosen(columns: Columns, pointers: Sequence[Pointer | None]) -> tuple[Column, ...]:
    """The columns a channel points to, in the order of the source, whichever way they were chosen."""
    found = {columns.at(pointer) for pointer in pointers}
    return tuple(column for column in columns.columns if column in found)


def _automatic(channel: ChannelDef, columns: Columns, filled: Mapping[str, tuple[Column, ...]]) -> tuple[Column, ...]:
    """The first column gives the categories whatever it holds (D207; not the one that splits); a channel of many
    columns takes the others of a type it accepts."""
    if channel.leads:
        split = filled.get(SPLIT, ())
        if "category" not in channel.accepts:  # (one of numbers or dates: the first there is, Q9)
            return tuple(c for c in columns.columns if c not in split and c.type in channel.accepts and not c.total)[:1]
        return tuple(column for column in columns.columns if column not in split)[:1] if columns.leads else ()
    if not channel.many:
        return ()
    used = {column for each in filled.values() for column in each}
    found = tuple(c for c in columns.columns if c not in used and c.type in channel.accepts and not c.total)
    return found[: channel.most] if channel.most else found


def _values(kind: ChartKind, filled: Mapping[str, tuple[Column, ...]]) -> list[tuple[ChannelDef, Column]]:
    return [(channel, column) for channel in kind.channels if channel.many for column in filled[channel.id]]


# ---------------------------------------------------------------------------------------------- problems
def _missing_columns(
    kind: ChartKind, columns: Columns, channels: Channels, filled: Mapping[str, tuple[Column, ...]]
) -> Iterable[Problem]:
    names = {**{channel.id: channel.name for channel in kind.channels}, SPLIT: SPLIT_NAME}
    for each, pointers in channels.items():
        gone = [pointer for pointer in pointers if columns.at(pointer) is None]
        if not gone:
            continue
        empty = not filled[each]
        named = [pointer for pointer in gone if isinstance(pointer, str)] if columns.by == "name" else []
        for column in named:
            yield Problem(_NO_SUCH_NAME, {"table": columns.name, "column": column}, blocks=empty, hint=_USE_AS)
        if len(named) < len(gone):
            yield Problem(_GONE if empty else _ONE_GONE, {"channel": names[each]}, blocks=empty)


def _unfilled(kind: ChartKind, channels: Channels, filled: Mapping[str, tuple[Column, ...]]) -> Iterable[Problem]:
    """A required channel that nothing fills: one of many values, or one of a single column that takes no texts (a
    category of a bar may be the number of a row)."""
    for channel in kind.channels:
        if not channel.required or channel.id in channels or filled[channel.id]:
            continue
        if channel.many:
            yield Problem(N_("“{channel}” needs a column of numbers"), {"channel": channel.name}, blocks=True)
        elif "category" not in channel.accepts:
            yield Problem(N_("“{channel}” needs a column of numbers or dates"), {"channel": channel.name}, blocks=True)


def _too_many(
    kind: ChartKind, filled: Mapping[str, tuple[Column, ...]], translate: Callable[[str], str]
) -> Iterable[Problem]:
    """A channel of at most so many columns that has more chosen (a pie's one column of values, D1940)."""
    for channel in kind.channels:
        chosen = filled.get(channel.id, ())
        if channel.most and len(chosen) > channel.most:
            names = [column.header or str(number) for number, column in enumerate(chosen, start=1)]
            listed = translate(_EITHER).format(some=", ".join(names[:-1]), last=names[-1])
            yield Problem(channel.too_many, {"columns": listed}, blocks=True)


#: How the columns of a channel that takes fewer are offered to choose from.
_EITHER = N_("{some} or {last}")


# ------------------------------------------------------------------------------------------------ series
def _plain(kind: ChartKind, filled: Mapping[str, tuple[Column, ...]]) -> Iterable[BoundSeries]:
    for number, (channel, column) in enumerate(_values(kind, filled), start=1):
        values = tuple(_value(channel, column.number_at(index)) for index in range(len(column.values)))
        yield BoundSeries(column.header or f"Series {number}", column, values, column.name_cell)


def _split(  # noqa: PLR0913 (what a split is made of)
    kind: ChartKind,
    filled: Mapping[str, tuple[Column, ...]],
    texts: Sequence[str],
    numbers: Sequence[float | None],
    by: Column,
    translate: Callable[[str], str],
    *,
    by_row: bool,
) -> tuple[list[str], list[float | None], list[BoundSeries]]:
    """One series of each value of ``by``, all over the same categories in the order they first appear, so that a
    combination that does not occur is a missing value. Rows that share a category and a value are drawn as they are.
    ``by_row``: each row is a category of its own (along values, where nothing is joined). ``numbers`` are where the
    rows lie along their axis, if they lie by value; the places of the categories are returned with them."""
    ((channel, column),) = _values(kind, filled)
    slots: dict[Hashable, int] = {}  # (a category, the how-manieth row of its series has it) -> its place
    found: dict[str | None, dict[Hashable, float | None]] = {}
    turns: dict[tuple[int, str], int] = {}
    places: list[float | None] = []
    for index, text in enumerate(texts):
        series = found.setdefault(by.text_at(index) or None, {})
        turn = index if by_row else turns.get((id(series), text), 0)
        turns[id(series), text] = turn + 1
        if (text, turn) not in slots:
            slots[text, turn] = len(slots)
            places.extend(numbers[index : index + 1])
        series[text, turn] = column.number_at(index)
    categories = [slot[0] for slot in slots]  # type: ignore[index]
    return (
        categories,
        places,
        [
            BoundSeries(
                translate(EMPTY) if name is None else name,
                column,
                tuple(_value(channel, values.get(slot)) for slot in slots),
            )
            for name, values in found.items()
        ],
    )


def _value(channel: ChannelDef, value: float | None) -> float | None:
    return 0.0 if value is None and channel.missing == "zero" else value


def _title(columns: Sequence[Column]) -> str:
    """The automatic title of an axis: the header of the one column along it, none of several (the legend has them)."""
    return (columns[0].header or "") if len(columns) == 1 else ""
