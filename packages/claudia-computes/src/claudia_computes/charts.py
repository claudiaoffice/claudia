"""Chart definitions: what a chart draws, in computes' own terms (E6.6, format 3: E6.33, D1861, D1875).

A :class:`ChartSpec` is computes' :class:`~claudia_core.ChartDefinition` — the data a chart is drawn from, kept
apart from where it is shown. A chart is an object on a sheet or a slide (``ObjectBody.chart``) with a ``ChartSpec``
of its own (E6.31, D1475). The kernel never looks inside a ``ChartSpec``; it is read back only
through :meth:`~claudia_computes.WorkbookModel.chart_from_data`, the one door this module's data enters through.

A chart has a title, a legend and a list of **subplots**, exactly one for now. A subplot has a :class:`ChartSource`
(which cells, and how they are read), a chart kind of the catalogue (:mod:`~claudia_computes.chart_kinds`), channels,
options of that kind and axis titles. A channel points to columns of the source (D1873): by its stable id for a table,
by its name for a ``SQL()`` result, else by its position. A channel that is not there is automatic, one that points to
``None`` had a column that was deleted.

A source may instead read a **named result or table** (E6.5), by the id of the name, so that the chart follows it live
and through a new name. A source whose cells were all deleted is neither: it is gone. An axis title is words, ``""`` for
none, or ``None`` for the automatic one, the header of what is along the axis (D1875).

A chart's range follows inserted and deleted rows and columns like a formula, and so do the positions of its channels
(:func:`moved`, D1874).

:func:`drawing_of` turns a definition plus already-read columns into the chart's Plotly figure and what there is to say
of it — pure, so it needs no model.
"""

from __future__ import annotations

import math
import re
import textwrap
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from html import escape

from claudia_core import N_, Refusal

from .chart_kinds import (
    CATALOGUE,
    SPLIT,
    SPLIT_CHANNEL,
    Bound,
    ChannelDef,
    Columns,
    OptionDef,
    OptionValue,
    Pointer,
    Problem,
    bind,
)
from .limits import MAX_COLS, MAX_ROWS
from .numformats import ENGLISH, Symbols
from .refs import CellRef, RangeRef, StructuralEdit

#: The version of this definition's own data format (mirrors ``shapes.FORMAT``).
FORMAT = 3
#: The chart kinds this version understands: those of the catalogue.
CHART_KINDS = tuple(CATALOGUE)
#: How the chart reads its range: each column is a series, or each row is.
SERIES_IN = ("columns", "rows")
MAX_TITLE_CHARS = 120
#: A column of a ``SQL()`` result may have a long name; nobody needs a longer one to point at.
MAX_POINTER_CHARS = 1_000
#: How many subplots a chart has, until subplots are built (D1861).
MAX_SUBPLOTS = 1

_ID = re.compile(r"[a-z][a-z0-9_-]{0,39}")


class ChartError(Refusal):
    """A chart definition that is not right; the message names the part and says what is wrong."""


def _check_id(value: object) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ChartError("id: lower-case letters, digits, '-' and '_', starting with a letter, at most 40 characters")
    return value


def _check_kind(value: object) -> str:
    if not isinstance(value, str) or value not in CATALOGUE:
        raise ChartError(f"kind: one of {', '.join(CATALOGUE)}, not {value!r}")
    return value


def _check_series_in(value: object) -> str:
    if value not in SERIES_IN:
        raise ChartError(f"series_in: one of {', '.join(SERIES_IN)}, not {value!r}")
    return value


def _check_title(value: object, name: str) -> str:
    if not isinstance(value, str) or not value.isprintable():
        raise ChartError(f"{name}: must be a line of text")
    if len(value) > MAX_TITLE_CHARS:
        raise ChartError(N_("a title of a chart has at most {limit} characters"), limit=MAX_TITLE_CHARS)
    return value


def _check_bool(value: object, name: str) -> bool:
    if type(value) is not bool:
        raise ChartError(f"{name}: must be true or false")
    return value


#: The largest number an option may hold: a bin width beyond it is no width a sheet has (D1940).
MAX_OPTION_NUMBER = 1e15


