"""Sheets and cells (E3.1): the window of cells a view shows, what people type, the styles of cells, inserting and
deleting rows and columns, their sizes, and tracing a formula.

Cells travel as ``[row, column, content]`` with zero-based indexes and the content as a client shows it: ``{"t":
"int"|"float"|"text"|"bool", "v": value}``, and for a formula the value it gave (``t`` may also be ``"error"``, with the
code in ``v``) plus its text under ``"f"``. What people type goes through ``parse_input``, so a client sends the text of
the cell (``=B2*2`` for a formula) and the server decides what it means."""

from __future__ import annotations

from collections import Counter

from claudia_computes import (
    CELL_SLOTS,
    AddSheet,
    DeleteCols,
    DeleteRows,
    InsertCols,
    InsertRows,
    ResizeLines,
    SetCells,
    SetCellStyle,
    SheetId,
    Structure,
    WorkbookModel,
    parse_input,
)
from claudia_computes.cellstyles import check_area
from claudia_computes.model import (
    MAX_COL_WIDTH,
    MAX_COLS,
    MAX_ROW_HEIGHT,
    MAX_ROWS,
    MIN_COL_WIDTH,
    MIN_ROW_HEIGHT,
)
from claudia_computes.names import PURPOSES, key_of  # noqa: F401
from claudia_computes.trace import REACHES
from claudia_core import (
    Batch,
    Command,
)

from ...i18n import message_of, msg
from ...protocol import Effect, MethodTable, RequestError
from ...wire import current_revision, done
from .workbook import index_in, workbook_of

MAX_WINDOW_CELLS = 50_000  # positions in one ``cells`` window


MAX_TYPED_CELLS = 10_000  # cells in one ``set_cells``


MAX_RESIZED_LINES = 1_000  # lines in one ``resize_lines``


MAX_SHEET_NAME = 60


AXES = {
    ("row", True): InsertRows,
    ("row", False): DeleteRows,
    ("col", True): InsertCols,
    ("col", False): DeleteCols,
}


SIZE_LIMITS = {"row": (MIN_ROW_HEIGHT, MAX_ROW_HEIGHT), "col": (MIN_COL_WIDTH, MAX_COL_WIDTH)}


class CellTargets:
    """Cells as a style target, ``{"sheet": id, "range": [r0, c0, r1, c1]}`` (E6.13, D307, D311): the two slots of a
    cell, through the shared ``apply_style`` and ``deviate`` (:mod:`claudia_server.style_targets`). A whole sheet,
    whole columns or whole rows are ranges of the sheet's own size, and go into the layer of their shape."""

    key = "sheet"

    def thing(self, model: WorkbookModel, target: dict) -> str:
        sheet = target.get("sheet")
        if not isinstance(sheet, str):
            raise ValueError("a target names its sheet by id")
        check_area(target.get("range"))
        if SheetId(sheet) not in model.sheets:
            raise KeyError(f"no sheet {sheet!r}")
        return "cell"

    def style_in(self, model: WorkbookModel, target: dict, slot: str) -> str | None:
        # The style of the range's first cell: what the menu shows for a selection is its anchor cell's.
        r0, c0, _, _ = target["range"]
        return model.sheet(SheetId(target["sheet"])).cell_styles.style_at(r0, c0, slot)[0]

    def command(self, model: WorkbookModel, target: dict, slot: str, style: str) -> Command:
        return SetCellStyle.applying(model, SheetId(target["sheet"]), slot, check_area(target["range"]), style)

    def uses(self, model: WorkbookModel) -> Counter[str]:
        counted: Counter[str] = Counter()
        for sheet in model.sheets.values():
            counted.update(sheet.cell_styles.uses())
        return counted


def _typed(ctx, items: list) -> tuple[tuple[int, int, dict | None], ...]:
    if len(items) > MAX_TYPED_CELLS:
        raise RequestError("bad_request", msg("set_cells: at most {limit} cells at a time", limit=MAX_TYPED_CELLS))
    cells = []
    for item in items:
        if not isinstance(item, dict) or set(item) != {"row", "col", "input"}:
            raise RequestError("bad_request", msg("set_cells: each cell is an object with row, col and input"))
        text = item["input"]
        if not isinstance(text, str) or len(text) > ctx.limits.max_text:
            raise RequestError(
                "bad_request",
                msg("set_cells: input must be text of at most {limit} characters", limit=ctx.limits.max_text),
            )
        cells.append(
            (index_in(item["row"], MAX_ROWS, "row"), index_in(item["col"], MAX_COLS, "col"), parse_input(text))
        )
    return tuple(cells)


