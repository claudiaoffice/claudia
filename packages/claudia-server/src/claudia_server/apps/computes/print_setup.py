"""Printing a workbook (E6.19): the page and each sheet's print setup."""

from __future__ import annotations

from claudia_computes import (
    PrintSetupError,
    SetPrintPage,
    SetSheetPrint,
    SheetPrintSetup,
)
from claudia_computes.names import PURPOSES, key_of  # noqa: F401
from claudia_core import (
    PageSetup,
    PageSetupError,
)

from ...i18n import message_of
from ...printing import people_only
from ...protocol import Effect, MethodTable, RequestError
from ...wire import current_revision, done
from .workbook import workbook_of


def add_print_methods(table: MethodTable) -> None:
    """Register the methods of printing on computes' method table."""

    @table.method("print_setup", effect=Effect.VIEW)
    def _print_setup(ctx):
        """How the workbook is printed (E6.19, D1004): `{revision, page, sheets}`. `page` is as composes' `page`
        (paper, width, height, orientation, margins, page_numbers; lengths in mpt) and the same for all sheets; `sheets`
        holds, for every sheet by id, its own setup — `{orientation, scale, order, repeat_rows,
        repeat_cols, gridlines, headings, purposes, footer_name, objects, skip_empty}` — with the defaults filled in
        for one nobody has set up. `scale` is `{kind: "fit-width" | "fit-page"}` or `{kind: "percent", percent}`
        (10 to 400); `repeat_rows` and `repeat_cols` are `[first, last]` (from 0) or `null`. The print area is a named
        range (E6.19.5), not part of this."""
        book = workbook_of(ctx)
        return {
            "revision": current_revision(ctx),
            "page": book.print_page.to_data(),
            "sheets": {str(key): book.sheet_print_of(str(key)).to_data() for key in book.sheets},
        }

    @table.method("set_print_page", "page:dict base:revision?", write=True, effect=Effect.PRINT)
    def _set_print_page(ctx, *, page, base):
        """Print the workbook on another page (`page` as `print_setup` returns it). One step for everybody, in the
        history. `command_error` names what is wrong with a page that cannot be used."""
        people_only(ctx)
        try:
            command = SetPrintPage(PageSetup.from_data(page))
        except PageSetupError as exc:
            raise RequestError("command_error", message_of(exc)) from None
        return done(ctx, command, base)

    @table.method("set_sheet_print", "sheet:str setup:dict base:revision?", write=True, effect=Effect.PRINT)
    def _set_sheet_print(ctx, *, sheet, setup, base):
        """Print a sheet another way (`sheet` its id, `setup` as `print_setup` returns it; a part that is
        left out has its default). One step for everybody, in the history. `command_error` for an unknown sheet or a
        setup that cannot be used."""
        people_only(ctx)
        try:
            command = SetSheetPrint(sheet, SheetPrintSetup.from_data(setup))
        except PrintSetupError as exc:
            raise RequestError("command_error", message_of(exc)) from None
        return done(ctx, command, base)