def _check_option(value: object, option: OptionDef) -> OptionValue:
    """An option's value as its type allows: yes or no (``None`` for an automatic one), a positive number (``None``:
    the kind works it out), or the id of one of its choices."""
    name = option.id
    if value is None and (option.automatic or option.type == "number"):
        return None
    if option.type == "number":
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ChartError(f"{name}: must be a positive number")
        if not math.isfinite(value) or not 0 < value <= MAX_OPTION_NUMBER:
            raise ChartError(f"{name}: must be a positive number")
        return float(value)
    if option.type == "choice":
        ids = [id_ for id_, _ in option.choices]
        if value not in ids:
            raise ChartError(f"{name}: must be one of {', '.join(ids)}")
        return str(value)
    return _check_bool(value, name)


def _check_range(value: object) -> RangeRef:
    if not isinstance(value, dict):
        raise ChartError("range: must be a cell range")
    try:
        range_ = RangeRef.from_dict(value)
    except (KeyError, TypeError, ValueError) as error:
        raise ChartError(f"range: {error}") from None
    if range_.sheet is None:
        # Unlike a formula, a definition has no sheet of its own to default to: it may be shown from a different
        # sheet entirely, or from a slide, so "the current sheet" is not a
        # meaningful answer here. The range must always say which sheet it reads.
        raise ChartError("range: a chart's range must name its sheet")
    return range_


def _check_named(value: object) -> str:
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ChartError("source: must be the id of a named range, table or result")
    return value


def _check_pointer(value: object, name: str) -> Pointer | None:
    if value is None or (type(value) is int and 0 <= value < max(MAX_ROWS, MAX_COLS)):
        return value
    if isinstance(value, str) and value.strip() and len(value) <= MAX_POINTER_CHARS:
        return value
    raise ChartError(f"{name}: each is the id, the name or the position of a column")


def _check_channel(value: object, channel: ChannelDef) -> tuple[Pointer | None, ...]:
    name = f"channels.{channel.id}"
    if not isinstance(value, (list, tuple)) or not value:
        raise ChartError(f"{name}: must be a list of columns")
    if len(value) > 1 and not channel.many:
        raise ChartError(f"{name}: takes one column")
    pointers = tuple(_check_pointer(one, name) for one in value)
    known = [one for one in pointers if one is not None]
    if len(set(known)) < len(known):
        raise ChartError(f"{name}: names a column twice")
    return pointers


def _check_axis_title(value: object, name: str) -> str | None:
    return None if value is None else _check_title(value, name)


def _keys(data: object, what: str, allowed: set[str], required: tuple[str, ...] = ()) -> dict:
    """``data`` as an object with the keys ``allowed`` and at least the ``required`` ones."""
    if not isinstance(data, dict):
        raise ChartError(f"{what} is one JSON object")
    unknown = sorted(str(key) for key in set(data) - allowed)
    if unknown:
        raise ChartError(f"unknown key {unknown[0]!r}: {what} has {', '.join(sorted(allowed))}")
    for key in required:
        if key not in data:
            raise ChartError(f"missing {key!r}: {what} needs it")
    return data