def fresh_sheet_id(workbook: WorkbookModel) -> str:
    """The next sheet id (``s2``, ``s3`` ...) that no sheet or slide of the workbook has (they share the tabs) and no
    removed sheet had (CODE-56)."""
    taken = {tab.id for tab in workbook.tabs} | workbook.sheet_ids_used
    number = len(taken) + 1
    while f"s{number}" in taken:
        number += 1
    return f"s{number}"


def _sized(axis: str, items: list) -> tuple[tuple[int, float | None], ...]:
    if len(items) > MAX_RESIZED_LINES:
        raise RequestError(
            "bad_request",
            msg("resize_lines: at most {limit} lines at a time", limit=MAX_RESIZED_LINES),
        )
    limit = MAX_ROWS if axis == "row" else MAX_COLS
    lo, hi = SIZE_LIMITS[axis]
    sizes = []
    for item in items:
        if not (isinstance(item, list) and len(item) == 2):
            raise RequestError("bad_request", msg("resize_lines: each line is [index, size]"))
        index, size = item
        index = index_in(index, limit, "index")
        if size is not None:
            if isinstance(size, bool) or not isinstance(size, (int, float)):
                raise RequestError("bad_request", msg("resize_lines: size must be a number or null"))
            if not lo <= size <= hi:
                raise RequestError("bad_request", msg("resize_lines: size must be between {lo} and {hi}", lo=lo, hi=hi))
        sizes.append((index, None if size is None else float(size)))
    return tuple(sizes)


def add_sheet_methods(table: MethodTable) -> None:
    """Register the sheets and their lines on computes' method table: ``sheets``, ``tabs``, ``add_sheet``,
    ``structure``, ``sizes`` and ``resize_lines``."""

    @table.method("sheets", effect=Effect.VIEW)
    def _sheets(ctx):
        """The sheets in order, each as `{id, name, rows, cols}`; rows and cols are the extent that holds something."""
        return [
            {"id": sheet.id, "name": sheet.name, **dict(zip(("rows", "cols"), sheet.extent(), strict=True))}
            for sheet in workbook_of(ctx).sheets.values()
        ]

    @table.method("tabs", effect=Effect.VIEW)
    def _tabs(ctx):
        """The tabs below the workbook in their one order (E6.31, D1471), each as `{kind, id, name}`: `kind` is
        `"sheet"` or `"slide"`. The event `tabs` says they changed (one came, went, or has another name)."""
        workbook = workbook_of(ctx)
        return [{**tab.to_data(), "name": workbook.thing_name(tab.id)} for tab in workbook.tabs]

    @table.method("add_sheet", "name:str base:revision?", write=True, effect=Effect.COMMAND)
    def _add_sheet(ctx, name, base):
        """Add a sheet at the end. The name must be new (case does not matter) and not empty. Returns the new sheet's id
        and the revision."""
        name = name.strip()
        if not name or len(name) > MAX_SHEET_NAME:
            raise RequestError(
                "bad_request",
                msg("add_sheet: the name must have 1 to {limit} characters", limit=MAX_SHEET_NAME),
            )
        sheet_id = fresh_sheet_id(workbook_of(ctx))
        return done(ctx, AddSheet(SheetId(sheet_id), name), base, sheet=sheet_id)

    @table.method(
        "structure",
        "sheet:str axis:str insert:bool at:int count:int=1 base:revision?",
        write=True,
        effect=Effect.COMMAND,
    )
    def _structure(ctx, *, sheet, axis, insert, at, count, base):
        """Insert or delete `count` rows or columns (`axis` is "row" or "col") at index `at`; cells move with them.
        Colleagues' places in the sheet move too."""
        edit = AXES.get((axis, insert))
        if edit is None:
            raise RequestError("bad_request", msg('structure: axis must be "row" or "col"'))
        return done(ctx, Structure(edit(sheet, at, count)), base)

    @table.method("sizes", "sheet:str", effect=Effect.VIEW)
    def _sizes(ctx, *, sheet):
        """The rows and columns of a sheet that were given a size away from the default (D135), as
        `{revision, rows: [[row, height]], cols: [[col, width]]}`, each sorted by index. A line not listed shows at the
        sheet's default (`DEFAULT_ROW_HEIGHT`/`DEFAULT_COL_WIDTH` in `claudia_computes.model`)."""
        found = workbook_of(ctx).sheet(sheet)
        return {
            "revision": current_revision(ctx),
            "rows": [[r, h] for r, h in sorted(found.row_heights.items())],
            "cols": [[c, w] for c, w in sorted(found.col_widths.items())],
        }

    @table.method("resize_lines", "sheet:str axis:str sizes:list base:revision?", write=True, effect=Effect.COMMAND)
    def _resize_lines(ctx, *, sheet, axis, sizes, base):
        """Set (or clear, with `null`) the height of rows or the width of columns: `axis` is "row" or "col", `sizes` a
        list of `[index, size]`. One change in the history. Same errors as `apply`."""
        if axis not in SIZE_LIMITS:
            raise RequestError("bad_request", msg('resize_lines: axis must be "row" or "col"'))
        return done(ctx, ResizeLines(sheet, axis, _sized(axis, sizes)), base)


