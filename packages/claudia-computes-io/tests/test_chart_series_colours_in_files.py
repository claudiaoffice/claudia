"""Series colours from name cells in files (E6.33 slice C, D1878, D1879, D1886, D1888): the scenarios of
``chart-series-colours.feature`` about xlsx and ods. The fills of an opened file are styles and colour a chart as any
style does; a file gets the colours as they are drawn, marks and outlines too; read back, the colours come from the
cells again, and the colours in the file are neither kept nor a loss."""

from __future__ import annotations

import re

import openpyxl
import pytest
from claudia_computes_io import (
    ods_import_losses,
    ods_to_workbook,
    workbook_to_ods,
    workbook_to_xlsx,
    xlsx_import_losses,
    xlsx_to_workbook,
)
from lxml import etree
from openpyxl.styles import PatternFill

from claudia_computes import CellAnchor, CellRef, ObjectBody, RangeRef, Sheet, SheetId, VisualObject, WorkbookModel
from claudia_computes.chart_colours import OUTLINE, SERIES_COLOURS
from claudia_computes.testing import a_chart
from claudia_core import StyleDef
from claudia_opc_io import read_parts, write_parts

TEAL, IRIS = SERIES_COLOURS[:2]
GREEN, RED, SUNNY, PURPLE = "#2E7D32", "#C62828", "#FFF59D", "#7B1FA2"
S1 = SheetId("s1")
ROWS = [["Region", "Revenue", "Cost", "Profit"], ["East", 300, 200, 100], ["West", 180, 120, 60]]
WRITE = {"xlsx": workbook_to_xlsx, "ods": workbook_to_ods}
READ = {"xlsx": xlsx_to_workbook, "ods": ods_to_workbook}
LOSSES = {"xlsx": xlsx_import_losses, "ods": ods_import_losses}
FORMATS = pytest.mark.parametrize("to", ["xlsx", "ods"])
STYLES = {"money-in": GREEN, "money-out": RED, "income": GREEN, "sunny": SUNNY}


def a_workbook(kind: str = "bar", **names: str) -> WorkbookModel:
    """The table of the feature on Sheet1 and a chart of it; ``names`` gives header cells (``B1``) a style."""
    model = WorkbookModel()
    sheet = Sheet(S1, "Sheet1")
    model.add_sheet(sheet, None)
    for row, line in enumerate(ROWS):
        for col, value in enumerate(line):
            model.store(sheet, row, col, {"t": "text" if isinstance(value, str) else "int", "v": value})
    for style_id, colour in STYLES.items():
        model.styles.add(StyleDef(style_id, style_id.title(), "", "body-text", {"background-color": colour}))
    for cell, style_id in names.items():
        col = ord(cell[0]) - ord("A")
        for slot in ("box", "words"):
            sheet.cell_styles.replace(slot, "range", (0, col, 0, col), [((0, col, 0, col), style_id)])
    model.calculate_loaded()
    model.charts.define(a_chart("c1", kind, range=RangeRef(CellRef(0, 0, S1), CellRef(2, 3, S1))))
    model.insert_object(
        VisualObject(ObjectBody("o1", "chart", 480, 300, "plain-image", ref="c1"), CellAnchor(S1, 5, 1))
    )
    return model


def colours(model: WorkbookModel) -> dict[str, str]:
    """What the last chart of a model draws each series in."""
    spec_id = list(model.charts)[-1]
    return {
        one["name"]: one["marker"]["color"] if one["type"] == "bar" else one["line"]["color"]
        for one in model.chart_figure(spec_id)["data"]
    }


def chart_of(data: bytes) -> str:
    parts = read_parts(data)
    (name,) = [n for n in parts if re.fullmatch(r"xl/charts/chart\d+\.xml|Object \d+/content\.xml", n)]
    return parts[name].decode()


def series_xlsx(data: bytes) -> list[etree._Element]:
    return etree.fromstring(chart_of(data).encode()).findall(".//{*}ser")