@dataclass(frozen=True)
class ChartSource:
    """Where a subplot's cells come from and how they are read."""

    range: RangeRef | None = None
    #: The id of a named range or table (or a ``SQL()`` result) to read instead of ``range``; empty when the source is
    #: a range. It has a header row when the name says so.
    named: str = ""
    series_in: str = "columns"
    #: Whether the range's first row is a header — the series' names when ``series_in`` is "columns", the
    #: category labels when it is "rows" — rather than a row of data like every other (D208). A range with no room for
    #: a header on this axis (one row) ignores it. The first *column* goes by the source's shape alone (D207).
    header_row: bool = True

    def __post_init__(self) -> None:
        if self.range is not None and self.named:
            raise ChartError("a chart reads either a range or a named source, one of the two")

    @property
    def gone(self) -> bool:
        """Whether the cells it read were all deleted."""
        return self.range is None and not self.named

    def to_data(self) -> dict:
        """The plain-data form."""
        where: dict = {"named": self.named} if self.named else {"gone": True}
        if self.range is not None:
            where = {"range": self.range.to_dict()}
        return {**where, "series_in": self.series_in, "header_row": self.header_row}

    @classmethod
    def from_data(cls, data: object) -> ChartSource:
        """Read the plain-data form; raises :class:`ChartError` naming the first thing that is wrong."""
        given = _keys(data, "a source", {"range", "named", "gone", "series_in", "header_row"})
        if sum(given.get(key) is not None for key in ("range", "named", "gone")) != 1:
            raise ChartError("a chart reads either a range or a named source, one of the two")
        if given.get("gone", True) is not True:
            raise ChartError("gone: says that the cells were deleted, or is not there")
        return cls(
            range=_check_range(given["range"]) if given.get("range") is not None else None,
            named=_check_named(given["named"]) if given.get("named") is not None else "",
            series_in=_check_series_in(given.get("series_in", "columns")),
            header_row=_check_bool(given.get("header_row", True), "header_row"),
        )


