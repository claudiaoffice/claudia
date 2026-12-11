"""The spots of a workbook's footprints (AR-37, :mod:`claudia_core.footprint`): cells, lines and names.

* **cells** are ``Spot("cells", sheet, trait, (row0, col0, row1, col1))``, both ends included. A trait says which part
  of a cell: ``content`` (what was typed), ``style:<slot>:<layer>`` (its looks), ``size`` (the height of a row or the
  width of a column). A row is written as column ``-1`` and a column as row ``-1``, so that the size of row 3 is
  ``(3, -1, 3, -1)``: deleting rows (``(at, -1, last, ALL)``, every trait) takes in the cells *and* the sizes of those
  rows, deleting columns does not take in the size of a row.
* **lines** a structural edit put in are ``Spot("lines", sheet, axis, (at,))``: they lie in the sheet, so taking the
  sheet away meets them, and they never meet each other or anything else.
* a **name** a person gives a range is in the one namespace of the workbook's things (D552), unless it is scoped to a
  sheet. What it names lies in its cells, as the workbook says at the undo.
"""

from __future__ import annotations

from collections.abc import Iterable

from claudia_core import Spot
from claudia_core.object_commands import taken_name, thing

from .names import NameKey
from .refs import SheetId

#: Every row (or column) there is, for a rectangle that spans a whole line.
ALL = 1 << 30
#: The line itself, in a rectangle: column -1 is a row's own (its size), row -1 a column's.
LINE = -1

Rect = tuple[int, int, int, int]

#: The order of a workbook's tabs, sheets and slides together. A tab put back at its place writes it: nothing moves a
#: place in it (AR-37), so a colleague's tab put in somewhere meanwhile refuses rather than misplaces it.
TAB_ORDER = Spot("tabs", "", "order")


def rect_meets(a: Rect, b: Rect) -> bool:
    """Do two rectangles ``(row0, col0, row1, col1)`` share a cell?"""
    return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]


def workbook_extents_meet(space: str, mine: tuple, theirs: tuple) -> bool | None:
    """The workbook's spaces: blocks of cells meet when they share a cell; lines put in never meet, each is new where it
    is. ``None`` for a space that is not the workbook's own."""
    if space == "cells":
        return rect_meets(mine, theirs)
    if space == "lines":
        return False
    return None


def cells(sheet: str, trait: str, rect: Rect) -> Spot:
    """The spot of a block of cells of ``sheet`` (``trait`` ``""``: everything in them)."""
    return Spot("cells", sheet, trait, rect)


def lines(sheet: str, axis: str, at: int, count: int) -> Spot:
    """The spot of whole rows or columns: their cells, their looks and their sizes."""
    last = at + count - 1
    return cells(sheet, "", (at, LINE, last, ALL) if axis == "row" else (LINE, at, ALL, last))


def styled_lines(layer: str, area: Rect) -> Rect:
    """Where the looks of a layer lie: whole columns and whole rows as the lines themselves (``LINE``), so that a
    structural edit across the other way does not meet them; the whole sheet in no line; a range in its cells."""
    r0, c0, r1, c1 = area
    if layer == "column":
        return (LINE, c0, LINE, c1)
    if layer == "row":
        return (r0, LINE, r1, LINE)
    if layer == "sheet":
        return (LINE, LINE, LINE, LINE)
    return area


def line_size(sheet: str, axis: str, index: int) -> Spot:
    """The spot of the height of a row or the width of a column."""
    return cells(sheet, "size", (index, LINE, index, LINE) if axis == "row" else (LINE, index, LINE, index))


def put_in(sheet: str, axis: str, at: int) -> Spot:
    """The spot of lines a structural edit put in."""
    return Spot("lines", sheet, axis, (at,))


def blocks(sheet: str, trait: str, positions: Iterable[tuple[int, int]]) -> list[Spot]:
    """The spots of the cells at ``positions``, joined into rectangles: a run of cells in a row, and rows with the same
    runs one under the other. A paste of a block is one spot, however many cells it has."""
    found: list[Rect] = []
    growing: dict[tuple[int, int], tuple[int, int]] = {}  # a run of columns -> its first and last row so far
    for row, cols in sorted(_by_row(positions).items()):
        runs = _runs(cols)
        ended = [run for run, (_, last) in growing.items() if run not in runs or last != row - 1]
        found.extend((growing[run][0], run[0], growing.pop(run)[1], run[1]) for run in ended)
        for run in runs:
            growing[run] = (growing.get(run, (row, row))[0], row)
    found.extend((first, run[0], last, run[1]) for run, (first, last) in growing.items())
    return [cells(sheet, trait, rect) for rect in found]


def _by_row(positions: Iterable[tuple[int, int]]) -> dict[int, list[int]]:
    rows: dict[int, list[int]] = {}
    for row, col in positions:
        rows.setdefault(row, []).append(col)
    return rows


def _runs(cols: list[int]) -> list[tuple[int, int]]:
    """Columns joined into runs of neighbours ``(first, last)``."""
    found: list[tuple[int, int]] = []
    for col in sorted(set(cols)):
        if found and found[-1][1] == col - 1:
            found[-1] = (found[-1][0], col)
        else:
            found.append((col, col))
    return found


def named(key: NameKey) -> Spot:
    """The spot of a name: in the workbook's one namespace (D552) when it is the workbook's, its sheet's own else."""
    scope, text = key
    return taken_name(text) if scope is None else Spot("name", f"{scope}!{text}")


def name_parts(spot: Spot) -> NameKey:
    """The registry's key of a name, from the name's :func:`named` spot."""
    scope, bang, text = spot.id.partition("!")
    return (SheetId(scope), text) if bang else (None, spot.id)


def sheet_of(sheet: str | None) -> list[Spot]:
    """What a command on a sheet needs: the sheet."""
    return [] if sheet is None else [thing(sheet)]
