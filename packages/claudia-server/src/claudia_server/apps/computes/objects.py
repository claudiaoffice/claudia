"""Where a workbook's objects go: a cell of a sheet or a point of a slide (E10.16, D1473).

An object is a shared ``ObjectBody`` plus a ``CellAnchor`` (E10.16): the body — kind, size, style, text, shape, image,
rotation, snap — travels the wire identically in all three apps, and only ``anchor`` differs, as ``{"kind": "cell",
"holder": <sheet>, "row": r, "col": c}``. An image is anchored to a cell and neither the anchor nor the size ever
changes because of ``structure`` or ``resize_lines`` — only ``move_object`` (dragging it to another cell) moves it,
and ``resize_object`` resizes it (E6.17)."""

from __future__ import annotations

from claudia_computes import (
    CellAnchor,
    SheetId,
    WorkbookModel,
    chart_steps,
)
from claudia_computes.names import PURPOSES, key_of  # noqa: F401
from claudia_core.slides import SlideAnchor
from claudia_creates import ShapeLibrary

from ...containers import add_container_methods
from ...i18n import msg
from ...object_methods import Placement, add_object_methods
from ...protocol import Effect, MethodTable, RequestError
from ...shape_methods import add_shape_methods
from ...wire import current_revision, done
from .workbook import workbook_of


def _placed(
    workbook: WorkbookModel,
    held: CellAnchor | SlideAnchor | None,
    *,
    sheet: str | None = None,
    row: int | None = None,
    col: int | None = None,
    slide: str | None = None,
    x: int | None = None,
    y: int | None = None,
) -> dict:
    """Where an object of a workbook is: a cell of a sheet (`row`, `col`), or a point of a slide (`x`, `y`, the words
    creates uses, D1473). A new one names its sheet or its slide; a moved one stays on its own tab."""
    if held is not None:
        return (
            _at_point(held.holder, x, y, row, col)
            if isinstance(held, SlideAnchor)
            else _at_cell(held.holder, row, col, x, y)
        )
    if (sheet is None) == (slide is None):
        raise RequestError("bad_request", msg("name the sheet or the slide the object goes on"))
    if slide is not None:
        if slide not in workbook.slides:
            raise RequestError("command_error", msg("unknown slide {slide!r}", slide=slide))
        return _at_point(slide, x, y, row, col)
    if sheet not in workbook.sheets:
        raise RequestError("command_error", msg("unknown sheet {sheet!r}", sheet=sheet))
    return _at_cell(str(sheet), row, col, x, y)


def _at_point(slide: str, x: int | None, y: int | None, row: int | None, col: int | None) -> dict:
    if x is None or y is None or row is not None or col is not None:
        raise RequestError("bad_request", msg("an object on a slide is placed with x and y"))
    return SlideAnchor(slide, x, y).to_data()


def _at_cell(sheet: str, row: int | None, col: int | None, x: int | None, y: int | None) -> dict:
    if row is None or col is None or x is not None or y is not None:
        raise RequestError("bad_request", msg("an object on a sheet is placed with row and col"))
    return CellAnchor(SheetId(sheet), row, col).to_data()


CELLS_AND_SLIDES = Placement(
    new="sheet:str? row:int? col:int? slide:str? x:int? y:int?",
    move="row:int? col:int? x:int? y:int?",
    frame="row:int? col:int? x:int? y:int?",
    anchor=_placed,
    says={
        "add_image": "On a sheet, `row` and `col` name the cell it hangs from; its pixel size (and anchor) never "
        "change on their own afterwards. On a slide, `x` and `y` are its top left corner.",
        "move_object": "On a sheet, `row` and `col` name the cell it hangs from now; on a slide, `x` and `y` are its "
        "top left corner now. It stays on its own sheet or slide.",
        "resize_object": "The cell it hangs from (`row`, `col`), or on a slide its top left corner (`x`, `y`), comes "
        "with the size, since dragging a corner moves the corner.",
        "rotate_object": "On a sheet its anchor cell stays; a slide keeps the turned outline on the slide, moving the "
        "object just far enough in, in the same step of the history.",
    },
)


