"""Charts with channels in files (E6.33 slice A, D1877): which are written, with which cells, and what is said of the
others. A chart that leaves a column out between others names the cells of each series (channels Q21)."""

from __future__ import annotations

import re

import pytest
from claudia_computes_io import (
    apply_edits_to_ods,
    apply_edits_to_xlsx,
    ods_export_losses,
    ods_to_workbook,
    workbook_to_ods,
    workbook_to_xlsx,
    xlsx_export_losses,
    xlsx_to_workbook,
)
from lxml import etree

from claudia_computes import (
    CellAnchor,
    CellRef,
    NamedRange,
    ObjectBody,
    RangeRef,
    Sheet,
    SheetId,
    VisualObject,
    WorkbookModel,
    content_of,
)
from claudia_computes.testing import a_chart
from claudia_opc_io import read_parts
from claudia_test_documents.libreoffice import round_trip

S1 = SheetId("s1")
WRITE = {"xlsx": workbook_to_xlsx, "ods": workbook_to_ods}
READ = {"xlsx": xlsx_to_workbook, "ods": ods_to_workbook}
LOSSES = {"xlsx": xlsx_export_losses, "ods": ods_export_losses}
EDIT = {"xlsx": apply_edits_to_xlsx, "ods": apply_edits_to_ods}
FORMATS = pytest.mark.parametrize("to", ["xlsx", "ods"])
ROWS = [
    ["Region", "Manager", "Amount", "Costs"],
    ["East", "Kim", 300, 200],
    ["West", "Lee", 120, 90],
    ["North", "Kim", 70, 60],
]


def area(r0: int, c0: int, r1: int, c1: int) -> RangeRef:
    return RangeRef(CellRef(r0, c0, S1), CellRef(r1, c1, S1))


def a_workbook(*charts: dict) -> WorkbookModel:
    """The table Sales, and the charts said, one below the other."""
    model = WorkbookModel()
    sheet = Sheet(S1, "Data")
    model.add_sheet(sheet, None)
    for r, row in enumerate(ROWS):
        for c, value in enumerate(row):
            model.store(sheet, r, c, content_of(value))
    model.names.put(NamedRange("Sales", None, area(0, 0, 3, 3), header=True))
    model.calculate_loaded()
    for number, flat in enumerate(charts, start=1):
        where = {} if "range" in flat else {"source": "Sales"}
        model.charts.define(a_chart(f"c{number}", **where, **flat))
        body = ObjectBody(f"o{number}", "chart", 480, 300, "plain-image", ref=f"c{number}")
        model.insert_object(VisualObject(body, CellAnchor(S1, 5 + 20 * number, 1)))
    return model


def lost(model: WorkbookModel, to: str) -> dict[str, int]:
    found: dict[str, int] = {}
    for loss in LOSSES[to](model):
        if loss.kind == "chart":
            found[loss.detail] = found.get(loss.detail, 0) + loss.count
    return found


def charts_in(data: bytes, to: str) -> list[str]:
    parts = read_parts(data)
    if to == "xlsx":
        return [parts[name].decode() for name in sorted(parts) if re.fullmatch(r"xl/charts/chart\d+\.xml", name)]
    return [parts[name].decode() for name in sorted(parts) if re.fullmatch(r"Object \d+/content\.xml", name)]


def titles_in(chart: str) -> list[str]:
    root = etree.fromstring(chart.encode())
    return ["".join(title.itertext()) for title in root.iter("{*}title")]


ANOTHER = {"range": area(0, 2, 3, 3), "title": "Another"}


@FORMATS
@pytest.mark.parametrize(
    "that",
    [
        {"channels": {"value": ("#3",), "split": ("#2",)}},
        {"channels": {"value": ("#4",)}},
        {"channels": {"category": ("#2",), "value": ("#4",)}},
        {"range": area(0, 0, 3, 3), "channels": {"value": (3,)}},
    ],
    ids=["split", "a chosen column", "two chosen columns", "a chosen position"],
)
def test_a_chart_whose_cells_do_not_lie_together_is_a_reported_loss_and_every_other_is_there(to, that):
    model = a_workbook(that, ANOTHER)
    data = WRITE[to](model)
    (chart,) = charts_in(data, to)
    assert "Another" in chart
    assert lost(model, to) == {"cells": 1}


@FORMATS
def test_a_split_that_makes_one_series_is_a_loss_too(to):
    """Its cells lie together, but a file has no word for where its name comes from."""
    model = a_workbook({"range": area(0, 2, 3, 3), "channels": {"category": (0,), "value": (1,), "split": (0,)}})
    model.store(model.sheets[S1], 2, 2, content_of(300))
    model.store(model.sheets[S1], 3, 2, content_of(300))
    assert len(model.chart_figure("c1")["data"]) == 1
    assert charts_in(WRITE[to](model), to) == [] and lost(model, to) == {"cells": 1}


