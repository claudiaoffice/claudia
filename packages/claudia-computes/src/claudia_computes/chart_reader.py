"""The reader of charts (E6.33, D1870): the only place that knows sheets and series in rows. It makes typed columns of
the cells of a chart's source, turned once when the series are in rows."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Literal, cast

from .chart_colours import NameCell
from .chart_kinds.columns import Column, Columns, ColumnType, Pointer, text_of
from .values import ErrorValue, Value

if TYPE_CHECKING:
    from .model import Sheet


@dataclass(frozen=True)
class Window:
    """The cells a source is right now, and what it says of them."""

    sheet: Sheet
    row0: int
    col0: int
    row1: int
    col1: int
    header_row: bool
    rows: bool = False
    #: What a channel points to a column by. ``ids`` are those of a table's columns, ``name`` is that of a result.
    by: Literal["id", "name", "position"] = "position"
    ids: Sequence[str] = ()
    name: str = ""
    #: How many of the last columns are totals of a pivot table.
    totals: int = 0
    #: What a number in a cell (row, column, number) shows if its format is a date, else ``None``; ``None`` when no cell
    #: of the source has a date format.
    date_at: Callable[[int, int, float], str | None] | None = None
    #: What the cell (row, column) is as a name cell (D1878, D1879), ``None`` when no cell colours a series.
    name_at: Callable[[int, int], NameCell | None] | None = None


def read(window: Window) -> Columns:
    """The columns of a source.

    **The header convention (D207, D208):** the first column names each category when the series are in columns (the
    other way around for rows), by the source's own shape. The first *row* does the same unless the source says it has
    no header row. A row or column that has only one line to give is data only, so that a source of one row or one
    column stays usable."""
    has_row = window.header_row and window.row1 > window.row0
    has_col = window.col1 > window.col0
    if window.rows:
        lines, leads = range(window.row0, window.row1 + 1), has_row
        header_line = window.col0 if has_col else None
        first, last = window.col0 + has_col, window.col1
    else:
        lines, leads = range(window.col0, window.col1 + 1), has_col
        header_line = window.row0 if has_row else None
        first, last = window.row0 + has_row, window.row1

    def value_at(line: int, index: int) -> Value:
        return _value(window.sheet, (line, index) if window.rows else (index, line))

    def named(line: int) -> bool:
        headed = not window.rows or window.header_row or header_line is None
        return headed or isinstance(value_at(line, cast(int, header_line)), str)

    headers = [None if header_line is None else text_of(value_at(line, header_line)) or None for line in lines]

    def name_cell(line: int) -> NameCell | None:
        if header_line is None or window.name_at is None:
            return None
        return window.name_at(*((line, header_line) if window.rows else (header_line, line)))

    pointers = _pointers(window, headers)
    columns = []
    for place, line in enumerate(lines):
        values = tuple(value_at(line, index) for index in range(first, last + 1))
        shown = _dates(window, line, first, values)
        kind = "date" if shown else _type(values)
        total = place >= len(lines) - window.totals
        cells = None
        if kind == "category" and window.name_at is not None:
            at = window.name_at
            cells = tuple(at(*((line, index) if window.rows else (index, line))) for index in range(first, last + 1))
        column = Column(pointers[place], line, headers[place], kind, values, shown, total, named(line), name_cell(line))
        columns.append(replace(column, cells=cells) if cells is not None else column)
    return Columns(
        tuple(columns), window.sheet.id, window.rows, first, last, header_line, leads, window.by, window.name
    )


def _pointers(window: Window, headers: Sequence[str | None]) -> Sequence[Pointer | None]:
    """What a channel points to each column by; two columns of a result that share a name, without regard to case,
    cannot be told apart, so nothing points to them."""
    if window.by == "id":
        return window.ids
    if window.by == "position":
        return range(len(headers))
    counted = Counter((header or "").casefold() for header in headers)
    return [header if header and counted[header.casefold()] == 1 else None for header in headers]


def _dates(window: Window, line: int, first: int, values: Sequence[Value]) -> tuple[str | None, ...] | None:
    """What the cells of a date column show: one whose numbers all have a date format (D1872). ``None`` for another."""
    if window.date_at is None:
        return None
    shown: list[str | None] = []
    dated = False
    for index, value in enumerate(values, start=first):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            shown.append(text_of(value))
            continue
        row, col = (line, index) if window.rows else (index, line)
        text = window.date_at(row, col, value)
        if text is None:
            return None
        shown.append(text)
        dated = True
    return tuple(shown) if dated else None


def _value(sheet: Sheet, position: tuple[int, int]) -> Value:
    """What a cell shows; a formula that gives nothing is 0, as the sheet shows it."""
    content = sheet.view(position)
    if content is None or (content.get("spill") and content["v"] == ""):
        return None
    return ErrorValue(content["v"]) if content["t"] == "error" else content["v"]


def _type(values: Sequence[Value]) -> ColumnType:
    """A column with a number or a truth value in it is numbers, and so is one of which nothing says otherwise: an empty
    one, or errors only."""
    if any(isinstance(value, (bool, int, float)) for value in values):
        return "number"
    return "category" if any(isinstance(value, str) for value in values) else "number"
