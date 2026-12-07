"""How each sheet is printed (D1004) in xlsx and ods files: written on export, read on import, and what a file cannot
hold of it reported (CODE-176)."""

from __future__ import annotations

from pathlib import Path

import pytest
from claudia_computes_io import (
    ods_export_losses,
    ods_to_workbook,
    ods_unwritten_changes,
    workbook_to_ods,
    workbook_to_xlsx,
    xlsx_export_losses,
    xlsx_to_workbook,
    xlsx_unwritten_changes,
)
from claudia_office_io import Loss

from claudia_computes import Sheet, SheetId, SheetPrintSetup, WorkbookModel
from claudia_test_documents.libreoffice import round_trip

DATA = SheetId("s1")
LIBRARY = Path(__file__).resolve().parents[3] / "test-documents"
FORMATS = pytest.mark.parametrize(
    ("export", "read", "losses"),
    [
        (workbook_to_xlsx, xlsx_to_workbook, xlsx_export_losses),
        (workbook_to_ods, ods_to_workbook, ods_export_losses),
    ],
    ids=["xlsx", "ods"],
)
UNWRITTEN = pytest.mark.parametrize("unwritten", [xlsx_unwritten_changes, ods_unwritten_changes], ids=["xlsx", "ods"])
NOT_WRITTEN = Loss("not-written", "sheet_print", 1)


def a_model(setup: SheetPrintSetup | None = None) -> WorkbookModel:
    model = WorkbookModel()
    model.add_sheet(Sheet(DATA, "Data"), None)
    model.add_sheet(Sheet(SheetId("s2"), "Other sheet"), None)
    sheet = model.sheets[DATA]
    for row in range(6):
        for column in range(4):
            sheet.cells[(row, column)] = {"t": "int", "v": row * 10 + column}
    if setup is not None:
        model.sheet_print[str(DATA)] = setup
    model.calculate_loaded()
    return model


@FORMATS
def test_a_landscape_sheet_at_80_percent_with_its_first_row_repeated_comes_back(export, read, losses):
    """CODE-176: a sheet set up to print landscape, smaller, with its heading row on every page prints
    portrait at full size without it once the workbook went through a file, and nobody is told."""
    setup = SheetPrintSetup(orientation="landscape", scale="percent", percent=80, repeat_rows=(0, 0))
    model = a_model(setup)
    again = read(export(model))
    assert again.sheet_print == {"s1": setup}
    assert NOT_WRITTEN not in losses(model)


@FORMATS
@pytest.mark.parametrize(
    "setup",
    [
        SheetPrintSetup(orientation="landscape"),
        SheetPrintSetup(scale="fit-page"),
        SheetPrintSetup(orientation="landscape", scale="percent", percent=100),
        SheetPrintSetup(order="across-then-down"),
        SheetPrintSetup(repeat_rows=(1, 2), repeat_cols=(0, 1)),
        SheetPrintSetup(gridlines=True, headings=True),
    ],
    ids=["landscape", "fit-page", "100-percent", "order", "repeated-lines", "gridlines-and-headings"],
)
def test_what_a_file_holds_of_a_sheets_print_setup_comes_back(export, read, losses, setup):
    model = a_model(setup)
    assert read(export(model)).sheet_print == {"s1": setup}
    assert losses(model) == ()


@FORMATS
def test_a_sheet_printed_as_nobody_set_it_up_has_no_print_setup_after_a_trip(export, read, losses):
    model = a_model()
    assert read(export(model)).sheet_print == {}
    assert losses(model) == ()


@FORMATS
def test_what_a_file_cannot_hold_of_a_print_setup_is_reported(export, read, losses):
    """Purpose tints, the footer's sheet name, objects left off and empty pages kept are claudia's own."""
    model = a_model(SheetPrintSetup(orientation="landscape", purposes=True, skip_empty=False))
    assert NOT_WRITTEN in losses(model)
    assert read(export(model)).sheet_print == {"s1": SheetPrintSetup(orientation="landscape")}


@FORMATS
def test_a_sheet_at_100_percent_and_nothing_else_is_reported(export, read, losses):
    """A file says that of every sheet nobody set up (LibreOffice does), so it comes back fit to width (D1002)."""
    model = a_model(SheetPrintSetup(scale="percent", percent=100))
    assert NOT_WRITTEN in losses(model)
    assert read(export(model)).sheet_print == {}


@UNWRITTEN
def test_a_print_setup_changed_in_a_kept_file_is_reported(unwritten):
    """A kept file is not given the new setup yet: the export says so rather than printing the old one silently."""
    after = a_model(SheetPrintSetup(orientation="landscape"))
    assert NOT_WRITTEN in unwritten(after, a_model())
    assert unwritten(a_model(), a_model()) == ()


@pytest.mark.parametrize("name", ["xlsx/charts/source.xlsx", "ods/cells-and-formulas/source.ods"])
def test_a_libreoffice_file_that_sets_nothing_up_has_no_print_setup(name):
    """LibreOffice says ``scale="100"`` and a page style of every sheet: that is no setup of the sheet's own."""
    data = (LIBRARY / name).read_bytes()
    read = xlsx_to_workbook if name.endswith("xlsx") else ods_to_workbook
    assert read(data).sheet_print == {}


@pytest.mark.parametrize(
    ("export", "name", "to", "read", "setup"),
    [
        (
            workbook_to_ods,
            "print.ods",
            "xlsx:Calc MS Excel 2007 XML",
            xlsx_to_workbook,
            SheetPrintSetup(orientation="landscape", scale="percent", percent=80, repeat_rows=(0, 0), gridlines=True),
        ),
        (
            workbook_to_xlsx,
            "print.xlsx",
            "ods",
            ods_to_workbook,
            SheetPrintSetup(order="across-then-down", repeat_cols=(0, 1), headings=True),
        ),
    ],
    ids=["ods-to-xlsx", "xlsx-to-ods"],
)
def test_libreoffice_reads_the_print_setup_and_writes_it_on(export, name, to, read, setup, tmp_path):
    """What claudia writes is what LibreOffice reads: it writes the setup on into the other format (fit to width as
    LibreOffice says it: one page across and no number of pages down)."""
    again = read(round_trip(export(a_model(setup)), name, to, tmp_path))
    assert again.sheet_print == {"s1": setup}
