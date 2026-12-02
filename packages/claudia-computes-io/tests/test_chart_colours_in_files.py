"""No two series of a chart look alike, on the screen and in the files (D1864)."""

from __future__ import annotations

import re

import pytest
from bar_cases import S1
from claudia_computes_io import workbook_to_ods, workbook_to_xlsx
from lxml import etree

from claudia_computes import CellAnchor, CellRef, ObjectBody, RangeRef, Sheet, VisualObject, WorkbookModel
from claudia_computes.testing import a_chart
from claudia_opc_io import read_parts

SERIES = pytest.mark.parametrize("count", [4])


def a_workbook(count: int) -> WorkbookModel:
    model = WorkbookModel()
    sheet = Sheet(S1, "Data")
    model.add_sheet(sheet, None)
    for col in range(1, count + 1):
        model.store(sheet, 0, col, {"t": "text", "v": f"M{col}"})
    for row in range(1, 4):
        model.store(sheet, row, 0, {"t": "text", "v": f"R{row}"})
        for col in range(1, count + 1):
            model.store(sheet, row, col, {"t": "int", "v": row * col})
    model.calculate_loaded()
    model.charts.define(a_chart("c1", range=RangeRef(CellRef(0, 0, S1), CellRef(3, count, S1))))
    body = ObjectBody("o1", "chart", 480, 300, "plain-image", ref="c1")
    model.insert_object(VisualObject(body, CellAnchor(S1, 5, 1)))
    return model


@SERIES
def test_no_two_series_look_alike_on_the_screen(count):
    looks = [str(trace["marker"]) for trace in a_workbook(count).chart_figure("c1")["data"]]
    assert len(looks) == len(set(looks)) == count


@SERIES
def test_no_two_series_look_alike_in_an_xlsx(count):
    chart = etree.fromstring(read_parts(workbook_to_xlsx(a_workbook(count)))["xl/charts/chart1.xml"])
    looks = [etree.tostring(fill[0]) for fill in chart.iterfind(".//{*}ser/{*}spPr")]
    assert len(looks) == len(set(looks)) == count


@SERIES
def test_no_two_series_look_alike_in_an_ods(count):
    parts = read_parts(workbook_to_ods(a_workbook(count)))
    chart = parts["Object 1/content.xml"].decode()
    looks = re.findall(r'style:name="chs\d+" style:family="chart">(.*?)</style:style>', chart)
    assert len(looks) == len(set(looks)) == count
