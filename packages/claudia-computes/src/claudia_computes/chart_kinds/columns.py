"""What the reader makes of a chart's source: typed columns (E6.33, D1870), whichever way the series are."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from ..chart_colours import NameCell
from ..refs import SheetId
from ..values import ErrorValue, Value

type ColumnType = Literal["number", "date", "category"]
#: What a channel keeps: a column's id (a table), its name (a ``SQL()`` result) or its position.
type Pointer = str | int
#: A run of cells, as its first and its last ``(row, column)``.
type Area = tuple[tuple[int, int], tuple[int, int]]


def text_of(value: Value) -> str | None:
    """A value as a chart writes it; ``None`` for an empty cell."""
    if value is None:
        return None
    if isinstance(value, ErrorValue):
        return value.code
    return ("TRUE" if value else "FALSE") if isinstance(value, bool) else str(value)


@dataclass(frozen=True, eq=False)
class Column:
    """One column of a source, or one row of it when the series are in rows."""

    #: ``None``: nothing can point at it, since another column of the result has its name.
    pointer: Pointer | None
    #: Its column on the sheet, or its row with series in rows.
    line: int
    #: The text of its header; ``None`` without one.
    header: str | None
    type: ColumnType
    values: tuple[Value, ...]
    #: What a date column's cells show; ``None`` for a column of another type.
    shown: tuple[str | None, ...] | None = None
    #: The total column of a pivot table, which is drawn only when it is chosen.
    total: bool = False
    #: Whether the header names it for a person. Without a header row a row goes by its number, unless its first cell
    #: is a text.
    named: bool = True
    #: The cell that names it as far as its colour goes (D1878, D1879), ``None`` without a header or when the header's
    #: style is a built-in one.
    name_cell: NameCell | None = None
    #: The name cell of each of its cells, for a column of categories, whose rows name a pie's slices and a box's groups
    #: (D1943); ``None`` for another column, or when no cell colours anything.
    cells: tuple[NameCell | None, ...] | None = None

    def text_at(self, index: int) -> str | None:
        """What a category or the name of a series reads in row ``index``; ``None`` for an empty cell."""
        return text_of(self.values[index]) if self.shown is None else self.shown[index]

    def number_at(self, index: int) -> float | None:
        """The number in row ``index``, ``None`` for what is not one."""
        value = self.values[index]
        if isinstance(value, bool):
            return 1.0 if value else 0.0
        return float(value) if isinstance(value, (int, float)) else None


@dataclass(frozen=True)
class Columns:
    """A source read: its columns, and where they are on the sheet."""

    columns: tuple[Column, ...]
    sheet: SheetId
    #: Whether the columns are rows of the sheet (series in rows).
    rows: bool
    #: The lines of the first and the last value.
    first: int
    last: int
    #: The line of the headers, ``None`` without one.
    header_line: int | None
    #: Whether the first column may give the categories by itself.
    leads: bool
    #: What a pointer is.
    by: Literal["id", "name", "position"] = "position"
    #: The name of the source, when it is a result.
    name: str = ""

    def __len__(self) -> int:
        return self.last - self.first + 1

    def at(self, pointer: Pointer | None) -> Column | None:
        """The column a channel points to, ``None`` when there is none (any more)."""
        wanted = self._folded(pointer)
        return None if wanted is None else next((c for c in self.columns if self._folded(c.pointer) == wanted), None)

    def _folded(self, pointer: Pointer | None) -> Pointer | None:
        return pointer.casefold() if self.by == "name" and isinstance(pointer, str) else pointer

    def cells_of(self, column: Column) -> Area:
        """The cells of a column's values."""
        return self._area(column.line, self.first, self.last)

    def header_of(self, column: Column) -> tuple[int, int] | None:
        """The cell of a column's header."""
        return None if self.header_line is None else self._area(column.line, self.header_line, self.header_line)[0]

    def _area(self, line: int, first: int, last: int) -> Area:
        return ((line, first), (line, last)) if self.rows else ((first, line), (last, line))


def columns_of(*named: tuple[str, ColumnType, tuple[Value, ...]]) -> Columns:
    """Columns that are on no sheet: the sample data of a kind."""
    columns = tuple(Column(i, i, header, kind, values) for i, (header, kind, values) in enumerate(named))
    return Columns(columns, SheetId(""), False, 1, len(named[0][2]) if named else 0, 0, True)