def add_cell_methods(table: MethodTable) -> None:
    """Register ``cells``, ``set_cells`` and ``trace`` on computes' method table."""

    @table.method("cells", "sheet:str row0:int row1:int col0:int col1:int", effect=Effect.VIEW)
    def _cells(ctx, *, sheet, row0, row1, col0, col1):
        """The cells that hold something in a window of a sheet (both ends included), sorted by row and column, as
        `{revision, cells: [[row, col, content]]}`; a formula comes with its value and, under `f`, its text. A window
        has at most 50000 positions; ask for what is visible."""
        row0, row1 = index_in(row0, MAX_ROWS, "row0"), index_in(row1, MAX_ROWS, "row1")
        col0, col1 = index_in(col0, MAX_COLS, "col0"), index_in(col1, MAX_COLS, "col1")
        if row1 < row0 or col1 < col0:
            raise RequestError("bad_request", msg("cells: the window must not end before it starts"))
        if (row1 - row0 + 1) * (col1 - col0 + 1) > MAX_WINDOW_CELLS:
            raise RequestError(
                "bad_request",
                msg("cells: window too large (at most {limit} positions)", limit=MAX_WINDOW_CELLS),
            )
        found = workbook_of(ctx).sheet(sheet)
        inside = found.cells_in(row0, row1, col0, col1)
        return {"revision": current_revision(ctx), "cells": [[r, c, found.view((r, c))] for r, c in inside]}

    @table.method("set_cells", "sheet:str cells:list base:revision?", write=True, effect=Effect.COMMAND)
    def _set_cells(ctx, sheet, cells, base):
        """Type into cells: `cells` is a list of `{row, col, input}` where `input` is what the person typed (empty
        clears; a leading apostrophe makes text). One change in the history. Same errors as `apply`."""
        return done(ctx, SetCells(sheet, _typed(ctx, cells)), base)

    @table.method("trace", 'sheet:str row:int col:int reach:str="group" window:list?', effect=Effect.READ)
    def _trace(ctx, *, sheet, row, col, reach, window):
        """Follow a computation (E6.23): the cells that take part in one with this cell, as `{revision, trace}` where
        `trace.cells` is `[[row, col, role]]` with `role` `input`, `calc` or `output`, `other` counts the connected
        cells on other sheets per sheet, and `connected` says whether the cell is part of a computation at all.
        `reach` is `"group"` (everything connected) or `"chain"` (only what the cell feeds and is fed by); `window`
        is `[row0, col0, row1, col1]`, the cells a client shows, to which the listed cells are cut (at most 50000
        positions). Nothing is changed: lighting up cells is a view, not an edit."""
        row, col = index_in(row, MAX_ROWS, "row"), index_in(col, MAX_COLS, "col")
        if reach not in REACHES:
            raise RequestError("bad_request", msg("trace: reach must be one of {reaches}", reaches=", ".join(REACHES)))
        area = None
        if window is not None:
            if not isinstance(window, list) or len(window) != 4:
                raise RequestError("bad_request", msg("trace: window is [row0, col0, row1, col1]"))
            r0, c0 = index_in(window[0], MAX_ROWS, "window row0"), index_in(window[1], MAX_COLS, "window col0")
            r1, c1 = index_in(window[2], MAX_ROWS, "window row1"), index_in(window[3], MAX_COLS, "window col1")
            if r1 < r0 or c1 < c0:
                raise RequestError("bad_request", msg("trace: the window must not end before it starts"))
            if (r1 - r0 + 1) * (c1 - c0 + 1) > MAX_WINDOW_CELLS:
                raise RequestError(
                    "bad_request", msg("trace: window too large (at most {limit} positions)", limit=MAX_WINDOW_CELLS)
                )
            area = (r0, c0, r1, c1)
        try:
            found = workbook_of(ctx).trace(SheetId(sheet), row, col, reach=reach, window=area)
        except KeyError as exc:
            raise RequestError("command_error", message_of(exc)) from None
        return {"revision": current_revision(ctx), "trace": found.to_data()}