def _on_a_slide(workbook: WorkbookModel, held: SlideAnchor | None, *, slide: str, x: int, y: int) -> dict:
    """Where a new text box or shape of a workbook goes: a point of a slide. A sheet has neither (D1232)."""
    return _placed(workbook, held, slide=slide, x=x, y=y)


ON_A_SLIDE = Placement(
    new="slide:str x:int y:int",
    move="x:int y:int",
    frame="x:int y:int",
    anchor=_on_a_slide,
    says={
        "add_object": "In a workbook a text box or a shape goes on a slide (a sheet has neither, D1232); `x` and `y` "
        "are its top left corner."
    },
)


def add_workbook_object_methods(table: MethodTable) -> None:
    """Register the objects of a workbook on computes' method table: ``slide`` and ``objects``, the methods every app
    shares for its objects and containers, placed on a cell of a sheet or a point of a slide, and a ``remove_object``
    of computes' own. The shapes of a slide come with ``add_workbook_shape_methods``, for the server's shape
    library."""

    @table.method("slide", "slide:str", effect=Effect.VIEW)
    def _slide(ctx, *, slide):
        """The objects of a slide, the one in front last, as `{revision, slide, objects}`: the same answer as creates'
        `slide` without speaker notes and planned time, which a workbook's slides do not have. An object is placed on a
        slide with `x` and `y`, its top left corner in the slide's 1600 × 900 units."""
        workbook = workbook_of(ctx)
        if slide not in workbook.slides:
            raise RequestError("command_error", msg("unknown slide {slide!r}", slide=slide))
        objects = [obj.to_data() for obj in workbook.objects_on(slide)]
        return {"revision": current_revision(ctx), "slide": slide, "objects": objects}

    @table.method("objects", "sheet:str", effect=Effect.VIEW)
    def _objects(ctx, *, sheet):
        """The floating objects of a sheet, the one in front last, as `{revision, sheet, objects}`. An object is
        `{id, sheet, kind, row, col, w, h, image, imported}`, anchored to the cell at (`row`, `col`) with a pixel
        size that never changes on its own: inserting, deleting or resizing rows/columns never moves or resizes it,
        only `move_object` does. `imported`'s `source_path` is the picture's full path if it was saved on import (`null`
        if not), the same for everyone who can open the document."""
        workbook = workbook_of(ctx)
        if sheet not in workbook.sheets:
            raise RequestError("command_error", msg("unknown sheet {sheet!r}", sheet=sheet))
        objects = [obj.to_data() for obj in workbook.objects_on(sheet)]
        return {"revision": current_revision(ctx), "sheet": sheet, "objects": objects}

    add_object_methods(table, model_of=workbook_of, placement=CELLS_AND_SLIDES)

    # in place of the shared `remove_object` that add_object_methods registered: in a workbook more goes with an object
    @table.method("remove_object", "id:str base:revision?", write=True, effect=Effect.COMMAND, replaces=True)
    def _remove_object(ctx, *, id, base):  # noqa: A002 - the wire name
        """Take an object away, in one step with what goes with it (E6.31, D1475): a chart's definition, and the slide
        it was on when nothing else is left there. Undo brings them all back where they were."""
        workbook = workbook_of(ctx)
        if id not in workbook.objects:
            raise RequestError("command_error", msg("there is no object {id!r}", id=id))
        return done(ctx, chart_steps.removal(workbook, [id]), base)

    add_container_methods(table, model_of=workbook_of, placement=CELLS_AND_SLIDES)


def add_workbook_shape_methods(table: MethodTable, library: ShapeLibrary) -> None:
    """Register the text boxes and shapes of a workbook's slides on computes' method table, their outlines from
    ``library`` (a sheet has neither, D1232)."""
    add_shape_methods(table, model_of=workbook_of, library=library, placement=ON_A_SLIDE)
