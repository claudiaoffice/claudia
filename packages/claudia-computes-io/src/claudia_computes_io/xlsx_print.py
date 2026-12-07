"""How a worksheet is printed, in an xlsx file (D1004, CODE-176): its ``pageSetup`` (orientation, scale, page order),
the ``fitToPage`` of its ``sheetPr``, its ``printOptions`` (gridlines, headings) and the workbook's
``_xlnm.Print_Titles`` of it (the rows and columns repeated on every page). What of a setup a file holds is said in
:mod:`._sheet_print`.

Fit to width is Excel's fit to one page across and as many down as it takes (``fitToWidth="1" fitToHeight="0"``),
fit to page one page across and one down; Excel, like claudia, never enlarges a sheet to fit it.
"""

from __future__ import annotations

import re
from typing import Any

from lxml import etree
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.properties import PageSetupProperties

from claudia_computes import SheetPrintSetup
from claudia_computes.printing import DEFAULT_SHEET_PRINT, MAX_PERCENT, MIN_PERCENT
from claudia_computes.refs import column_index

from ._sheet_print import held_of, read_setup
from .xlsx_read import NS, Package, WorksheetPart, parse_xml

#: Excel's names of the page orders.
_ORDERS = {"down-then-across": "downThenOver", "across-then-down": "overThenDown"}
_LINES = re.compile(r"\$?([A-Za-z]+|\d+):\$?([A-Za-z]+|\d+)$")


def write_print(ws: Any, setup: SheetPrintSetup) -> None:  # noqa: ANN401 (openpyxl's own worksheet class)
    """Give the openpyxl worksheet ``ws`` what an xlsx holds of ``setup``; a sheet nobody set up is left as it is."""
    setup = held_of(setup)
    if setup == DEFAULT_SHEET_PRINT:
        return
    page = ws.page_setup
    page.orientation = setup.orientation
    page.pageOrder = _ORDERS[setup.order]
    if setup.scale == "percent":
        page.scale = setup.percent
    else:
        ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
        page.fitToWidth, page.fitToHeight = 1, 0 if setup.scale == "fit-width" else 1
    ws.print_options.gridLines = setup.gridlines or None
    ws.print_options.headings = setup.headings or None
    if setup.repeat_rows is not None:
        ws.print_title_rows = f"{setup.repeat_rows[0] + 1}:{setup.repeat_rows[1] + 1}"
    if setup.repeat_cols is not None:
        first, last = setup.repeat_cols
        ws.print_title_cols = f"{get_column_letter(first + 1)}:{get_column_letter(last + 1)}"


def read_print(package: Package, sheet: WorksheetPart) -> SheetPrintSetup | None:
    """How the file prints ``sheet``, or ``None`` when it says nothing beyond Excel's defaults."""
    root = parse_xml(package.parts[sheet.part])
    said: dict[str, object] = {}
    page = root.find("x:pageSetup", NS)
    if page is not None:
        said.update(_page(page))
    fit = root.find("x:sheetPr/x:pageSetUpPr", NS)
    if fit is not None and _true(fit.get("fitToPage")):
        said["scale"] = "fit-width" if page is not None and page.get("fitToHeight") == "0" else "fit-page"
        said.pop("percent", None)
    options = root.find("x:printOptions", NS)
    if options is not None:
        said["gridlines"] = _true(options.get("gridLines"))
        said["headings"] = _true(options.get("headings"))
    said.update(_titles(package, sheet))
    return read_setup(said)


def _page(page: etree._Element) -> dict[str, object]:
    said: dict[str, object] = {}
    if page.get("orientation") in ("portrait", "landscape"):
        said["orientation"] = page.get("orientation")
    if page.get("pageOrder") == "overThenDown":
        said["order"] = "across-then-down"
    scale = page.get("scale")
    if scale is not None and scale.isdigit():
        said["percent"] = min(MAX_PERCENT, max(MIN_PERCENT, int(scale)))
    return said


def _true(value: str | None) -> bool:
    return value in ("1", "true")


def _titles(package: Package, sheet: WorksheetPart) -> dict[str, object]:
    """The rows and columns ``_xlnm.Print_Titles`` repeats on every page of ``sheet``, counted from 0."""
    place = str(package.places.index(sheet.sheet_id))
    for element in package.workbook.iterfind("x:definedNames/x:definedName", NS):
        if element.get("name") == "_xlnm.Print_Titles" and element.get("localSheetId") == place:
            return _lines_of(element.text or "")
    return {}


def _lines_of(formula: str) -> dict[str, object]:
    found: dict[str, object] = {}
    for area in formula.split(","):
        match = _LINES.match(area.rpartition("!")[2].strip())
        if match is None:
            continue
        first, last = match[1], match[2]
        if first.isdigit() and last.isdigit():
            found["repeat_rows"] = (int(first) - 1, int(last) - 1)
        elif first.isalpha() and last.isalpha():
            found["repeat_cols"] = (column_index(first.upper()), column_index(last.upper()))
    return found
