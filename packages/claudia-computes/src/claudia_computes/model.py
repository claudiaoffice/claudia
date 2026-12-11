"""The computes document model: sheets of cells that hold values or formulas.

A cell *holds* ``Content`` (what was typed: a constant, or a formula as text) and *shows* a value. The first is the
document: it is what commands write, what is serialized and what history keeps. The second is derived from it by
the calculator (``calc``) after every command, so it is never stored and always follows from the contents.

    sheet.cells   stored contents, sparse            {"t": "int"|"float"|"text"|"bool"|"formula", "v": ...}
    sheet.grid    the values the cells show, sparse  int, float, str, bool or ErrorValue (never None)
    sheet.view()  the content a client displays      a constant as stored; a formula as its value plus "f", the formula

Everything that changes a cell goes through ``WorkbookModel`` (``store``, ``restructure``, ``drop_sheet``), which
tells the calculator what happened; commands never touch ``cells`` themselves.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right, insort
from collections import defaultdict
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from heapq import heappop, heappush
from typing import ClassVar, Literal, Self, TypeIs, cast

from claudia_core import (
    N_,
    OBJECT_KINDS,
    SLOTS,
    Command,
    CommandRegistry,
    DocumentModel,
    FontPins,
    FontRequirement,
    ObjectBody,
    ObjectModel,
    PageSetup,
    Palette,
    Refusal,
    Region,
    Requirements,
    Spot,
    StyleBook,
    StyleDef,
    VisualObject,
    builtin_palette,
    fits,
    new_registry,
)
from claudia_core.slides import Slide, SlideAnchor, Slides, check_on_slide, room_on_slide, turned_on_slide

from . import chart_reader
from .calc import Calculator
from .cellstyles import CellStyles, Piece
from .chart_colours import NameCell, shown_colour
from .chart_kinds import Columns, Problem
from .charts import FORMAT as CHART_FORMAT
from .charts import ChartSource, ChartSpec, Drawing, Reader, drawing_of, in_bounds, moved, moved_in
from .formula.rewrite import adjusted, renamed_name, reprinted, without_sheet
from .functions.registry import FunctionRegistry
from .limits import MAX_COLS, MAX_ROWS  # noqa: F401  (the names have lived here: other packages import them from here)
from .names import NamedRange, NameKey, Names, Rect, key_of, name_problem
from .numformats import ENGLISH, NumberFormatBook, Symbols, kind_of, render
from .outcomes import InputCell, OutcomeTable, Summary
from .pivot_render import PivotResult, PivotRole
from .pivots import PivotEntry, Pivots
from .printing import DEFAULT_SHEET_PRINT, SheetPrintSetup, sheet_print_to_data
from .refs import CellRef, Position, RangeRef, SheetId, StructuralEdit, column_name, parse_range_ref
from .spill import Table
from .sql import column_names, column_type, run_query
from .styles import builtin_styles
from .trace import Trace, Window
from .trace import follow as follow_computation
from .values import ErrorValue, Value, format_value

Content = dict | None  # None (empty) or {"t": "int"|"float"|"text"|"bool"|"formula", "v": ...}
Cells = list[tuple[int, int, Content]]
NameRestores = list[tuple[NameKey, NamedRange | None]]  # (key, the name as it was, None: there was none)

#: The word a new workbook's first sheet is called by, said in its maker's language (UX-87); the same word as the
#: web's "Sheet" that names the next one, so both are found in one entry of the catalog.
SHEET = N_("Sheet")

# Row height and column width (D135): sheet layout, not a cell style — a line not in ``Sheet.row_heights`` or
# ``col_widths`` shows at the default. Pixels, matching the grid's own units; the bounds keep a line shrinkable
# a long way without a drag ever hiding it outright (there is no separate hide-row/column feature yet).
DEFAULT_ROW_HEIGHT = 26
DEFAULT_COL_WIDTH = 96
MIN_ROW_HEIGHT = 8
MAX_ROW_HEIGHT = 1_000
MIN_COL_WIDTH = 16
MAX_COL_WIDTH = 2_000

# Floating objects anchored to a cell (E6.17, E10.16): a shared ``ObjectBody`` plus a ``CellAnchor``. The
# body — kind, size, style, text, shape, image, rotation, snap — is ``claudia_core``'s and the same in all three
# apps; the anchor is the only part that is a sheet's own.
#
# An object's anchor and size never change because of a structural edit (row/column insert, delete, or a
# row/column resize) — only ``MoveObject`` (the person dragging it) changes where it sits. That is a deliberate
# policy, not an oversight: a picture should not leap across the sheet because somebody inserted a row above it.
# It is why ``CellAnchor`` is not a ``RangeRef`` and takes no part in ``refs.adjusted``.
MIN_OBJECT_SIZE = 20  # pixels; an object is at least this wide and this tall
MAX_OBJECTS_PER_SHEET = 500


def _is_whole(value: object) -> TypeIs[int]:
    """``True`` for a plain ``int`` (not a ``bool``), narrowing the type for the caller."""
    return type(value) is int


@dataclass(frozen=True)
class CellAnchor:
    """Where an object sits on a sheet: its top-left corner pinned to a cell.

    This is the only thing about a computes object that creates and composes do not share. ``row``/``col`` are
    the anchor cell; the object's pixel size lives in its body. Nothing in the model ever moves or resizes it on
    its own (see the note above)."""

    kind: ClassVar[str] = "cell"
    sheet: SheetId
    row: int
    col: int

    @property
    def holder(self) -> str:
        """The sheet this object belongs to."""
        return str(self.sheet)

    def to_data(self) -> dict:
        """The plain-data form: what the log stores and clients are sent."""
        return {"kind": self.kind, "holder": str(self.sheet), "row": self.row, "col": self.col}

    @classmethod
    def from_data(cls, data: dict) -> CellAnchor:
        """Read an anchor sent by a client or stored in the log; ``ValueError`` if it is not one."""
        if data.get("kind") != cls.kind:
            raise ValueError(f"computes knows only cell anchors, not {data.get('kind')!r}")
        sheet, row, col = data.get("holder"), data.get("row"), data.get("col")
        if not isinstance(sheet, str) or not _is_whole(row) or not _is_whole(col):
            raise ValueError("a cell anchor names a sheet and whole row and col")
        return cls(SheetId(sheet), row, col)


#: One floating thing on a sheet: an image, and (as the shared layer grows into computes) a shape or text box.
type SheetObject = VisualObject[CellAnchor]


@dataclass(frozen=True)
class Tab:
    """What a person selects in the strip below a workbook: a sheet or a slide, by id (glossary: Tab). A workbook's
    ``tabs`` is the one order of its sheets and slides (D1471)."""

    kind: Literal["sheet", "slide"]
    id: str

    def to_data(self) -> dict:
        """The plain-data form: what a snapshot stores and clients are sent."""
        return {"kind": self.kind, "id": self.id}

    @classmethod
    def from_data(cls, data: dict) -> Tab:
        """Inverse of :meth:`to_data`; ``ValueError`` if it is not a tab."""
        kind, tab_id = data.get("kind"), data.get("id")
        if kind not in ("sheet", "slide") or not isinstance(tab_id, str):
            raise ValueError("a tab is a sheet or a slide, by id")
        return cls(kind, tab_id)


_default_functions: FunctionRegistry | None = None


def default_functions() -> FunctionRegistry:
    """The built-in functions, one registry for all workbooks of the process."""
    global _default_functions  # noqa: PLW0603
    if _default_functions is None:
        from .functions.builtin import builtin_registry

        _default_functions = builtin_registry()
    return _default_functions


def content_of(value) -> Content:
    """Typed content for a Python value (``None`` is an empty cell). An ``ErrorValue`` becomes an ``error`` content,
    which is how a client is told about a formula that ended in an error."""
    if value is None:
        return None
    if isinstance(value, bool):
        return {"t": "bool", "v": value}
    if isinstance(value, int):
        return {"t": "int", "v": value}
    if isinstance(value, float):
        return {"t": "float", "v": value}
    if isinstance(value, ErrorValue):
        return {"t": "error", "v": value.code, **({"d": value.detail} if value.detail else {})}
    return {"t": "text", "v": str(value)}


def value_of(content: Content) -> Value:
    """The value a constant content shows (formulas show what they calculate: this gives ``None`` for them)."""
    if content is not None and content["t"] in ("int", "float", "text", "bool"):
        return content["v"]
    return None


class _LiveMax:
    """The largest of a set of non-negative ints that gains and loses members, without rescanning on removal.

    A max-heap of values that have ever been live, lazily cleaned: a value no longer live is dropped only once it
    would be the answer, not when it stops being live. Cost is amortized over how often a value newly becomes live,
    never over how many values are currently live — the same trade a hash index makes against a sorted one."""

    __slots__ = ("_heap", "_live")

    def __init__(self) -> None:
        self._heap: list[int] = []
        self._live: dict[int, int] = {}  # value -> how many times it is currently live

    def add(self, value: int) -> None:
        count = self._live.get(value, 0)
        self._live[value] = count + 1
        if count == 0:
            heappush(self._heap, -value)

    def discard(self, value: int) -> None:
        count = self._live.get(value, 0)
        if count <= 1:
            self._live.pop(value, None)
        else:
            self._live[value] = count - 1

    def max(self) -> int:
        """The largest live value, or -1 if nothing is live."""
        while self._heap and self._live.get(-self._heap[0], 0) == 0:
            heappop(self._heap)
        return -self._heap[0] if self._heap else -1


class Sheet:
    """One sheet of a workbook: its cells (sparse), the values they show, and its row heights and column widths."""

    def __init__(self, sheet_id: SheetId, name: str):
        self.id = sheet_id
        self.name = name
        self.cells: dict[Position, dict] = {}  # sparse: only cells that hold something
        self.grid: dict[Position, Value] = {}  # sparse: the values they show
        self.rows_used = 0  # rows and columns beyond these hold nothing
        self.cols_used = 0
        self.cell_styles = CellStyles()  # the style ranges of the cells' two slots (E6.13, D307)
        self.row_heights: dict[int, float] = {}  # sparse: only rows resized away from DEFAULT_ROW_HEIGHT
        self.col_widths: dict[int, float] = {}  # sparse: only columns resized away from DEFAULT_COL_WIDTH
        #: Cells that show a part of the result of a ``SQL()`` formula (``position -> the formula's key``): they are
        #: not stored (they are not in ``cells``), they cannot be written and the formula owns them (E6.5).
        self.spilled: dict[Position, tuple[SheetId, int, int]] = {}
        #: Derived, not stored (kept by ``claudia_computes.outcomes`` after every calculation): the cells that hold
        #: alternatives (``{800, 1000, 1300}``) and, for the cells that depend on them, where their outcomes lie.
        self.alternatives: dict[Position, InputCell] = {}
        self.outcomes: dict[Position, Summary] = {}
        self._tick = 0
        self._epoch = 0  # the tick of the last change to every column at once (rows moved)
        self._columns: dict[int, int] = {}  # column -> tick of its last change
        # The row/column index behind `cells_in` and `extent` (QA review 2026-11-06, PERF-01, PERF-05): kept
        # incrementally on every single-cell set/clear (`_note_filled`/`_note_emptied`, called from
        # `WorkbookModel.store`), so a window query or the extent cost what they return, not the size of the sheet.
        # A structural edit moves or destroys cells wholesale, so `refit` rebuilds this the same way it already
        # rebuilds `rows_used`/`cols_used` — that path was already O(sheet size) and stays so.
        self._row_cols: dict[int, list[int]] = {}  # row -> sorted columns that hold something, for `cells_in`
        self._rows_live = _LiveMax()  # rows that hold something, for `extent`
        self._cols_live = _LiveMax()  # columns that hold something, for `extent`

    def to_data(self) -> dict:
        """The sheet as plain data for a snapshot: id, name, cell contents and the resized rows and columns."""
        return {
            "id": self.id,
            "name": self.name,
            "cells": [[r, c, content] for (r, c), content in sorted(self.cells.items())],
            "row_heights": [[r, h] for r, h in sorted(self.row_heights.items())],
            "col_widths": [[c, w] for c, w in sorted(self.col_widths.items())],
            "cell_styles": self.cell_styles.to_data(),
        }

    def sizes(self, axis: str) -> dict[int, float]:
        """The sparse size overrides for ``axis`` ("row" heights or "col" widths); a line missing from it is at the
        default. The returned dict is the sheet's own: mutate it to resize, same as ``cells``."""
        return self.row_heights if axis == "row" else self.col_widths

    # -- values
    def set_value(self, position: Position, value: Value) -> bool:
        """Show ``value`` at ``position`` (``None``: nothing). Returns whether that was a change."""
        old = self.grid.get(position)
        if value is None:
            if old is None:
                return False
            del self.grid[position]
        else:
            if old is not None and old.__class__ is value.__class__ and old == value:
                return False
            self.grid[position] = value
            row, col = position
            if row >= self.rows_used:
                self.rows_used = row + 1
            if col >= self.cols_used:
                self.cols_used = col + 1
        self._tick += 1
        self._columns[position[1]] = self._tick
        return True

    def column_version(self, col: int) -> int:
        """Changes whenever a value in the column does (lookup indexes of the column stay good until it does)."""
        return max(self._epoch, self._columns.get(col, 0))

    def version(self) -> int:
        """Changes whenever any value on the sheet does."""
        return self._tick

    def bump_all(self) -> None:
        """Everything may have moved: every column has changed."""
        self._tick += 1
        self._epoch = self._tick

    def refit(self) -> None:
        """Recount how far the sheet reaches and rebuild the row/column index (after cells moved or went: a
        structural edit, or loading from storage). Single-cell edits stay incremental instead — see `_note_filled`
        and `_note_emptied`, called from `WorkbookModel.store`."""
        self.rows_used = max((r for r, _ in self.grid), default=-1) + 1
        self.cols_used = max((c for _, c in self.grid), default=-1) + 1
        grouped: dict[int, list[int]] = {}
        for row, col in (*self.cells, *self.spilled):
            grouped.setdefault(row, []).append(col)
        self._row_cols = {row: sorted(cols) for row, cols in grouped.items()}
        self._rows_live = _LiveMax()
        self._cols_live = _LiveMax()
        for row, cols in self._row_cols.items():
            self._rows_live.add(row)
            for col in cols:
                self._cols_live.add(col)

    # -- the row/column index: `cells_in` and `extent` cost what they return, not the size of the sheet
    def _note_filled(self, position: Position) -> None:
        """A cell that was empty now holds something."""
        row, col = position
        insort(self._row_cols.setdefault(row, []), col)
        self._rows_live.add(row)
        self._cols_live.add(col)

    def _note_emptied(self, position: Position) -> None:
        """A cell that held something is now empty; shrinks the index the same way `_note_filled` grew it."""
        row, col = position
        cols = self._row_cols.get(row)
        if cols is not None:
            at = bisect_left(cols, col)
            if at < len(cols) and cols[at] == col:
                del cols[at]
            if not cols:
                del self._row_cols[row]
        self._rows_live.discard(row)
        self._cols_live.discard(col)

    # -- cells a SQL() result fills
    def spill_value(self, position: Position, value: Value, owner: tuple[SheetId, int, int]) -> bool:
        """Show ``value`` at ``position`` as part of the result ``owner`` gave. Returns whether anything changed."""
        new = position not in self.spilled
        if new:
            self.spilled[position] = owner
            self._note_filled(position)
        return self.set_value(position, value) or new

    def spill_clear(self, position: Position) -> bool:
        """The cell is no longer part of a result: it is empty. Returns whether it was."""
        if self.spilled.pop(position, None) is None:
            return False
        self._note_emptied(position)
        self.set_value(position, None)
        return True

    def blocker(self, first: Position, last: Position, owner: tuple[SheetId, int, int]) -> Position | None:
        """The first cell (row by row) of the rectangle, other than the cell of ``owner`` itself, that holds
        something of its own or is part of another result, or ``None`` when the rectangle is free for ``owner``."""
        (row0, col0), (row1, col1) = first, last
        own = (owner[1], owner[2])

        def in_the_way(position: Position) -> bool:
            return position != own and (position in self.cells or self.spilled.get(position, owner) != owner)

        if (row1 - row0 + 1) * (col1 - col0 + 1) <= len(self.cells) + len(self.spilled):
            return next(
                (
                    (row, col)
                    for row in range(row0, row1 + 1)
                    for col in range(col0, col1 + 1)
                    if in_the_way((row, col))
                ),
                None,
            )
        found = [p for p in (*self.cells, *self.spilled) if row0 <= p[0] <= row1 and col0 <= p[1] <= col1]
        return min((p for p in found if in_the_way(p)), default=None)

    def cells_in(self, row0: int, row1: int, col0: int, col1: int) -> list[Position]:
        """Positions that hold something inside a window (both ends included), sorted by row then column. Costs the
        number of rows in the window plus the number of cells returned — never the size of the sheet."""
        found: list[Position] = []
        for row in range(row0, row1 + 1):
            cols = self._row_cols.get(row)
            if not cols:
                continue
            lo, hi = bisect_left(cols, col0), bisect_right(cols, col1)
            found.extend((row, col) for col in cols[lo:hi])
        return found

    def extent(self) -> tuple[int, int]:
        """Rows and columns that hold something (the same extent `_sheets`/`_extent` report), amortized O(1) —
        never a scan of the sheet."""
        return self._rows_live.max() + 1, self._cols_live.max() + 1

    # -- what a client displays
    def view(self, position: Position) -> dict | None:
        """The content of a cell as a client shows it: a constant as stored, a formula as the value it gave (in the
        form of a constant, ``error`` for an error) with the formula itself under ``"f"``. A cell that shows a
        part of a query result carries ``"spill": true`` and, under ``"from"``, the ``[row, col]`` of the formula that
        fills it."""
        content = self.cells.get(position)
        if content is None and position in self.spilled:  # (a part of a query result: shown, not stored)
            part = content_of(self.grid.get(position)) or {"t": "text", "v": ""}
            _, row, col = self.spilled[position]  # (the cell of the formula that fills it, on this same sheet)
            return {**part, "spill": True, "from": [row, col]}
        if content is None or content["t"] != "formula":
            return content
        value = self.grid.get(position)
        shown = content_of(0 if value is None else value)
        view = {**shown, "f": content["v"]}  # type: ignore[dict-item]
        alternatives = self.alternatives.get(position)
        if alternatives is not None:  # (an input: the formula bar shows what was typed, the client the alternatives)
            view["f"] = alternatives.text
            view["alts"] = [alt.to_data() for alt in alternatives.alts]
        outcomes = self.outcomes.get(position)
        if outcomes is not None:
            view["out"] = outcomes.to_data()
        return view


