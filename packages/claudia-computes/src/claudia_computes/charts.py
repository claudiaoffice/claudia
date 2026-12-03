"""Chart definitions: what a chart draws, in computes' own terms (E6.6, format 2: E6.33, D1861).

A :class:`ChartSpec` is computes' :class:`~claudia_core.ChartDefinition` — the data a chart is drawn from, kept
apart from where it is shown. A chart is an object on a sheet or a slide (``ObjectBody.chart``) with a ``ChartSpec``
of its own (E6.31, D1475). The kernel never looks inside a ``ChartSpec``; it is read back only
through :meth:`~claudia_computes.WorkbookModel.chart_from_data`, the one door this module's data enters through.

A chart has a title, a legend and a list of **subplots**, exactly one for now. A subplot has a :class:`ChartSource`
(which cells, and how they are read), a chart kind of the catalogue (:mod:`~claudia_computes.chart_kinds`), channels,
options of that kind and axis titles. Channels are always empty so far: what plays which role is inferred from the kind
and the shape of the source (D1862).

A source may instead read a **named result or table** (E6.5): ``name`` names it, ``scope`` says which sheet's
own name is meant (``None`` for a workbook-wide one), and the chart follows the name live — a ``SQL()`` result that
grows or moves is still the chart's data, which a frozen range could never be. A source has exactly one of ``range``
and ``name``.

A chart's range is frozen at the cells it was given, the same policy ``model.py`` already states for a floating
object's anchor: nothing here makes it follow a row or column insert or delete. Ranges that do are #606 (D1862).

:func:`figure_of` turns a definition plus already-read data into the chart's Plotly figure — pure, so it needs no model.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, field

from claudia_core import N_, Refusal

from .chart_kinds import CATALOGUE, Bound, Columns, bind
from .limits import MAX_COLS, MAX_ROWS
from .refs import RangeRef, SheetId

#: The version of this definition's own data format (mirrors ``shapes.FORMAT``).
FORMAT = 2
#: The chart kinds this version understands: those of the catalogue.
CHART_KINDS = tuple(CATALOGUE)
#: How the chart reads its range: each column is a series, or each row is.
SERIES_IN = ("columns", "rows")
MAX_TITLE_CHARS = 120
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


def _check_source(value: object) -> str:
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ChartError("source: must be the name of a named range or table")
    return value


def _check_source_scope(value: object) -> SheetId | None:
    if value is None:
        return None
    if not isinstance(value, str) or not value:
        raise ChartError("source_scope: a sheet id, or null for a name of the whole workbook")
    return SheetId(value)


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
    #: The name of a named range or table (or a ``SQL()`` result) to read instead of ``range``; empty when the
    #: source is a range. A named source always has a header row — a name is a table, and a table has headers.
    name: str = ""
    #: The sheet a sheet-scoped ``name`` belongs to; ``None`` for a name of the whole workbook.
    scope: SheetId | None = None
    series_in: str = "columns"
    #: Whether the range's first row is a header — the series' names when ``series_in`` is "columns", the
    #: category labels when it is "rows" — rather than a row of data like every other (D208). A range with no room for
    #: a header on this axis (one row) ignores it. The first *column* goes by the source's shape alone (D207).
    header_row: bool = True

    def __post_init__(self) -> None:
        if (self.range is None) == (not self.name):
            raise ChartError("a chart reads either a range or a named source, one of the two")
        if self.scope is not None and not self.name:
            raise ChartError("scope: only a named source has a scope")

    def to_data(self) -> dict:
        """The plain-data form."""
        where: dict = (
            {"name": self.name, "scope": self.scope} if self.range is None else {"range": self.range.to_dict()}
        )
        return {**where, "series_in": self.series_in, "header_row": self.header_row}

    @classmethod
    def from_data(cls, data: object) -> ChartSource:
        """Read the plain-data form; raises :class:`ChartError` naming the first thing that is wrong."""
        given = _keys(data, "a source", {"range", "name", "scope", "series_in", "header_row"})
        return cls(
            range=_check_range(given["range"]) if given.get("range") is not None else None,
            name=_check_source(given["name"]) if given.get("name") is not None else "",
            scope=_check_source_scope(given.get("scope")),
            series_in=_check_series_in(given.get("series_in", "columns")),
            header_row=_check_bool(given.get("header_row", True), "header_row"),
        )


@dataclass(frozen=True)
class Subplot:
    """One picture a chart is made of: its source, its kind, and what the kind lets a person say. ``options`` and
    ``axis_titles`` hold every option and axis of the kind."""

    source: ChartSource
    kind: str = "bar"
    options: dict[str, bool] = field(default_factory=dict)
    axis_titles: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        kind = CATALOGUE[_check_kind(self.kind)]
        given = _keys(self.options, f"the options of {self.kind!r}", {option.id for option in kind.options})
        titles = _keys(self.axis_titles, f"the axis titles of {self.kind!r}", {axis.id for axis in kind.axes})
        options = {key: _check_bool(value, key) for key, value in {**kind.defaults(), **given}.items()}
        object.__setattr__(self, "options", options)
        axes = {axis.id: _check_title(titles.get(axis.id, ""), f"axis_titles.{axis.id}") for axis in kind.axes}
        object.__setattr__(self, "axis_titles", axes)

    def to_data(self) -> dict:
        """The plain-data form."""
        return {
            "source": self.source.to_data(),
            "kind": self.kind,
            "channels": {},
            "options": dict(self.options),
            "axis_titles": dict(self.axis_titles),
        }

    @classmethod
    def from_data(cls, data: object) -> Subplot:
        """Read the plain-data form; raises :class:`ChartError` naming the first thing that is wrong."""
        given = _keys(data, "a subplot", {"source", "kind", "channels", "options", "axis_titles"}, ("source", "kind"))
        if given.get("channels", {}) != {}:
            raise ChartError("channels: this version infers the channels from the kind and the source")
        return cls(
            ChartSource.from_data(given["source"]),
            _check_kind(given["kind"]),
            given.get("options", {}),
            given.get("axis_titles", {}),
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


def figure_of(spec: ChartSpec, read: Sequence[Columns | None]) -> dict:
    """A chart's Plotly figure — ``{"data": [...], "layout": {...}}`` — from its definition plus the columns of each of
    its subplots (``None``: nothing, its source has no cells). The **server** builds this, not the client, so every
    shell draws the same chart from the same JSON (`e0-3-web-surface-notes.md`)."""
    subplot, (columns,) = spec.subplot, read
    kind = CATALOGUE[subplot.kind]
    bound = Bound() if columns is None else bind(kind, columns, {})
    drawn = kind.draw(bound, subplot.options, subplot.axis_titles)
    return {
        "data": drawn.data,
        "layout": {"title": {"text": spec.title}, "showlegend": spec.legend and drawn.legend, **drawn.layout},
    }


def sample_figure(kind: str) -> dict:
    """The figure of a kind's sample data: what the preview shows while there is nothing to draw (D1863)."""
    entry = CATALOGUE[kind]
    drawn = entry.draw(bind(entry, entry.sample, {}), entry.defaults(), {axis.id: "" for axis in entry.axes})
    return {"data": drawn.data, "layout": {"title": {"text": ""}, "showlegend": drawn.legend, **drawn.layout}}