def series_styles_ods(data: bytes) -> list[str]:
    """The style of each series of an ods chart, in their order."""
    chart = chart_of(data)
    names = re.findall(r'<chart:series chart:style-name="(chs\d+)"', chart)
    return [re.search(rf'style:name="{name}" style:family="chart">(.*?)</style:style>', chart)[1] for name in names]


# ---------------------------------------------------------------------------------------------- an opened file's fills
def _xlsx_with_fills(fills: dict[str, str]) -> bytes:
    from io import BytesIO

    book = openpyxl.Workbook()
    sheet = book.active
    for line in ROWS:
        sheet.append(line)
    for cell, colour in fills.items():
        sheet[cell].fill = PatternFill("solid", fgColor=colour.removeprefix("#"))
    out = BytesIO()
    book.save(out)
    return out.getvalue()


def _opened(to: str, fills: dict[str, str]) -> WorkbookModel:
    """A file of ``to`` whose header cells have ``fills``, opened, with a bar chart of A1:D3 inserted."""
    if to == "xlsx":
        model = xlsx_to_workbook(_xlsx_with_fills(fills))
    else:
        model = ods_to_workbook(workbook_to_ods(_filled_model(fills)))
    sheet = next(iter(model.sheets))
    model.charts.define(a_chart("c9", range=RangeRef(CellRef(0, 0, sheet), CellRef(2, 3, sheet))))
    return model


def _filled_model(fills: dict[str, str]) -> WorkbookModel:
    """A workbook whose cells were filled by hand: each fill a style still to name, as an ods of another program is."""
    model = a_workbook()
    for number, (cell, colour) in enumerate(fills.items()):
        style_id = f"filled-{number}"
        model.styles.add(StyleDef(style_id, f"Filled {number}", "", "body-text", {"background-color": colour}, True))
        col = ord(cell[0]) - ord("A")
        model.sheets[S1].cell_styles.replace("box", "range", (0, col, 0, col), [((0, col, 0, col), style_id)])
    return model


@FORMATS
def test_the_fills_of_an_opened_file_count_as_styles(to):
    model = _opened(to, {"B1": GREEN, "C1": RED})
    assert colours(model) == {"Revenue": GREEN, "Cost": RED, "Profit": TEAL}


def test_a_files_header_row_filled_all_in_one_colour_colours_nothing():
    model = _opened("xlsx", {"A1": "#D9D9D9", "B1": "#D9D9D9", "C1": "#D9D9D9", "D1": "#D9D9D9"})
    assert colours(model) == {"Revenue": TEAL, "Cost": IRIS, "Profit": SERIES_COLOURS[2]}


# ---------------------------------------------------------------------------------------------- the colours as drawn
def test_the_colours_go_into_an_xlsx():
    data = workbook_to_xlsx(a_workbook(B1="money-in", C1="money-out"))
    fills = [one.find("{*}spPr/{*}solidFill/{*}srgbClr").get("val") for one in series_xlsx(data)]
    assert fills == ["2E7D32", "C62828", TEAL[1:]]


def test_the_colours_go_into_an_ods():
    data = workbook_to_ods(a_workbook(B1="money-in", C1="money-out"))
    fills = [re.search(r'draw:fill-color="(#\w+)"', style)[1].upper() for style in series_styles_ods(data)]
    assert fills == [GREEN, RED, TEAL]


def test_a_bar_hatched_for_the_same_background_in_an_xlsx():
    data = workbook_to_xlsx(a_workbook(C1="money-in", D1="income"))
    cost, profit = series_xlsx(data)[1:]
    assert cost.find("{*}spPr/{*}solidFill") is not None
    pattern = profit.find("{*}spPr/{*}pattFill")
    assert pattern is not None and pattern.find("{*}fgClr/{*}srgbClr").get("val") == "2E7D32"