def add_cell_style_methods(table: MethodTable) -> None:
    """Register the styles of cells on computes' method table: ``cell_styles``, ``clear_cell_style``,
    ``apply_named_style`` and ``cell_style_at``."""

    @table.method("cell_styles", "sheet:str row0:int row1:int col0:int col1:int", effect=Effect.VIEW)
    def _cell_styles(ctx, *, sheet, row0, row1, col0, col1):
        """The style ranges that meet a window of a sheet, cut to it (E6.13, D307): `{revision, ranges: [{slot, layer,
        area, style}]}`, least specific layer first, so a client paints them in order and a later one wins. `slot` is
        `box` or `words`, `layer` is `sheet`, `column`, `row` or `range`, `area` is `[r0, c0, r1, c1]`. A cell no range
        covers has `body-text` (D313). Unlike `cells`, the window may be as large as the sheet: a range is one entry
        however many cells it covers."""
        row0, row1 = index_in(row0, MAX_ROWS, "row0"), index_in(row1, MAX_ROWS, "row1")
        col0, col1 = index_in(col0, MAX_COLS, "col0"), index_in(col1, MAX_COLS, "col1")
        if row1 < row0 or col1 < col0:
            raise RequestError("bad_request", msg("cell_styles: the window must not end before it starts"))
        found = workbook_of(ctx).sheet(sheet)
        return {"revision": current_revision(ctx), "ranges": found.cell_styles.ranges_in((row0, col0, row1, col1))}

    @table.method(
        "clear_cell_style", "sheet:str range:list slot:str? base:revision?", write=True, effect=Effect.COMMAND
    )
    def _clear_cell_style(ctx, *, sheet, range, slot, base):
        """“Clear cell style” (D317): take the style of `range` away — in one slot, or in both — so that what lies
        beneath shows through: the row's, the column's or the sheet's style, or Body text. One undo step."""
        try:
            area = check_area(range)
            slots = CELL_SLOTS if slot is None else (slot,)
            if slot is not None and slot not in CELL_SLOTS:
                raise ValueError(f"a cell has no slot “{slot}”; it has {', '.join(CELL_SLOTS)}")
            model = workbook_of(ctx)
            steps = [SetCellStyle.applying(model, SheetId(sheet), one, area, None) for one in slots]
        except (KeyError, ValueError) as exc:
            raise RequestError("command_error", message_of(exc)) from None
        try:
            applied = ctx.document.execute(Batch(tuple(steps), "Clear cell style"), author=ctx.user, base=base)
        except ValueError as exc:
            raise RequestError("command_error", message_of(exc)) from None
        return {"revision": applied.revision.to_data()}

    @table.method("apply_named_style", "sheet:str row:int col:int base:revision?", write=True, effect=Effect.COMMAND)
    def _apply_named_style(ctx, *, sheet, row, col, base):
        """“Apply style “Revenue””, the first entry of a cell's menu while its text is the name of a style (D1927): put
        that style into the slots of this one cell it fits (both for a paragraph style, the box for a box style), in one
        step the history names so. The style is the one `WorkbookModel.style_named_at` finds (case and extra spaces do
        not count; not a built-in, hidden or outline style, not one the cell has already); `command_error` when the cell
        names none."""
        row, col = index_in(row, MAX_ROWS, "row"), index_in(col, MAX_COLS, "col")
        model = workbook_of(ctx)
        try:
            found = model.style_named_at(sheet, row, col)
        except KeyError as exc:
            raise RequestError("command_error", message_of(exc)) from None
        if found is None:
            raise RequestError("command_error", msg("The text of this cell is the name of no style to apply."))
        area = (row, col, row, col)
        steps = tuple(
            SetCellStyle.applying(model, SheetId(sheet), slot, area, found.id) for slot in model.slots_taking(found)
        )
        applied = ctx.document.execute(Batch(steps, f"Apply style “{found.name}”"), author=ctx.user, base=base)
        return {"revision": applied.revision.to_data()}

    @table.method("cell_style_at", "sheet:str row:int col:int", effect=Effect.VIEW)
    def _cell_style_at(ctx, *, sheet, row, col):
        """Where a cell's look comes from: `{box: {style, layer}, words: {style, layer}}`, the layer being `range`,
        `row`, `column`, `sheet` or `default` (no range covers it) — what the style menu says about a cell (D307)."""
        row, col = index_in(row, MAX_ROWS, "row"), index_in(col, MAX_COLS, "col")
        styles = workbook_of(ctx).sheet(sheet).cell_styles
        return {
            slot: dict(zip(("style", "layer"), styles.style_at(row, col, slot), strict=True)) for slot in CELL_SLOTS
        }