@dataclass(frozen=True)
class Subplot:
    """One picture a chart is made of: its source, its kind, and what the kind lets a person say. ``options`` and
    ``axis_titles`` hold every option and axis of the kind."""

    source: ChartSource
    kind: str = "bar"
    options: Mapping[str, OptionValue] = field(default_factory=dict)
    axis_titles: Mapping[str, str | None] = field(default_factory=dict)
    channels: Mapping[str, tuple[Pointer | None, ...]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        kind = CATALOGUE[_check_kind(self.kind)]
        given = _keys(self.options, f"the options of {self.kind!r}", {option.id for option in kind.options})
        titles = _keys(self.axis_titles, f"the axis titles of {self.kind!r}", {axis.id for axis in kind.axes})
        defs = {option.id: option for option in kind.options}
        options = {key: _check_option(value, defs[key]) for key, value in {**kind.defaults(), **given}.items()}
        object.__setattr__(self, "options", options)
        axes = {axis.id: _check_axis_title(titles.get(axis.id), f"axis_titles.{axis.id}") for axis in kind.axes}
        object.__setattr__(self, "axis_titles", axes)
        known = {channel.id: channel for channel in (*kind.channels, *((SPLIT_CHANNEL,) if kind.splits else ()))}
        chosen = _keys(self.channels, f"the channels of {self.kind!r}", set(known))
        channels = {key: _check_channel(chosen[key], known[key]) for key in known if key in chosen}
        if SPLIT in channels and any(len(pointers) > 1 for pointers in channels.values()):
            raise ChartError("channels: a chart that is split has one column of values")
        object.__setattr__(self, "channels", channels)

    def to_data(self) -> dict:
        """The plain-data form."""
        return {
            "source": self.source.to_data(),
            "kind": self.kind,
            "channels": {key: list(pointers) for key, pointers in self.channels.items()},
            "options": dict(self.options),
            "axis_titles": dict(self.axis_titles),
        }

    @classmethod
    def from_data(cls, data: object) -> Subplot:
        """Read the plain-data form; raises :class:`ChartError` naming the first thing that is wrong."""
        given = _keys(data, "a subplot", {"source", "kind", "channels", "options", "axis_titles"}, ("source", "kind"))
        return cls(
            ChartSource.from_data(given["source"]),
            _check_kind(given["kind"]),
            given.get("options", {}),
            given.get("axis_titles", {}),
            given.get("channels", {}),
        )


@dataclass(frozen=True)
class ChartSpec:
    """What one chart draws: its title, whether it has a legend, and its subplots. computes'
    :class:`~claudia_core.ChartDefinition` (E6.6).

    Build one from stored or wire data with :meth:`from_data`, which refuses anything the format does not
    allow; :meth:`~claudia_computes.WorkbookModel.chart_from_data` additionally checks that a source fits a
    sheet this document actually has, which this class alone cannot know."""

    id: str
    subplots: tuple[Subplot, ...]
    title: str = ""
    legend: bool = True

    def __post_init__(self) -> None:
        if not 1 <= len(self.subplots) <= MAX_SUBPLOTS:
            raise ChartError(f"subplots: from 1 to {MAX_SUBPLOTS}, not {len(self.subplots)}")

    @property
    def subplot(self) -> Subplot:
        """The one subplot, for what cannot tell several apart yet."""
        return self.subplots[0]

    def to_data(self) -> dict:
        """The plain-data form: what the log stores and clients are sent."""
        return {
            "format": FORMAT,
            "id": self.id,
            "title": self.title,
            "legend": self.legend,
            "subplots": [subplot.to_data() for subplot in self.subplots],
        }

    @classmethod
    def from_data(cls, data: object) -> ChartSpec:
        """Read the plain-data form; raises :class:`ChartError` naming the first thing that is wrong. Does not
        know whether a source names a sheet this document has — that is
        :meth:`~claudia_computes.WorkbookModel.chart_from_data`'s business, the one door this data enters
        through."""
        given = _keys(data, "a chart definition", {"format", "id", "title", "legend", "subplots"}, ("format", "id"))
        if given["format"] != FORMAT or isinstance(given["format"], bool):
            raise ChartError(f"format: this version reads format {FORMAT}, the data says {given['format']!r}")
        subplots = given.get("subplots")
        if not isinstance(subplots, (list, tuple)):
            raise ChartError("subplots: must be a list")
        return cls(
            id=_check_id(given["id"]),
            subplots=tuple(Subplot.from_data(one) for one in subplots),
            title=_check_title(given.get("title", ""), "title"),
            legend=_check_bool(given.get("legend", True), "legend"),
        )


def in_bounds(range_: RangeRef) -> bool:
    """Whether a range's far corner is still inside a sheet of the maximum size (the near corner always is:
    :class:`~claudia_computes.RangeRef` never holds a negative row or column)."""
    return range_.last.row < MAX_ROWS and range_.last.col < MAX_COLS


# ------------------------------------------------------------------------------------ following edits (D1874)
def moved(spec: ChartSpec, edit: StructuralEdit) -> ChartSpec:
    """The definition after a structural edit: a range moves, grows and shrinks like the reference of a formula, and the
    positions of its channels with it. A source that reads a name is moved by :func:`moved_in`."""
    return replace(spec, subplots=tuple(_moved_subplot(one, edit) for one in spec.subplots))


def moved_in(spec: ChartSpec, named: str, edit: StructuralEdit, before: RangeRef, after: RangeRef | None) -> ChartSpec:
    """The definition after a structural edit moved the cells of the name ``named`` from ``before`` to ``after``: the
    positions of its channels, for a chart that reads that name."""

    def follow(one: Subplot) -> Subplot:
        if one.source.named != named or after is None:
            return one
        return replace(one, channels=_moved_channels(one, edit, before, after))

    return replace(spec, subplots=tuple(follow(one) for one in spec.subplots))


def points_by_position(spec: ChartSpec, axis: str) -> bool:
    """Whether a channel of a chart that reads a name points to a position that edits along ``axis`` may move."""
    return any(
        one.source.named
        and _along(one) == axis
        and any(isinstance(p, int) for pointers in one.channels.values() for p in pointers)
        for one in spec.subplots
    )


def _along(one: Subplot) -> str:
    """The axis a subplot's columns are counted along."""
    return "row" if one.source.series_in == "rows" else "col"


def _moved_subplot(one: Subplot, edit: StructuralEdit) -> Subplot:
    before = one.source.range
    if before is None or before.sheet != edit.sheet:
        return one
    after = _inside(before.adjusted(edit, edit.sheet))
    if after is None:
        return replace(one, source=replace(one.source, range=None), channels={})
    return replace(one, source=replace(one.source, range=after), channels=_moved_channels(one, edit, before, after))


def _inside(range_: RangeRef | None) -> RangeRef | None:
    """What of a range is still on a sheet."""
    if range_ is None or range_.first.row >= MAX_ROWS or range_.first.col >= MAX_COLS:
        return None
    last = CellRef(min(range_.last.row, MAX_ROWS - 1), min(range_.last.col, MAX_COLS - 1), range_.last.sheet)
    return range_ if in_bounds(range_) else RangeRef(range_.first, last)


def _moved_channels(
    one: Subplot, edit: StructuralEdit, before: RangeRef, after: RangeRef
) -> Mapping[str, tuple[Pointer | None, ...]]:
    along = _along(one)
    if edit.axis != along:
        return one.channels
    first, start = getattr(before.first, along), getattr(after.first, along)
    end = getattr(after.last, along)

    def follow(pointer: Pointer | None) -> Pointer | None:
        if not isinstance(pointer, int):
            return pointer
        line = edit.map_index(first + pointer)
        return None if line is None or line > end else line - start

    return {key: tuple(follow(pointer) for pointer in pointers) for key, pointers in one.channels.items()}


# ---------------------------------------------------------------------------------------------------- drawing
@dataclass(frozen=True)
class Reader:
    """Who a chart is drawn for: how she writes dates, and what translates the words a chart says (those in no cell)."""

    symbols: Symbols = ENGLISH
    translate: Callable[[str], str] = str


@dataclass(frozen=True)
class Drawing:
    """A chart drawn: its Plotly figure, the columns of its source and how they were bound (``None``: there is no
    source to read), and what there is to say of it."""

    figure: dict
    columns: Columns | None
    bound: Bound
    problems: tuple[Problem, ...]
    #: What each option of the kind is for this chart, an automatic one by its rule.
    options: Mapping[str, OptionValue] = field(default_factory=dict)


def drawing_of(spec: ChartSpec, read: Sequence[Columns | Problem], reader: Reader) -> Drawing:
    """A chart's Plotly figure — ``{"data": [...], "layout": {...}}`` — from its definition plus the columns of each of
    its subplots, or why there are none. The **server** builds this, not the client, so every shell draws the same chart
    from the same JSON (`e0-3-web-surface-notes.md`)."""
    subplot, (found,) = spec.subplot, read
    kind = CATALOGUE[subplot.kind]
    if isinstance(found, Problem):
        return Drawing(_said(spec, [found], reader), None, Bound(), (found,), kind.effective(subplot.options, Bound()))
    bound = bind(kind, found, subplot.channels, reader.translate)
    options = kind.effective(subplot.options, bound)
    problems = bound.problems
    if bound.blocked:
        figure = _said(spec, [problem for problem in bound.problems if problem.blocks], reader)
    else:
        titles = {
            axis: bound.axis_titles[axis] if typed is None else typed for axis, typed in subplot.axis_titles.items()
        }
        drawn = kind.draw(bound, options, titles)
        layout = {"title": {"text": spec.title}, "showlegend": spec.legend and drawn.legend, **drawn.layout}
        figure = {"data": drawn.data, "layout": layout}
        problems += drawn.problems
    return Drawing(figure, found, bound, problems, options)


def _said(spec: ChartSpec, problems: Sequence[Problem], reader: Reader) -> dict:
    """The figure of a chart that has nothing to draw: its frame says why."""
    lines = [line for problem in problems for line in textwrap.wrap(problem.said(reader.translate), 44)]
    place = {"xref": "paper", "yref": "paper", "x": 0.5, "y": 0.5, "showarrow": False}
    return {
        "data": [],
        "layout": {
            "title": {"text": spec.title},
            "showlegend": False,
            "xaxis": {"visible": False},
            "yaxis": {"visible": False},
            "annotations": [{"text": "<br>".join(escape(line) for line in lines), **place}],
        },
    }


def sample_figure(kind: str) -> dict:
    """The figure of a kind's sample data: what the preview shows while there is nothing to draw (D1863)."""
    entry = CATALOGUE[kind]
    bound = bind(entry, entry.sample, {})
    drawn = entry.draw(bound, entry.effective({}, bound), {axis.id: "" for axis in entry.axes})
    return {"data": drawn.data, "layout": {"title": {"text": ""}, "showlegend": drawn.legend, **drawn.layout}}