@dataclass(frozen=True)
class Restructured:
    """What a structural edit changed beside moving it, for the undo: the cells that were deleted, for every sheet the
    formulas whose text had to change, the sizes of the deleted lines, the pieces of style ranges that lay on them, and
    the names and the charts that changed, all as they were."""

    destroyed: Cells
    formulas: dict[SheetId, Cells]
    sizes: tuple[tuple[int, float], ...]
    styles: list[tuple[str, str, Piece]]
    names: NameRestores
    charts: list[ChartSpec]


class WorkbookModel(DocumentModel, ObjectModel[CellAnchor | SlideAnchor]):
    """The state of a computes document: its sheets and slides in one tab order, charts, objects, style book and
    palette."""

    app: ClassVar[str] = "computes"
    # 3: the workbook also carries images and objects anchored to cells (E6.17)
    # 4: objects are a shared body plus a CellAnchor, and the workbook carries a style book (E10.16)
    # 5: the workbook carries its own colour palette (D200)
    # 6: the workbook carries diagram definitions and chart tabs, either of which may show one (E6.6)
    # 7: the workbook carries names: named ranges, tables and query results (E6.5, D600)
    # 8: the workbook carries the seed and draw number of its random numbers (E6.22, D291)
    # 9: object bodies carry a description
    # 10: the workbook carries its named number formats (D378)
    # 11: containers (D390)
    # 12: how it is printed, and its language (E6.19, D1001)
    # 13: names have ids (D552)
    state_schema: ClassVar[int] = (
        21  # 21: each sheet's and slide's objects are stored front first (D1740); 20: a chart is a list of
        # subplots (format 2, D1861); 19: the definitions of the charts are stored under ``charts`` and the object kind
        # is ``chart`` (D1476);
        # 18: no chart tabs, a chart is an object on a sheet or a slide (E6.31 step 3, D1475); 17: tabs, one order
        # of sheets and slides, and the slides as records (E6.31, D1471); 16: sheets, chart tabs and named ranges may
        # have descriptions (D1317); 15: an object body has one ``ref``; 14: the workbook carries its pivot tables
    )
    registry: ClassVar[CommandRegistry] = new_registry()

    object_kinds: ClassVar[tuple[str, ...]] = OBJECT_KINDS
    name_taken: ClassVar[Mapping[str, str]] = {
        **ObjectModel.name_taken,
        "sheet": N_("There is already a sheet called “{name}”"),
        "slide": N_("There is already a slide called “{name}”"),
        "range": N_("There is already a named range called “{name}”"),
    }
    min_object_size: ClassVar[int] = MIN_OBJECT_SIZE
    max_objects_per_holder: ClassVar[int] = MAX_OBJECTS_PER_SHEET

    def __init__(
        self,
        functions: FunctionRegistry | None = None,
        styles: StyleBook | None = None,
        palette: Palette | None = None,
    ):
        super().__init__()
        #: The sheets, in the order the tabs have them (``tabs`` is that order; this is what a sheet is).
        self.sheets: dict[SheetId, Sheet] = {}
        #: What each slide is, with its name and description (E6.31, D1470); their order is in ``tabs``.
        self.slides = Slides()
        #: The one order of the sheets and slides, every one of them in it exactly once (D1471), kept so by
        #: :meth:`add_sheet`, :meth:`drop_sheet`, :meth:`add_slide` and :meth:`remove_slide` and nowhere else.
        self.tabs: list[Tab] = []
        #: Every sheet id this workbook has had, removed ones included. A new sheet never gets one of them, or the
        #: undo of a removal would bring back a second sheet of that id (CODE-56). It only grows.
        self.sheet_ids_used: set[str] = set()
        self.calc = Calculator(self, functions or default_functions())
        self._ids: dict[str, SheetId] | None = None
        self.styles: StyleBook = styles if styles is not None else builtin_styles()
        #: The colours of this workbook, by what they mean. Part of the document, so it looks the same on
        #: whichever server it is opened (D200); the built-in styles are written entirely in terms of it.
        self.palette: Palette = palette if palette is not None else builtin_palette()
        #: Named ranges, tables and the results of ``SQL()`` formulas (E6.5): see :class:`~claudia_computes.Names`.
        self.names = Names()
        #: What was written about a sheet or a named range, by its id (see D1317 and D1318). It is a plain
        #: string beside the name, as an object's description is. Kept when the thing is removed, for the undo.
        self.thing_descriptions: dict[str, str] = {}
        #: The pivot tables of the workbook, as :class:`~claudia_computes.Pivots` (E6.30).
        self.pivots = Pivots()
        #: The seed and the draw number every random number is a function of (D291). Both are part of the document, so
        #: everybody sees the same numbers; ``Resample`` raises the draw number, ``SetRandomSeed`` changes the seed.
        self.random_seed = 0
        self.random_draw = 0
        #: The named number formats a cell style can point at, saying how numbers look and never what they are (D378).
        self.number_formats = NumberFormatBook()
        #: The page the workbook prints on (paper, margins, page numbers), one for all sheets (D1004).
        self.print_page: PageSetup = PageSetup()
        #: How each sheet prints, by id; only those that differ from :data:`DEFAULT_SHEET_PRINT` (D1004).
        self.sheet_print: dict[str, SheetPrintSetup] = {}
        #: The language of the workbook, a BCP 47 tag, or ``None`` when it is not known: the layout hyphenates by it
        #: (D915).
        self.language: str | None = None

    def sheet_print_of(self, target: str) -> SheetPrintSetup:
        """How a sheet prints: its own setup, or the default."""
        return self.sheet_print.get(target, DEFAULT_SHEET_PRINT)

    @classmethod
    def empty(cls) -> Self:
        return cls()

    @classmethod
    def setup_commands(
        cls, language: str | None, *, translate: Callable[[str], str] | None = None
    ) -> tuple[Command, ...]:
        """A new workbook starts with its first sheet, ``s1``, called "Sheet1" in its maker's language ("Blatt1",
        UX-87), written as the web names the next one (UX-33: before, the client added it as the person's own first
        step, which her first Ctrl+Z took away again)."""
        from .commands import AddSheet

        # the word and its number, as the web client offers the next free one (`freeSheetName`, "Blatt2")
        word = translate(SHEET) if translate else SHEET
        return (AddSheet(SheetId("s1"), f"{word}1"),)

    def requirements(self) -> Requirements:
        """The fonts the styles ask for by name are what this document needs from the server (E1.9, D1306)."""
        return Requirements(fonts=tuple(FontRequirement(family) for family in self.styles.font_families()))

    def serialize(self) -> dict:
        return {
            "sheets": [sheet.to_data() for sheet in self.sheets.values()],
            "slides": self.slides.to_data(self.slide_ids()),
            "tabs": [tab.to_data() for tab in self.tabs],
            "sheet_ids_used": sorted(self.sheet_ids_used),
            "styles": self.styles.to_data(),
            "palette": self.palette.to_data(),
            **self.font_pins.state(),  # only when it has any (D1042)
            **self.assets_to_data(),  # images, shapes, charts, containers, tables (D1431)
            "objects": self.objects_to_data(),
            "names": self.names.to_data(),
            "descriptions": dict(self.thing_descriptions),
            "pivots": self.pivots.to_data(),
            "random": {"seed": self.random_seed, "draw": self.random_draw},
            "number_formats": self.number_formats.to_data(),
            "print_page": self.print_page.to_data(),
            "sheet_print": sheet_print_to_data(self.sheet_print),
            "language": self.language,
        }

    @classmethod
    def restore(cls, state: dict) -> Self:
        model = cls(styles=StyleBook.from_data(state["styles"]), palette=Palette.from_data(state["palette"]))
        for item in state["sheets"]:
            sheet = Sheet(SheetId(item["id"]), item["name"])
            sheet.cells = {(r, c): content for r, c, content in item["cells"]}
            sheet.row_heights = dict(item["row_heights"])
            sheet.col_widths = dict(item["col_widths"])
            sheet.cell_styles = CellStyles.from_data(item["cell_styles"])  # no upcast before the first release (D308)
            model.sheets[sheet.id] = sheet
            model.open_holder(str(sheet.id))
        model.slides, slide_ids = Slides.from_data(state["slides"])
        for slide_id in slide_ids:
            model.open_holder(slide_id)
        model.tabs = [Tab.from_data(item) for item in state["tabs"]]
        # A snapshot written before CODE-56 does not list the removed sheets; the ones it has are all it knows of.
        model.sheet_ids_used = {*state.get("sheet_ids_used", ()), *model.sheets}
        if sorted(tab.id for tab in model.tabs) != sorted([*model.sheets, *slide_ids]):
            raise ValueError("the tabs must name every sheet and every slide exactly once")
        model.restore_objects(state["objects"], state)
        model.names = Names.from_data(state["names"])
        model.thing_descriptions = dict(state.get("descriptions", {}))  # (schema 15 and earlier: nothing written)
        model.pivots = Pivots.from_data(state.get("pivots", ()))  # (schema 13 and earlier: none)
        model.random_seed, model.random_draw = state["random"]["seed"], state["random"]["draw"]
        model.number_formats = NumberFormatBook.from_data(state["number_formats"])
        # schema 11 and earlier: A4 portrait, every sheet printed the default way, no language (E6.19)
        if "print_page" in state:
            model.print_page = PageSetup.from_data(state["print_page"])
        model.sheet_print = {key: SheetPrintSetup.from_data(item) for key, item in state.get("sheet_print", {}).items()}
        model.language = state.get("language")
        model.font_pins = FontPins.from_state(state)  # none before D1042
        model.calculate_loaded()
        return model

    # -- redaction (D720, D723) -----------------------------------------------------
    @classmethod
    def blank_chart(cls, definition: dict) -> dict:
        """A chart's definition without its titles: what it reads and how stay, so the chart still draws (D720)."""
        spec = ChartSpec.from_data(definition)
        # (none rather than automatic titles, which would bring headers back)
        subplots = tuple(replace(one, axis_titles=dict.fromkeys(one.axis_titles, "")) for one in spec.subplots)
        return replace(spec, title="", subplots=subplots).to_data()

    def blank(self, parts: frozenset[str] | None) -> None:
        """Blank what ``parts`` names, for redacting an import (D723), or everything for ``None``: a sheet id empties
        all its cells, ``<sheet id>!A1:B5`` the cells of that range, an object's id blanks the object. Sheets, their
        names, sizes and styles, names of ranges and charts stay, so later steps
        still find what they refer to. ``ValueError`` for a part the workbook does not have."""
        if parts is None:
            self.thing_descriptions.clear()
            for slide_id in self.slide_ids():
                self.slides.describe(slide_id, "")
            for sheet in self.sheets.values():
                sheet.cells.clear()
            self.blank_objects(None)
            return
        for part in sorted(parts):
            self._blank_part(part)
        self.blank_objects(parts & set(self.objects))

    def _blank_part(self, part: str) -> None:
        self.thing_descriptions.pop(part, None)
        if part in self.sheets:
            self.sheets[SheetId(part)].cells.clear()
        elif part in self.slides:
            self.slides.describe(part, "")
        elif "!" in part:
            sheet_id, text = part.split("!", 1)
            if sheet_id not in self.sheets:
                raise ValueError(f"the workbook has no sheet {sheet_id!r}")
            sheet = self.sheets[SheetId(sheet_id)]
            for position in parse_range_ref(text).cells():
                sheet.cells.pop(position, None)
        elif part not in self.objects:
            raise ValueError(f"the workbook has no sheet, slide, range, chart or object {part!r}")

    def load_state(self, state: dict) -> None:
        """As :meth:`~claudia_core.DocumentModel.load_state`, and the calculator then works for this workbook."""
        super().load_state(state)
        self.calc.model = self

    # -- the object seam -------------------------------------------------------
    def style_in_use(self, style_id: str) -> bool:
        """Does an object, its words, or a style range of any sheet name this style? (Asked by the core style
        commands before they take a style back.)"""
        in_cells = any(sheet.cell_styles.names(style_id) for sheet in self.sheets.values())
        return in_cells or ObjectModel.style_in_use(self, style_id)

    def restyle_users(self, old: str, new: str) -> list[Command]:
        """The commands that put every style range of any sheet, and every object (itself or its words), that has
        the style ``old`` under ``new`` instead, range by range (asked by the deletion of a style, D226)."""
        from .commands import SetCellStyle  # noqa: PLC0415  (commands import this module)

        ranges: list[Command] = [
            SetCellStyle(sheet_id, slot, layer, area, ((area, new),))
            for sheet_id, sheet in self.sheets.items()
            for slot, layer, area in sheet.cell_styles.ranges_named(old)
        ]
        return [*ranges, *ObjectModel.restyle_users(self, old, new)]

    def holders(self) -> list[str]:
        """The sheets and slides objects may sit on, in the order of the tabs."""
        return [tab.id for tab in self.tabs]

    def anchor_from_data(self, data: dict) -> CellAnchor | SlideAnchor:
        """Read a cell anchor or a slide anchor, by its ``kind``; ``ValueError`` if the data is neither."""
        if data.get("kind") == SlideAnchor.kind:
            return SlideAnchor.from_data(data)
        return CellAnchor.from_data(data)

    def may_change_holder(self, obj: VisualObject[CellAnchor | SlideAnchor], new: CellAnchor | SlideAnchor) -> bool:
        """A chart moves from a sheet to a slide and from a slide to a sheet, by a chart step ("Move to Slide", "Move to
        Sheet", D1868); nothing else changes its holder, and nothing moves from one sheet to another or from one slide
        to another, so a slide loses an object only by a step that takes the empty slide along."""
        return obj.body.chart is not None and type(obj.anchor) is not type(new)

    def rehang_object(self, obj: VisualObject[CellAnchor | SlideAnchor], at: int | None = None) -> int:
        """As the core does; the undo of "Move to Sheet" says it in words when the slide has gone since (D1869)."""
        if isinstance(obj.anchor, SlideAnchor) and obj.holder not in self.slides:
            raise Refusal("the slide it was on is gone")
        return super().rehang_object(obj, at)

    def check_anchor(self, anchor: CellAnchor | SlideAnchor, body: ObjectBody) -> None:
        """An object on a sheet hangs at a cell of it, and its size is not bounded (a sheet has no edge to fall off);
        an object on a slide sits at a point of it and stays in its frame, the core's rule for every slide (D1470)."""
        if isinstance(anchor, SlideAnchor):
            if anchor.holder in self.sheets:
                raise ValueError(f"“{self.thing_name(anchor.holder)}” is a sheet: an object on it hangs at a cell")
            check_on_slide(anchor, body)
            return
        if anchor.holder in self.slides:
            raise ValueError(f"“{self.thing_name(anchor.holder)}” is a slide: an object on it sits at a point")
        if not _is_whole(anchor.row) or not _is_whole(anchor.col):
            raise ValueError("row and col must be whole numbers")
        if anchor.row < 0 or anchor.col < 0 or anchor.row >= MAX_ROWS or anchor.col >= MAX_COLS:
            raise ValueError("the object's anchor must be a cell of the sheet")

    def turned_anchor(self, obj: VisualObject[CellAnchor | SlideAnchor], rotation: int) -> CellAnchor | SlideAnchor:
        """On a slide, the nearest place at which the turned outline stays in the frame; on a sheet, where it is."""
        if isinstance(obj.anchor, SlideAnchor):
            return turned_on_slide(cast(VisualObject[SlideAnchor], obj), rotation)
        return obj.anchor

    def room_for_new_object(self, anchor: CellAnchor | SlideAnchor | None) -> int | None:
        """What is left of a slide to the right of a new object (D1332); a sheet sets no limit."""
        return room_on_slide(anchor) if isinstance(anchor, SlideAnchor) else None

    def chart_from_data(self, data: dict) -> ChartSpec:
        """Read a chart definition; ``ValueError`` if the data is not one, or its range does not fit a sheet
        this workbook actually has (:class:`~claudia_computes.ChartSpec` alone cannot know that)."""
        spec = ChartSpec.from_data(data)
        for subplot in spec.subplots:
            self._check_chart_source(subplot.source)
        return spec

    def _check_chart_source(self, source: ChartSource) -> None:
        if source.range is None:
            return  # (a name may be gone, and come back: the chart says so)
        if source.range.sheet not in self.sheets:
            raise ValueError(f"this document does not know the sheet {source.range.sheet!r}")
        if not in_bounds(source.range):
            raise Refusal("a chart's range must be inside the sheet")

    def charts_reading(self, sheet_id: SheetId) -> list[str]:
        """Ids of the chart definitions whose range names ``sheet_id`` (E6.6): what ``RemoveSheet`` refuses
        to orphan, the same way it refuses to orphan a formula elsewhere were there no ``#REF!`` for that.

        ``self.charts`` is typed by the shared :class:`~claudia_core.ObjectModel` as holding the
        app-agnostic :class:`~claudia_core.ChartDefinition`; every value in it is in fact a ``ChartSpec``,
        since :meth:`chart_from_data` is the only thing that ever puts one there."""
        return sorted(
            spec.id
            for spec in map(_chart_spec, self.charts.values())
            if any(one.source.range is not None and one.source.range.sheet == sheet_id for one in spec.subplots)
        )

    # -- tabs and slides (E6.31, D1471) ---------------------------------------------------------------
    def slide_ids(self) -> list[str]:
        """The ids of the slides, in the order of the tabs."""
        return [tab.id for tab in self.tabs if tab.kind == "slide"]

    def tab_index(self, tab_id: str) -> int:
        """Where the sheet or slide ``tab_id`` is among the tabs; ``ValueError`` if it is neither."""
        for index, tab in enumerate(self.tabs):
            if tab.id == tab_id:
                return index
        raise ValueError(f"there is no sheet or slide {tab_id!r}")

    def check_new_tab(self, tab_id: str, index: int | None) -> None:
        """``ValueError`` unless a new sheet or slide may have this id and stand at ``index`` among the tabs
        (``None``: last)."""
        if tab_id in self.sheets or tab_id in self.slides:
            raise ValueError(f"a tab with the id {tab_id!r} exists already")
        if index is not None and not 0 <= index <= len(self.tabs):
            raise ValueError(f"there is no place {index} among {len(self.tabs)} tabs")

    def add_slide(self, slide: Slide, index: int | None) -> None:
        """Put a slide at ``index`` in the tab order, or last when ``index`` is ``None``; ``ValueError`` (and nothing
        changed) if its id is taken or not a slide id, or there is no such place. Its name is checked by the
        command, as a sheet's is."""
        self.slides.check_new(slide.id)
        self.check_new_tab(slide.id, index)
        self.slides.add(slide)
        self.tabs.insert(len(self.tabs) if index is None else index, Tab("slide", slide.id))
        self.open_holder(slide.id)

    def remove_slide(self, slide_id: str) -> tuple[Slide, int]:
        """Take a slide out of the workbook; returns it and the place it had. Refused while it still has objects."""
        index = self.tab_index(slide_id)
        if slide_id not in self.slides:
            raise ValueError(f"{slide_id!r} is not a slide")
        self.close_holder(slide_id)
        del self.tabs[index]
        return self.slides.remove(slide_id), index

    # -- names (D550) ------------------------------------------------------------
    def named_things(self):
        """The objects with names, then the sheets, the slides and the named ranges: one namespace for
        all of them (D550, D552). A table and the result of a ``SQL()`` cell are named ranges."""
        yield from super().named_things()
        for sheet in self.sheets.values():
            yield "sheet", sheet.id, sheet.name
        for slide_id in self.slide_ids():
            yield "slide", slide_id, self.slides[slide_id].name
        for named in self.names.sorted():
            yield "range", named.id, named.name

    def name_with_id(self, thing_id: str) -> NamedRange | None:
        """The named range whose id is ``thing_id``, or ``None``."""
        return next((named for named in self.names if named.id == thing_id), None)

    def thing_name(self, thing_id: str) -> str:
        """The name of a sheet, a slide, a named range or an object; ``ValueError`` if there is none of them."""
        named = self.name_with_id(thing_id)
        if named is not None:
            return named.name
        if thing_id in self.sheets:
            return self.sheets[SheetId(thing_id)].name
        if thing_id in self.slides:
            return self.slides[thing_id].name
        return super().thing_name(thing_id)

    def _describes(self, thing_id: str) -> bool:
        """Is this a sheet or a named range, the things whose descriptions this model keeps?"""
        return thing_id in self.sheets or self.name_with_id(thing_id) is not None

    def thing_description(self, thing_id: str) -> str:
        """What is written about a sheet, a slide, a named range or an object, ``""`` if nothing."""
        if thing_id in self.slides:
            return self.slides[thing_id].description
        if self._describes(thing_id):
            return self.thing_descriptions.get(thing_id, "")
        return super().thing_description(thing_id)

    def set_thing_description(self, thing_id: str, description: str) -> str:
        """Write something about a sheet, a slide or a named range (``""``: nothing); returns what was
        written before. An object is described by :class:`~claudia_core.DescribeObject`."""
        if thing_id in self.slides:
            return self.slides.describe(thing_id, description)
        if not self._describes(thing_id):
            return super().set_thing_description(thing_id, description)
        old = self.thing_descriptions.get(thing_id, "")
        if description:
            self.thing_descriptions[thing_id] = description
        else:
            self.thing_descriptions.pop(thing_id, None)
        return old

    def rename_command(self, thing_id: str, name: str):
        """The command that gives the thing this (checked) name: a named range is renamed in the list of names, which
        also rewrites the formulas that use it, so it is not a :class:`~claudia_core.RenameThing`."""
        named = self.name_with_id(thing_id)
        if named is None:
            return super().rename_command(thing_id, name)
        from .name_commands import RenameName

        return RenameName(named.scope, named.name, name)

    def rename_thing(self, ctx, thing_id: str, name: str):
        """As :meth:`~claudia_core.ObjectModel.rename_thing`, and the clients hear when a tab has another name. A
        sheet's name is written in the formulas that read it (``Sheet1!A1``), so they are written again with it, and
        undo gets them back as they were typed."""
        from .commands import SetCells
        from .events import TabsChanged

        if thing_id in self.slides:
            old = self.set_thing_name(thing_id, name)
            ctx.emit(TabsChanged())
            return old, ()
        if thing_id not in self.sheets:
            return super().rename_thing(ctx, thing_id, name)
        old, restores = self.rename_sheet(SheetId(thing_id), name)
        ctx.emit(TabsChanged())
        return old, tuple(
            SetCells(sheet, tuple(sorted(items, key=lambda t: t[:2]))) for sheet, items in restores.items()
        )

    def rename_sheet(self, sheet_id: SheetId, name: str) -> tuple[str, dict[SheetId, Cells]]:
        """Call a sheet ``name`` (already checked); returns the name it had and, by sheet, the formulas that read the
        sheet as they were typed. (A formula that names a sheet there is none of is ``=#REF!`` from the moment it is
        typed, so none waits for a sheet of this name.)"""
        sheet = self.sheet(sheet_id)
        if not name:
            raise Refusal("a sheet needs a name")
        calc = self.calc
        old = sheet.name
        readers = sorted(calc.referring.get(sheet_id, ()))
        sheet.name = name
        self._ids = None
        restores: dict[SheetId, Cells] = defaultdict(list)
        for key in readers:
            home, row, col = key
            before = calc.formulas[key]
            formula = reprinted(before.formula, self.sheet_name_of)
            if formula == before.formula:
                continue
            self.sheets[home].cells[(row, col)] = {"t": "formula", "v": formula.source}
            restores[home].append((row, col, {"t": "formula", "v": before.source}))
            calc.define(key, calc.compile_formula(home, formula, (row, col)), forced=True)
        calc.everything = True
        return old, restores

    def set_thing_name(self, thing_id: str, name: str) -> str:
        """Name a slide or an object; returns the name it had. (A sheet is renamed by
        :meth:`rename_thing`, a named range by its own command.)"""
        if self.name_with_id(thing_id) is not None:
            raise Refusal("A named range is renamed in the list of names, which also changes the formulas that use it")
        if thing_id in self.slides:
            if not name:
                raise Refusal("a slide needs a name")
            return self.slides.rename(thing_id, name)
        return super().set_thing_name(thing_id, name)

    def chart_figure(self, chart_id: str, reader: Reader = Reader()) -> dict:  # noqa: B008 (frozen)
        """The Plotly figure (``{"data": [...], "layout": {...}}``) a chart draws right now, read live off its
        sheet (E6.6), for ``reader``."""
        return self.chart_drawing(chart_id, reader).figure

    def chart_drawing(self, chart_id: str, reader: Reader = Reader()) -> Drawing:  # noqa: B008 (frozen)
        """A chart drawn right now, with what there is to say of it; ``KeyError`` if ``chart_id`` names no chart this
        workbook knows. How the cells are read is the reader's (:mod:`~claudia_computes.chart_reader`)."""
        return self._drawing(_chart_spec(self.charts[chart_id]), reader)

    def draft_drawing(self, definition: dict, reader: Reader = Reader()) -> Drawing:  # noqa: B008 (frozen)
        """A chart definition without an id and format that is not in the document, drawn (D1863): the same
        :meth:`chart_drawing` gives of it once it is inserted. Refuses what :meth:`chart_from_data` refuses."""
        return self._drawing(self.chart_from_data({**definition, "id": "draft", "format": CHART_FORMAT}), reader)

    def _drawing(self, spec: ChartSpec, reader: Reader) -> Drawing:
        return drawing_of(spec, [self.chart_columns(one.source, reader.symbols) for one in spec.subplots], reader)

    def chart_columns(self, source: ChartSource, symbols: Symbols = ENGLISH) -> Columns | Problem:
        """The columns of a source, or why it has none right now (an empty chart that says so, not an error)."""
        window = self._chart_window(source)
        if isinstance(window, Problem):
            return window
        cells = window.row0, window.col0, window.row1, window.col1
        dates = self._dates_in(window.sheet, cells, symbols)
        return chart_reader.read(replace(window, date_at=dates, name_at=self._name_cell_in(window.sheet)))

    def style_named_at(self, sheet_id: str, row: int, col: int) -> StyleDef | None:
        """The style a cell's text is the name of, which its menu offers to apply (D1927): names compared as style names
        are (case and extra spaces do not count), not a built-in or a hidden style, nor one no slot of a cell takes (a
        shape's outline style; a box style fits a cell's box, D305, D316), nor one the cell's box has already. ``None``
        for any other cell. :meth:`slots_taking` says where it goes."""
        content = self.sheet(cast(SheetId, sheet_id)).view((row, col))
        text = content.get("v") if content is not None and content.get("t") == "text" else None
        if not isinstance(text, str) or not text.strip():
            return None
        wanted = " ".join(text.split()).casefold()
        found = next((style for style in self.styles if style.name.casefold() == wanted), None)
        if found is None or found.origin == "builtin" or found.hidden or not self.slots_taking(found):
            return None
        has = self.sheet(cast(SheetId, sheet_id)).cell_styles.style_at(row, col, "box")[0]
        return None if has == found.id else found

    @staticmethod
    def slots_taking(style: StyleDef) -> tuple[str, ...]:
        """The slots of a cell a style can be put into: both for a paragraph style, the box for a box style (D316)."""
        return tuple(slot.name for slot in SLOTS.slots_of("cell") if fits(style.kind, slot))

    def _name_cell_in(self, sheet: Sheet) -> Callable[[int, int], NameCell | None]:
        """What says what a cell of ``sheet`` is as the name cell of a series (D1878, D1879): the style of its box
        unless that is a built-in one, and the background it shows at full strength, palette colours resolved."""
        palette = self.palette.colours()

        def name_at(row: int, col: int) -> NameCell | None:
            style_id = sheet.cell_styles.style_at(row, col, "box")[0]
            if style_id not in self.styles or self.styles.get(style_id).origin == "builtin":
                return None
            css = self.styles.computed(style_id)
            return NameCell(style_id, shown_colour(css.get("background-color"), palette, css.get("color")))

        return name_at

    def _chart_window(self, source: ChartSource) -> chart_reader.Window | Problem:
        """The cells a source is right now; the header row of a name is the name's."""
        rows = source.series_in == "rows"
        if source.gone:
            return Problem(N_("The cells of this chart were deleted"), blocks=True)
        if source.range is not None:
            sheet = self.sheet(cast(SheetId, source.range.sheet))  # a chart's range always names its sheet (charts.py)
            first, last = source.range.first, source.range.last
            return chart_reader.Window(sheet, first.row, first.col, last.row, last.col, source.header_row, rows)
        named = self.name_with_id(source.named)
        if named is None:
            return Problem(N_("The table or query result of this chart is gone"), blocks=True)
        region = self.region_of(named)
        if region is None:
            return Problem(N_("“{table}” has no result"), {"table": named.name}, blocks=True)
        sheet_id, row0, col0, row1, col1 = region
        cells = (self.sheets[sheet_id], row0, col0, row1, col1)
        if named.anchor is not None:
            window = chart_reader.Window(*cells, True, rows, "position" if rows else "name", name=named.name)
            pivot = self.pivots.result(named.name) if named.scope is None else None
            return window if pivot is None else _of_pivot(window, pivot)
        if rows or not named.header:
            return chart_reader.Window(*cells, named.header, rows)
        return chart_reader.Window(*cells, True, rows, "id", named.columns)

    def _code_of_style(self, style: str) -> str | None:
        """The code of the number format a cell whose words have this style has, ``None`` for none."""
        format_id = self.styles.number_format(style)
        return (
            None
            if format_id is None or format_id not in self.number_formats
            else self.number_formats.get(format_id).code
        )

    def _dates_in(
        self, sheet: Sheet, cells: tuple[int, int, int, int], symbols: Symbols
    ) -> Callable[[int, int, float], str | None] | None:
        """What says how a number of these cells reads as a date (``Window.date_at`` of the reader): the number format
        of many cells, asking only for the style ranges that meet them."""
        styles, style_at = sheet.cell_styles.styles_in(cells, "words")
        codes = {style: code for style in styles if (code := self._code_of_style(style)) and kind_of(code) == "date"}
        if not codes:
            return None

        def date_at(row: int, col: int, value: float) -> str | None:
            code = codes.get(style_at(row, col))
            return None if code is None else render(value, code, symbols)

        return date_at

    def calculate_loaded(self) -> None:
        """Fill the values from the contents: constants as they are, formulas calculated. For a model whose contents
        were put in place directly, as ``restore`` and the importers do (CODE-106: they called it by a private name)."""
        self.calc.reset()
        self._ids = None
        for sheet in self.sheets.values():
            sheet.grid = {
                position: value_of(content) for position, content in sheet.cells.items() if content["t"] != "formula"
            }
        for sheet in self.sheets.values():  # (constants first: a table's header is read while its formulas compile)
            for position, content in sheet.cells.items():
                if content["t"] == "formula":
                    key = (sheet.id, *position)
                    self.calc.define(key, self.calc.compile(sheet.id, content["v"], position), forced=False)
            sheet.refit()
            sheet.bump_all()
        self.calc.recalculate_all()

    def settle(self, ctx) -> None:
        self.calc.settle(ctx)

    def trace(
        self, sheet_id: SheetId, row: int, col: int, *, reach: str = "group", window: Window | None = None
    ) -> Trace:
        """The cells that take part in a calculation with this cell, each with its part (input, calc or output): see
        ``claudia_computes.trace``. ``reach`` is ``"group"`` or ``"chain"``; ``window`` cuts the cells listed to what
        a client shows (first row, first column, last row, last column)."""
        return follow_computation(self, sheet_id, row, col, reach=reach, window=window)

    def outcome_table(self, sheet_id: SheetId, row: int, col: int, *, combine: str = "all") -> OutcomeTable | None:
        """Every outcome of a cell that depends on alternatives, with the alternatives that make them (``combine``:
        ``"all"`` combinations, or ``"pair"``: the first alternatives together, the second ones, ...); ``None`` for a
        cell that depends on none. A ``ValueError`` when pairing inputs that have different numbers of alternatives."""
        self.sheet(sheet_id)
        return self.calc.outcomes.table((sheet_id, row, col), combine)

    # -- names (formulas name sheets, the model knows them by id)
    def sheet_id_of(self, name: str) -> SheetId | None:
        """The id of the sheet called ``name`` (case-insensitive), or ``None`` if no sheet has that name."""
        if self._ids is None:
            self._ids = {sheet.name.casefold(): sheet.id for sheet in self.sheets.values()}
        return self._ids.get(name.casefold())

    def sheet_name_of(self, sheet_id: SheetId) -> str | None:
        """The name of sheet ``sheet_id``, or ``None`` if there is no such sheet."""
        sheet = self.sheets.get(sheet_id)
        return None if sheet is None else sheet.name

    # -- names (E6.5) ------------------------------------------------------------
    def header_texts(self, region: Rect) -> list[str]:
        """The text of the header cell of each column of ``region`` (its first row), as typed: a formula in a header
        shows what it showed when last calculated."""
        sheet_id, row0, col0, _, col1 = region
        sheet = self.sheets.get(sheet_id)
        if sheet is None:
            return []
        texts = []
        for col in range(col0, col1 + 1):
            content = sheet.cells.get((row0, col))
            if content is None:
                texts.append("")
            else:
                texts.append(format_value(sheet.grid.get((row0, col)) if content["t"] == "formula" else content["v"]))
        return texts

    def check_name(self, named: NamedRange, *, shared: bool = True) -> None:
        """``ValueError`` unless ``named`` is a name this workbook can hold: a good word, on sheets it has, and nobody
        else's: no sheet, object or slide has that name (D552; with ``shared`` false, as an old log has
        it, that is not looked at). The names of two ranges are told apart by their scope, as ever."""
        problem = name_problem(named.name)
        if problem is not None:
            raise problem
        holder = self.name_with_id(named.id)
        if holder is not None and holder.key != named.key:
            raise ValueError(f"the id {named.id!r} is used by another name")
        if shared:
            self.check_name_free(named.id, named.name, ignoring=("range",))
        if named.scope is not None and named.scope not in self.sheets:
            raise ValueError(f"this document does not know the sheet {named.scope!r}")
        if named.sheet not in self.sheets:
            raise ValueError(f"this document does not know the sheet {named.sheet!r}")
        area = named.range
        if area is not None and (
            min(area.first.row, area.first.col) < 0
            or area.last.row >= MAX_ROWS
            or area.last.col >= MAX_COLS
            or area.last.row < area.first.row
            or area.last.col < area.first.col
        ):
            raise Refusal("the cells of a name must be inside the sheet")
        if area is not None and named.header and area.last.row == area.first.row and area.last.col < area.first.col:
            raise Refusal("a table needs a header row")

    def region_of(self, named: NamedRange) -> Rect | None:
        """The cells a name is on right now (its header row included), or ``None`` for a result that has none: the
        formula that fills it gave no table (it failed, or is gone)."""
        if named.anchor is not None:
            return self.calc.spills.get(named.anchor)
        area = named.range
        assert area is not None and area.sheet is not None
        return area.sheet, area.first.row, area.first.col, area.last.row, area.last.col

    def columns_of(self, named: NamedRange, sample: int = 2_000) -> list[tuple[str, str]]:
        """The columns of a table as ``(name, type)``, the names as a query sees them (``Column<n>`` for a blank
        header, letters for a range without a header) and the type (``int``, ``real``, ``text`` or ``mixed``) read
        off the first ``sample`` rows."""
        region = self.region_of(named)
        if region is None:
            return []
        sheet_id, row0, col0, row1, col1 = region
        sheet = self.sheets[sheet_id]
        header = named.header or named.anchor is not None
        if header:
            names = column_names([format_value(sheet.grid.get((row0, c))) for c in range(col0, col1 + 1)])
        else:
            names = [column_name(c) for c in range(col0, col1 + 1)]
        top = row0 + 1 if header else row0
        last = min(row1, top + sample - 1)
        return [
            (text, column_type([sheet.grid.get((r, col0 + offset)) for r in range(top, last + 1)]))
            for offset, text in enumerate(names)
        ]

    def query(self, text: str, home: SheetId, parameters: Sequence[object] = ()) -> Table:
        """The result of the query ``text`` as a ``SQL()`` formula on ``home`` would give it, without putting it in a
        cell: what an editor previews. Raises ``FormulaError`` (``#SQL!``) for a query that is refused or fails."""
        scope = self.calc.scope_for(home)
        return run_query(text, parameters, scope.table_data)

    def put_pivot(self, name: str, entry: PivotEntry | None) -> PivotEntry | None:
        """Set (or, with ``None``, take out) the pivot called ``name``; returns what it was, to put back. The cells
        that show it are calculated again."""
        before = self.pivots.get(name)
        self.pivots.put(name, entry)
        self.calc.refresh_pivot(name)
        return before

    def pivots_on(self, sheet_id: SheetId) -> list[PivotEntry]:
        """The pivots shown on the sheet ``sheet_id``: those whose name (the cells they fill) is on it."""
        return [
            entry
            for entry in self.pivots
            if (named := self.names.get(key_of(None, entry.name))) is not None and named.sheet == sheet_id
        ]

    def put_names(self, entries: Sequence[tuple[NameKey, NamedRange | None]]) -> NameRestores:
        """Set (or, with ``None``, take out) names; returns what each key held before, to put back. Formulas that use
        any of them are compiled again."""
        before: NameRestores = []
        texts: set[str] = set()
        for key, named in entries:
            before.append((key, self.names.get(key)))
            self.names.put(named, key)
            texts.add(key[1])
        self.calc.rebind(texts)
        return before

    def grow_names(self, sheet_id: SheetId, positions: list[Position]) -> NameRestores:
        """Tables that grow with their last row take in the rows typed right below them (``positions`` are cells that
        now hold something). Returns the tables as they were, for those that grew."""
        grown: NameRestores = []
        for named in list(self.names):
            area = named.range
            if not named.grows or area is None or area.sheet != sheet_id:
                continue
            last = area.last.row
            for row in sorted({r for r, c in positions if area.first.col <= c <= area.last.col and r > last}):
                if row != last + 1 or row >= MAX_ROWS:
                    break
                last = row
            if last != area.last.row:
                grown.append((named.key, named))
                self.names.put(named.with_range(RangeRef(area.first, area.last.with_row(last))))
        if grown:
            self.calc.rebind({key[1] for key, _ in grown})
        return grown

    def header_edited(self, sheet_id: SheetId, positions: list[Position]) -> None:
        """Header cells of tables were written: the formulas that name their columns are compiled again."""
        texts: set[str] = set()
        for named in self.names:
            area = named.range
            if not named.header or area is None or area.sheet != sheet_id:
                continue
            row = area.first.row
            if any(r == row and area.first.col <= c <= area.last.col for r, c in positions):
                texts.add(named.key[1])
        if texts:
            self.calc.rebind(texts)

    def rename_name(self, scope: SheetId | None, old: str, new: str, *, shared: bool = True) -> dict[SheetId, Cells]:
        """Call the name ``old`` by ``new``; the formulas that use it are rewritten (``ValueError`` when there is no
        such name, ``new`` is not a good one or a sheet or an object has it, unless ``shared`` is false).
        Returns those formulas as they were typed, by sheet, for an undo."""
        named = self.names.get(key_of(scope, old))
        if named is None:
            raise Refusal("there is no name “{old}”", old=old)
        problem = name_problem(new)
        if problem is not None:
            raise problem
        target = key_of(scope, new)
        if target != named.key and self.names.get(target) is not None:
            raise Refusal("{name} is already a name", name=new)
        if shared and new.casefold() != old.casefold():
            self.check_name_free(named.id, new, ignoring=("range",))
        calc = self.calc
        plan = []
        for key in calc.users_of(old):
            compiled = calc.formulas[key]
            resolved = self.names.resolve(key[0], old)
            if resolved is None or resolved.key != named.key:
                continue  # (it means another name of the same text: a sheet's own, or the workbook's)
            formula = renamed_name(compiled.formula, old, new, self.sheet_name_of)
            if formula is not compiled.formula:
                plan.append((key, formula, compiled))
        self.names.put(None, named.key)
        self.names.put(replace(named, name=new))
        restores: dict[SheetId, Cells] = defaultdict(list)
        for key, formula, compiled in plan:
            home, row, col = key
            self.sheets[home].cells[(row, col)] = {"t": "formula", "v": formula.source}
            restores[home].append((row, col, {"t": "formula", "v": compiled.source}))
            calc.define(key, calc.compile_formula(home, formula, (row, col)))
        calc.rebind({old, new})
        if scope is None:  # (a pivot over the table keeps reading it; the undo is the same rename the other way)
            for entry in list(self.pivots):
                if entry.definition.source.casefold() == old.casefold():
                    source = replace(entry.definition, source=new)
                    self.pivots.put(entry.name, replace(entry, definition=source))
                    calc.refresh_pivot(entry.name)
        return restores

    def _adjust_names(self, edit: StructuralEdit, remap) -> NameRestores:
        """Move the names with a structural edit: ranges as references do, results with the cell of their formula.
        A name whose cells are all gone goes. Returns the names as they were, for those that changed."""
        changed: NameRestores = []
        for named in list(self.names):
            if named.anchor is not None:
                sheet_id, row, col = named.anchor
                if sheet_id != edit.sheet:
                    continue
                target = remap((row, col))
                moved = None if target is None else replace(named, anchor=(sheet_id, *target))
            else:
                assert named.range is not None
                moved = self._moved_range(named, edit)
                if moved is named:
                    continue
            changed.append((named.key, named))
            self.names.put(moved, named.key)
        if changed:
            self.calc.rebind({key[1] for key, _ in changed})
        return changed

    @staticmethod
    def _moved_range(named: NamedRange, edit: StructuralEdit) -> NamedRange | None:
        area = named.range
        assert area is not None and area.sheet is not None
        new = area.adjusted(edit, area.sheet)
        if new is None or new.first.row >= MAX_ROWS or new.first.col >= MAX_COLS:
            return None
        if new == area:
            return named
        last = new.last
        if last.row >= MAX_ROWS or last.col >= MAX_COLS:
            last = CellRef(min(last.row, MAX_ROWS - 1), min(last.col, MAX_COLS - 1), last.sheet)
        return named.moved(RangeRef(new.first, last), edit)

    # -- reading ---------------------------------------------------------------
    def sheet(self, sheet_id: SheetId) -> Sheet:
        """The sheet ``sheet_id``; raises :class:`ValueError` if there is none."""
        try:
            return self.sheets[sheet_id]
        except KeyError:
            raise ValueError(f"unknown sheet {sheet_id!r}") from None

    def get(self, sheet_id: SheetId, row: int, col: int) -> Content:
        """What a cell holds (its content as typed, ``None`` for an empty one); see :meth:`value` for what it shows."""
        return self.sheet(sheet_id).cells.get((row, col))

    def value(self, sheet_id: SheetId, row: int, col: int) -> Value:
        """The value a cell shows (``None`` for an empty one)."""
        return self.sheet(sheet_id).grid.get((row, col))

    def extents_meet(self, space: str, mine: tuple, theirs: tuple) -> bool:
        """Blocks of cells and lines put in, as the workbook compares them; the kernel's spaces as the kernel does."""
        from .footprints import workbook_extents_meet  # the footprints are built on the model's names

        found = workbook_extents_meet(space, mine, theirs)
        return super().extents_meet(space, mine, theirs) if found is None else found

    def within(self, spot: Spot) -> tuple[Spot, ...]:
        """What a part of the workbook lies in now (:mod:`claudia_core.footprint`): cells and lines in their sheet, an
        object in what holds it and, pinned to a cell, in that cell, a name in the cells it names; tables as the
        kernel's object model says."""
        from .footprints import cells, name_parts

        if spot.space in ("cells", "lines"):
            return (Spot("thing", spot.id),)
        if spot.space == "name":
            found = self.names.get(name_parts(spot))
            region = None if found is None else self.region_of(found)
            return () if region is None else (cells(region[0], "", region[1:]),)
        holders = self.objects_within(spot)
        obj = self.objects.get(spot.id) if spot.space == "thing" else None
        if obj is not None and isinstance(obj.anchor, CellAnchor):
            return (*holders, cells(obj.anchor.sheet, "", (obj.anchor.row, obj.anchor.col) * 2))
        return holders or super().within(spot)

    def region_from_data(self, data: dict) -> Region:
        from .region import CellRegion, ObjectSet

        if data.get("kind") == ObjectSet.kind:
            return ObjectSet.from_data(data)
        return CellRegion.from_data(data)

    # -- changing --------------------------------------------------------------
    def store(self, sheet: Sheet, row: int, col: int, content: Content) -> Content:
        """Put ``content`` into a cell (``None``: empty it). Returns what is stored: a formula is stored in its
        canonical text, so that a document means the same however it is rebuilt."""
        position = (row, col)
        key = (sheet.id, row, col)
        calc = self.calc
        was_filled = position in sheet.cells
        if content is not None and content["t"] == "formula":
            compiled = calc.compile(sheet.id, content["v"], position)
            stored = content if compiled.source == content["v"] else {"t": "formula", "v": compiled.source}
            sheet.cells[position] = stored
            calc.define(key, compiled)
            if not was_filled:
                sheet._note_filled(position)  # noqa: SLF001 (the index is Sheet's own; store() is its one writer)
            return stored
        if key in calc.formulas:
            calc.remove(key)
        if content is None:
            sheet.cells.pop(position, None)
            if was_filled:
                sheet._note_emptied(position)  # noqa: SLF001
        else:
            sheet.cells[position] = content
            if not was_filled:
                sheet._note_filled(position)  # noqa: SLF001
        if sheet.set_value(position, value_of(content)):
            calc.touch(key)
        return content

    def check_writable(self, sheet: Sheet, positions) -> None:
        """``ValueError`` if one of the cells shows a part of a query result: it is not to be written, the query is."""
        for row, col in positions:
            owner = sheet.spilled.get((row, col))
            if owner is not None:
                raise Refusal(
                    "{cell} shows the result of the formula in {owner} (SQL(), SORT() ...): change that formula, not "
                    "its result",
                    cell=f"{column_name(col)}{row + 1}",
                    owner=f"{column_name(owner[2])}{owner[1] + 1}",
                )

    def add_sheet(self, sheet: Sheet, index: int | None) -> None:
        """Put a sheet at ``index`` in the tab order, or last when ``index`` is ``None``; ``ValueError`` (and nothing
        changed) if its id is taken by another tab or there is no such place."""
        self.check_new_tab(sheet.id, index)
        self.tabs.insert(len(self.tabs) if index is None else index, Tab("sheet", sheet.id))
        self.sheets[sheet.id] = sheet
        self.sheet_ids_used.add(str(sheet.id))
        self.sheets = {SheetId(tab.id): self.sheets[SheetId(tab.id)] for tab in self.tabs if tab.kind == "sheet"}
        self._ids = None
        self.open_holder(str(sheet.id))

    def restructure(self, edit: StructuralEdit) -> Restructured:
        """Insert or delete rows or columns: cells move, formulas follow them and keep pointing at what they pointed
        at, and the edited axis' sizes (``Sheet.row_heights`` or ``col_widths``) and the sheet's style ranges move
        with their lines.

        Names move too, and one whose cells are all gone goes; so do the cells and the channels of the charts (D1874).
        Returns what an undo needs to put back exactly (deleting what a formula pointed at, a line's size or its style
        cannot be undone by a reference)."""
        sheet = self.sheet(edit.sheet)
        limit = MAX_ROWS if edit.axis == "row" else MAX_COLS
        if edit.at >= limit or (not edit.insert and edit.at + edit.count > limit):
            raise Refusal("structural edit is outside the sheet")
        index = 0 if edit.axis == "row" else 1

        def remap(position: Position) -> Position | None:
            new = edit.map_index(position[index])
            if new is None:
                return None
            return (new, position[1]) if index == 0 else (position[0], new)

        moved: dict[Position, dict] = {}
        destroyed: Cells = []
        for position, content in sheet.cells.items():
            target = remap(position)
            if target is None:
                destroyed.append((position[0], position[1], content))
            else:
                moved[target] = content
        if any(r >= MAX_ROWS or c >= MAX_COLS for r, c in moved):
            raise Refusal("structural edit would push cells off the sheet")

        plan = self._plan_restructure(edit, remap)
        # nothing can fail from here on: change the state
        calc = self.calc
        calc.clear_spills(edit.sheet)  # (results are put back where they now belong when everything is calculated)
        for key in [k for k in calc.by_sheet.get(edit.sheet, ()) if remap((k[1], k[2])) is None]:
            calc.remove(key)
        for old_key, _, _, _ in plan:
            calc.remove(old_key)
        sheet.cells = moved
        sheet.grid = {
            target: value for position, value in sheet.grid.items() if (target := remap(position)) is not None
        }
        old_sizes = sheet.sizes(edit.axis)
        destroyed_sizes = tuple(sorted((i, s) for i, s in old_sizes.items() if edit.map_index(i) is None))
        remapped_sizes = {new: s for i, s in old_sizes.items() if (new := edit.map_index(i)) is not None}
        if edit.axis == "row":
            sheet.row_heights = remapped_sizes
        else:
            sheet.col_widths = remapped_sizes
        cut_styles = sheet.cell_styles.restructure(edit)
        sheet.refit()
        sheet.bump_all()
        restores = self._redefine(edit, plan)
        renames = self._adjust_names(edit, remap)
        charts = self._adjust_charts(edit, renames)
        calc.everything = True
        return Restructured(destroyed, restores, destroyed_sizes, cut_styles, renames, charts)

    def _adjust_charts(self, edit: StructuralEdit, names: NameRestores) -> list[ChartSpec]:
        """Move what the charts read with a structural edit (``names`` are those that moved, as they were). Returns the
        charts that changed, as they were."""
        changed = []
        for before in [_chart_spec(chart) for chart in self.charts.values()]:
            after = moved(before, edit)
            for _, named in names:
                if named is not None and named.range is not None:
                    now = self.name_with_id(named.id)
                    after = moved_in(after, named.id, edit, named.range, None if now is None else now.range)
            if after != before:
                self.charts.put(after)
                changed.append(before)
        return changed

    def _plan_restructure(self, edit: StructuralEdit, remap) -> list:
        """The formulas a structural edit touches: (old key, new key, formula after the edit, compiled before)."""
        calc = self.calc
        plan = []
        for key in set(calc.by_sheet.get(edit.sheet, ())) | calc.referring.get(edit.sheet, set()):
            home, row, col = key
            old = calc.formulas[key]
            formula = adjusted(old.formula, edit, home, self.sheet_name_of)
            target_key = key
            if home == edit.sheet:
                target = remap((row, col))
                if target is None:
                    continue  # (the formula goes with its cell)
                target_key = (home, *target)
            plan.append((key, target_key, formula, old))
        return plan

    def _redefine(self, edit: StructuralEdit, plan: list) -> dict[SheetId, Cells]:
        """Put the formulas of a plan back in the calculator at their new places; returns the texts an undo restores."""
        calc = self.calc
        restores: dict[SheetId, Cells] = defaultdict(list)
        for old_key, new_key, formula, old in plan:
            rewritten = formula is not old.formula
            if rewritten:
                compiled = calc.compile_formula(old_key[0], formula, (new_key[1], new_key[2]))
                content = {"t": "formula", "v": formula.source}
                self.sheets[new_key[0]].cells[(new_key[1], new_key[2])] = content
                if not edit.insert or ("#REF!" in formula.source and "#REF!" not in old.source):
                    restores[old_key[0]].append((old_key[1], old_key[2], {"t": "formula", "v": old.source}))
            else:
                compiled = old
            calc.define(new_key, compiled, forced=rewritten)
        return restores

    def drop_sheet(self, sheet_id: SheetId) -> tuple[dict[SheetId, Cells], NameRestores]:
        """Remove a sheet. Formulas elsewhere that pointed into it break (``#REF!``) and the names on it go; returns,
        for every sheet, those formulas as they were, and the names as they were, which an undo puts back."""
        self.sheet(sheet_id)
        calc = self.calc
        plan = []
        for key in calc.referring.get(sheet_id, ()):
            if key[0] == sheet_id:
                continue
            old = calc.formulas[key]
            formula = without_sheet(old.formula, sheet_id, self.sheet_name_of)
            if formula is not old.formula:
                plan.append((key, formula, old))
        for key in list(calc.by_sheet.get(sheet_id, ())):
            calc.remove(key)
        self.sheets = {s.id: s for s in self.sheets.values() if s.id != sheet_id}
        del self.tabs[self.tab_index(sheet_id)]
        self._ids = None
        restores: dict[SheetId, Cells] = defaultdict(list)
        for key, formula, old in plan:
            content = {"t": "formula", "v": formula.source}
            self.sheets[key[0]].cells[(key[1], key[2])] = content
            restores[key[0]].append((key[1], key[2], {"t": "formula", "v": old.source}))
            calc.define(key, calc.compile_formula(key[0], formula, (key[1], key[2])))
        gone = [(named.key, None) for named in self.names if sheet_id in (named.scope, named.sheet)]
        names = self.put_names(gone)
        calc.everything = True
        return restores, names


def _of_pivot(window: chart_reader.Window, pivot: PivotResult) -> chart_reader.Window:
    """The cells of a pivot table a chart reads: its last header row is the one that names its columns, and its totals
    are not data (its total column can be chosen)."""
    row0, row1, col1 = window.row0 + max(pivot.header_rows - 1, 0), window.row1, window.col1
    body = pivot.roles[pivot.header_rows] if pivot.height > pivot.header_rows else ()
    rows_total = int(pivot.total_row and row1 - row0 > 1)
    columns_total = sum(role is PivotRole.TOTAL for role in body[1:]) if body[:1] == (PivotRole.LABEL,) else 0
    if window.rows:  # (here the total columns are lines of the values, and the total row a column)
        return replace(window, row0=row0, col1=col1 - columns_total, totals=rows_total)
    return replace(window, row0=row0, row1=row1 - rows_total, totals=columns_total)


def _chart_spec(definition: object) -> ChartSpec:
    """A stored chart definition as the :class:`~claudia_computes.ChartSpec` it always is here: the shared
    object model types ``charts`` as the app-agnostic definition, and :meth:`~WorkbookModel.chart_from_data`
    is the only thing that puts one there."""
    return cast(ChartSpec, definition)
