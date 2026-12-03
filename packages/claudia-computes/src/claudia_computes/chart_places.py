"""Where a chart goes on a sheet when it comes off a slide ("Move to Sheet", D1867, D1869)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import cast

from claudia_core import Refusal

from .charts import ChartSource, ChartSpec
from .limits import SHOWN_COLS, SHOWN_ROWS
from .model import DEFAULT_COL_WIDTH, DEFAULT_ROW_HEIGHT, CellAnchor, Sheet, WorkbookModel
from .names import Rect, key_of
from .refs import SheetId


def beside_its_cells(model: WorkbookModel, object_id: str, w: int, h: int) -> CellAnchor:
    """Where the chart ``object_id`` of a slide goes on a sheet, ``w`` by ``h`` pixels: beside the cells it reads, or,
    when the name it reads is gone, beside what is written on the nearest sheet. ``Refusal`` in a workbook with no
    sheet."""
    obj = model.get_object(object_id)
    spec = cast(ChartSpec, model.charts[str(obj.body.chart)])
    cells = _cells_of(model, spec.subplot.source)
    if cells is None:
        sheet = _nearest_sheet(model, obj.holder)
        rows, cols = sheet.extent()
        if not rows:
            return _free(model, sheet.id, 0, 0)
        cells = sheet.id, 0, 0, rows - 1, cols - 1
    row, col = _place(model.sheet(cells[0]), cells, w, h)
    return _free(model, cells[0], row, col)


def _cells_of(model: WorkbookModel, source: ChartSource) -> Rect | None:
    """The cells a chart reads; the cell of its query for a result that has none at the moment; ``None`` when the name
    is gone."""
    if source.range is not None:
        first, last = source.range.first, source.range.last
        return cast(SheetId, source.range.sheet), first.row, first.col, last.row, last.col
    named = model.names.get(key_of(source.scope, source.name))
    if named is None:
        return None
    region = model.region_of(named)
    if region is None:
        assert named.anchor is not None  # (only a result has no cells)
        sheet, row, col = named.anchor
        region = sheet, row, col, row, col
    return region


def _nearest_sheet(model: WorkbookModel, slide: str) -> Sheet:
    """The sheet nearest to the left of the slide, or with none there to the right."""
    here = model.tab_index(slide)
    for tab in (*reversed(model.tabs[:here]), *model.tabs[here + 1 :]):
        if tab.kind == "sheet":
            return model.sheets[SheetId(tab.id)]
    raise Refusal("This workbook has no sheet.")


def _place(sheet: Sheet, cells: Rect, w: int, h: int) -> tuple[int, int]:
    """Beside the cells, else below them, wherever the whole chart can be seen; else over them."""
    _, row0, col0, row1, col1 = cells

    def fits_right_of(col: int) -> bool:
        return _pixels(sheet.col_widths, DEFAULT_COL_WIDTH, col, SHOWN_COLS) >= w

    def fits_below(row: int) -> bool:
        return _pixels(sheet.row_heights, DEFAULT_ROW_HEIGHT, row, SHOWN_ROWS) >= h

    if fits_right_of(col1 + 2) and fits_below(row0):
        return row0, col1 + 2
    if not fits_below(row1 + 2):
        return row0, col0
    col = min(col0, SHOWN_COLS - 1)
    while col > 0 and not fits_right_of(col):
        col -= 1
    return row1 + 2, col


def _pixels(sizes: Mapping[int, float], default: int, first: int, end: int) -> float:
    """How long the lines from ``first`` up to ``end`` are together."""
    if first >= end:
        return 0
    own = sum(size - default for line, size in sizes.items() if first <= line < end)
    return (end - first) * default + own


def _free(model: WorkbookModel, sheet: SheetId, row: int, col: int) -> CellAnchor:
    """The cell, or the first one down to the right at which no object hangs, so that two charts of the same cells do
    not lie exactly over each other; as far as the sheet is shown."""
    taken = {(o.anchor.row, o.anchor.col) for o in model.objects_on(sheet) if isinstance(o.anchor, CellAnchor)}
    while (row, col) in taken and row + 1 < SHOWN_ROWS and col + 1 < SHOWN_COLS:
        row, col = row + 1, col + 1
    return CellAnchor(sheet, row, col)
