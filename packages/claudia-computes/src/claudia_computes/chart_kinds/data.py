"""How the cells of a chart's source are read (E6.33): what a kind's reader is given, and what it makes of it."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from ..refs import CellRef


@dataclass(frozen=True)
class ChartSeries:
    """One series' name and values, in the order the chart draws them."""

    name: str
    values: tuple[float, ...]


@dataclass(frozen=True)
class SeriesData:
    """Categories and the series over them: the shape a bar chart reads, and a line chart would."""

    categories: tuple[str, ...] = ()
    series: tuple[ChartSeries, ...] = ()


@dataclass(frozen=True)
class SourceCells:
    """The cells a source names right now: the value at a cell (``None``: empty), the corners, and whether the first
    row is a header row."""

    value_at: Callable[[int, int], object]
    first: CellRef
    last: CellRef
    header_row: bool

    def text_at(self, row: int, col: int) -> str | None:
        value = self.value_at(row, col)
        if value is None:
            return None
        return ("TRUE" if value else "FALSE") if isinstance(value, bool) else str(value)

    def number_at(self, row: int, col: int) -> float:
        """The number at a cell; what is not one plots as 0 rather than failing the whole chart."""
        value = self.value_at(row, col)
        if isinstance(value, bool):
            return 1.0 if value else 0.0
        return float(value) if isinstance(value, (int, float)) else 0.0


def read_series(cells: SourceCells, series_in: str) -> SeriesData:
    """The categories and series of a source.

    **The header convention (D207, D208):** the first column names each category when ``series_in`` is "columns" (the
    other way around for "rows"), read by the source's own shape. The first *row* does the same unless the source says
    it has no header row. A row or column that has only one line to give is data only, with generated names
    ("Series 1", "1", "2", …), so that a source of one row or one column stays usable."""
    first, last = cells.first, cells.last
    has_header_row = cells.header_row and last.row > first.row
    has_header_col = last.col > first.col
    rows = range(first.row + has_header_row, last.row + 1)
    cols = range(first.col + has_header_col, last.col + 1)

    def category(cell: tuple[int, int] | None, number: int) -> str:
        return (None if cell is None else cells.text_at(*cell)) or str(number)

    def name(cell: tuple[int, int] | None, number: int) -> str:
        return (None if cell is None else cells.text_at(*cell)) or f"Series {number}"

    if series_in == "columns":
        return SeriesData(
            tuple(category((r, first.col) if has_header_col else None, i) for i, r in enumerate(rows, start=1)),
            tuple(
                ChartSeries(
                    name((first.row, c) if has_header_row else None, i), tuple(cells.number_at(r, c) for r in rows)
                )
                for i, c in enumerate(cols, start=1)
            ),
        )
    return SeriesData(
        tuple(category((first.row, c) if has_header_row else None, i) for i, c in enumerate(cols, start=1)),
        tuple(
            ChartSeries(name((r, first.col) if has_header_col else None, i), tuple(cells.number_at(r, c) for c in cols))
            for i, r in enumerate(rows, start=1)
        ),
    )