@FORMATS
def test_automatic_channels_that_leave_a_column_out_name_the_cells_of_each_series(to):
    """The key risk of leaving a column out: a chart that a file had until now is lost from it, or shows other cells."""
    model = a_workbook({"x_title": None, "range": area(0, 0, 3, 3)})
    (chart,) = charts_in(WRITE[to](model), to)
    cells = [f"${c}$2:${c}$4" for c in "ACD"] if to == "xlsx" else [f"{c}2:Data.{c}4" for c in "ACD"]
    assert all(one in chart for one in cells)
    assert "$B$" not in chart and "Data.B" not in chart and "Manager" not in chart
    assert lost(model, to) == {"titles": 1}


@FORMATS
def test_what_counts_is_the_cells_and_not_whether_a_channel_was_chosen(to):
    model = a_workbook({"range": area(0, 2, 3, 3), "channels": {"category": (0,), "value": (1,)}})
    assert lost(model, to) == {}
    (spec,) = READ[to](WRITE[to](model)).charts.values()
    assert spec.subplot.source.range == area(0, 2, 3, 3)
    before, after = model.chart_figure("c1"), READ[to](WRITE[to](model)).chart_figure(spec.id)
    assert (before["data"][0]["x"], before["data"][0]["y"]) == (after["data"][0]["x"], after["data"][0]["y"])


@FORMATS
def test_a_chosen_category_beside_its_values_is_the_smaller_range(to):
    """(the first column and a chosen column in the middle: B1:C4)"""
    model = a_workbook({"channels": {"category": ("#2",), "value": ("#3",)}})
    (spec,) = READ[to](WRITE[to](model)).charts.values()
    assert spec.subplot.source.range == area(0, 1, 3, 2)
    assert lost(model, to) == {"source": 1}


@FORMATS
def test_an_automatic_axis_title_is_written_as_its_words_and_that_is_said(to):
    model = a_workbook({"range": area(0, 2, 3, 3), "x_title": None, "y_title": None})
    (chart,) = charts_in(WRITE[to](model), to)
    assert titles_in(chart) == ["Amount", "Costs"]
    assert lost(model, to) == {"titles": 1}
    (back,) = READ[to](WRITE[to](model)).charts.values()
    assert back.subplot.axis_titles == {"x": "Amount", "y": "Costs"}  # (typed, as a file has no other)


@FORMATS
def test_a_title_the_file_does_not_have_is_none_and_not_automatic(to):
    model = a_workbook({"range": area(0, 2, 3, 3), "x_title": "", "y_title": ""})
    (back,) = READ[to](WRITE[to](model)).charts.values()
    assert back.subplot.axis_titles == {"x": "", "y": ""} and lost(model, to) == {}


@FORMATS
def test_automatic_titles_that_are_empty_are_no_loss(to):
    assert (
        lost(a_workbook({"range": area(1, 2, 3, 3), "header_row": False, "x_title": None, "y_title": None}), to) == {}
    )


@FORMATS
def test_a_chart_of_a_kept_file_that_is_split_now_goes_out_of_it_and_that_is_said(to):
    original = WRITE[to](a_workbook(ANOTHER))
    baseline, current = READ[to](original), READ[to](original)
    (spec,) = current.charts.values()
    current.charts.replace(a_chart(spec.id, range=area(0, 0, 3, 3), channels={"value": (2,), "split": (1,)}))
    assert charts_in(EDIT[to](original, baseline, current), to) == []


@FORMATS
def test_libreoffice_draws_a_chart_whose_series_name_their_own_cells(to, tmp_path):
    """LibreOffice reads the file and writes it again: each series still has its own cells, and the one left out is not
    in it. (It draws it, too: see the picture a person looks at.)"""
    data = WRITE[to](a_workbook({"range": area(0, 0, 3, 3), "x_title": None}))
    again = round_trip(data, f"chart.{to}", "xlsx:Calc MS Excel 2007 XML", tmp_path)
    (chart,) = charts_in(again, "xlsx")
    root = etree.fromstring(chart.encode())
    series = [
        (one.findtext("{*}tx//{*}f"), one.findtext("{*}cat//{*}f"), one.findtext("{*}val//{*}f"))
        for one in root.iter("{*}ser")
    ]
    assert series == [
        ("Data!$C$1", "Data!$A$2:$A$4", "Data!$C$2:$C$4"),
        ("Data!$D$1", "Data!$A$2:$A$4", "Data!$D$2:$D$4"),
    ]
    values = [[point.findtext("{*}v") for point in one.iterfind("{*}val//{*}pt")] for one in root.iter("{*}ser")]
    assert values == [["300", "120", "70"], ["200", "90", "60"]]
