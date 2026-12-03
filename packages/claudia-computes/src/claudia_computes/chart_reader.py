"""The reader of charts (E6.33, D1870): the only place that knows sheets and series in rows. It makes typed columns of
the cells of a chart's source, turned once when the series are in rows."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

from .chart_kinds.columns import Column, Columns, ColumnType, text_of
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

    columns = []
    for place, line in enumerate(lines):
        header = None if header_line is None else text_of(value_at(line, header_line)) or None
        values = tuple(value_at(line, index) for index in range(first, last + 1))
        columns.append(Column(place, line, header, _type(values), values))
    return Columns(tuple(columns), window.sheet.id, window.rows, first, last, header_line, leads)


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