def test_a_line_dashed_for_the_same_background_in_an_ods():
    data = workbook_to_ods(a_workbook("line", C1="money-in", D1="income"))
    cost, profit = series_styles_ods(data)[1:]
    assert 'draw:stroke="solid"' in cost and 'draw:stroke="dash"' in profit
    (dash,) = re.findall(r'draw:stroke-dash="(\w+)"', profit)
    assert f'draw:name="{dash}"' in read_parts(data)["Object 1/styles.xml"].decode()


def test_a_bar_hard_to_see_has_a_dark_outline_in_an_ods():
    data = workbook_to_ods(a_workbook(C1="sunny"))
    revenue, cost, _ = series_styles_ods(data)
    assert f'svg:stroke-color="{OUTLINE}"' in cost and 'draw:stroke="solid"' in cost
    assert 'draw:stroke="none"' in revenue


def test_a_line_hard_to_see_has_a_dark_edge_in_an_xlsx():
    data = workbook_to_xlsx(a_workbook("line", C1="sunny"))
    revenue, cost, _ = series_xlsx(data)
    glow = cost.find("{*}spPr/{*}effectLst/{*}glow")
    assert glow is not None and glow.find("{*}srgbClr").get("val") == OUTLINE[1:]
    assert cost.find("{*}spPr/{*}ln/{*}solidFill/{*}srgbClr").get("val") == SUNNY[1:]
    assert revenue.find("{*}spPr/{*}effectLst") is None


@pytest.mark.parametrize(("kind", "tag"), [("line", "prstDash"), ("scatter", "symbol"), ("area", "pattFill")])
def test_every_kind_marks_a_repeated_colour_in_an_xlsx(kind, tag):
    data = workbook_to_xlsx(a_workbook(kind, C1="money-in", D1="income"))
    *_, cost, profit = series_xlsx(data)
    if kind == "scatter":
        symbols = [one.find("{*}marker/{*}symbol").get("val") for one in (cost, profit)]
        assert symbols == ["circle", "square"]
    else:
        assert cost.find(f".//{{*}}{tag}") is None and profit.find(f".//{{*}}{tag}") is not None


def test_an_area_hatched_in_an_ods_has_its_hatch_beside_it():
    data = workbook_to_ods(a_workbook("area", C1="money-in", D1="income"))
    profit = series_styles_ods(data)[-1]
    (hatch,) = re.findall(r'draw:fill-hatch-name="(\w+)"', profit)
    assert f'draw:name="{hatch}"' in read_parts(data)["Object 1/styles.xml"].decode()


# ------------------------------------------------------------------------------------------------------- read back
def _purple(data: bytes) -> bytes:
    """The file with every colour of its chart made purple, as if somebody had changed it elsewhere."""
    parts = read_parts(data)
    (name,) = [n for n in parts if re.fullmatch(r"xl/charts/chart\d+\.xml|Object \d+/content\.xml", n)]
    chart = parts[name].decode()
    chart = re.sub(r'srgbClr val="[0-9A-F]{6}"', 'srgbClr val="7B1FA2"', chart)
    chart = re.sub(r'(fill-color|stroke-color)="#\w{6}"', r'\1="#7b1fa2"', chart)
    parts[name] = chart.encode()
    return write_parts(parts)


@FORMATS
def test_read_back_the_cells_decide_and_the_files_colours_are_no_loss(to):
    data = _purple(WRITE[to](a_workbook(B1="money-in")))
    assert PURPLE[1:] in chart_of(data).upper()
    back = READ[to](data)
    assert colours(back) == {"Revenue": GREEN, "Cost": TEAL, "Profit": IRIS}
    assert [loss for loss in LOSSES[to](data) if loss.kind == "chart"] == []


@FORMATS
@pytest.mark.parametrize("kind", ["bar", "line", "area", "scatter"])
def test_a_chart_with_marks_and_outlines_comes_back_as_the_chart_it_was(to, kind):
    model = a_workbook(kind, B1="money-in", C1="sunny", D1="income")
    back = READ[to](WRITE[to](model))
    (spec,) = back.charts.values()
    assert spec.subplot.kind == kind
    assert [loss for loss in LOSSES[to](WRITE[to](model)) if loss.kind == "chart"] == []
