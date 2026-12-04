"""Line, area and scatter charts in xlsx and ods (E6.33 slice B, D1881): what the file says of gaps, names at the
ends of lines, stacking and dates, what LibreOffice makes of it, what of a file's charts claudia leaves as they are, and
that a split chart is a loss. The recordings are ``test_kind_recordings.py``; the pictures a person looks at are made
by ``scripts/chart_kinds_pictures.py``."""

from __future__ import annotations

import re

import pytest
from claudia_computes_io import (
    apply_edits_to_ods,
    apply_edits_to_xlsx,
    ods_export_losses,
    ods_import_losses,
    ods_to_workbook,
    workbook_to_ods,
    workbook_to_xlsx,
    xlsx_export_losses,
    xlsx_import_losses,
    xlsx_to_workbook,
)
from kind_cases import a_workbook
from lxml import etree

from claudia_computes import content_of
from claudia_opc_io import read_parts, write_parts
from claudia_test_documents.libreoffice import round_trip

WRITE = {"xlsx": workbook_to_xlsx, "ods": workbook_to_ods}
READ = {"xlsx": xlsx_to_workbook, "ods": ods_to_workbook}
FORMATS = pytest.mark.parametrize("to", ["xlsx", "ods"])
EXCEL = "xlsx:Calc MS Excel 2007 XML"


def chart_of(data: bytes, to: str) -> etree._Element:
    parts = read_parts(data)
    (name,) = [n for n in parts if re.fullmatch(r"xl/charts/chart\d+\.xml|Object \d+/content\.xml", n)]
    return etree.fromstring(parts[name])


def by_libreoffice(data: bytes, to: str, folder) -> etree._Element:
    """The chart as LibreOffice writes it again as xlsx, having read the file."""
    return chart_of(round_trip(data, f"chart.{to}", EXCEL, folder), "xlsx")


def local(element: etree._Element) -> str:
    return etree.QName(element).localname


# ---------------------------------------------------------------------------------------------------------------- gaps
@pytest.mark.must_not_break("E6.33")
@FORMATS
def test_a_gap_stays_a_gap_in_the_file_and_in_libreoffice(to, tmp_path):
    """The key risk of a line in a file: a missing value that another program draws as 0."""
    data = WRITE[to](a_workbook("line", "gaps"))
    chart = chart_of(data, to)
    if to == "xlsx":
        assert chart.find(".//{*}dispBlanksAs").get("val") == "gap"
        east = chart.findall(".//{*}ser")[0]
        assert [pt.get("idx") for pt in east.iterfind("{*}val//{*}pt")] == ["0", "1", "3"]
    else:
        assert b'chart:treat-empty-cells="leave-gap"' in etree.tostring(chart)
    again = by_libreoffice(data, to, tmp_path)
    assert again.find(".//{*}dispBlanksAs").get("val") == "gap"
    assert again.find(".//{*}lineChart") is not None


# ---------------------------------------------------------------------------------------- names at the ends of lines
@FORMATS
def test_the_names_at_the_ends_of_lines_go_along(to, tmp_path):
    data = WRITE[to](a_workbook("line", "gaps"))
    (back,) = READ[to](data).charts.values()
    assert back.subplot.options["end_names"] is None  # (automatic, as it went: on from two series)
    again = by_libreoffice(data, to, tmp_path)
    labelled = [
        [(label.findtext("{*}idx") or label.find("{*}idx").get("val")) for label in one.iterfind("{*}dLbls/{*}dLbl")
         if label.find("{*}showSerName") is not None and label.find("{*}showSerName").get("val") == "1"]
        for one in again.iter("{*}ser")
    ]  # fmt: skip
    assert labelled == [["3"], ["3"]]  # (East and West at Apr, their last values)


@FORMATS
def test_names_turned_off_come_back_off_and_the_legend_with_them(to):
    model = a_workbook("line", "markers_and_a_legend_with_titles")
    (back,) = READ[to](WRITE[to](model)).charts.values()
    assert back.subplot.options == {"gridlines": True, "markers": True, "end_names": False}
    assert back.legend is True


# ------------------------------------------------------------------------------------------------------------ stacking
@FORMATS
def test_stacked_or_not_goes_along(to):
    for name, stacked in (("stacked_with_a_gap", True), ("overlapping_with_a_gap", False)):
        (back,) = READ[to](WRITE[to](a_workbook("area", name))).charts.values()
        assert (back.subplot.kind, back.subplot.options["stacked"]) == ("area", stacked)


# --------------------------------------------------------------------------------------------------------------- dates
@FORMATS
def test_a_line_along_dates_is_along_dates_in_the_file_and_in_libreoffice(to, tmp_path):
    data = WRITE[to](a_workbook("line", "dates"))
    chart = chart_of(data, to)
    if to == "xlsx":
        axis = chart.find(".//{*}dateAx")
        assert axis is not None and axis.find("{*}numFmt").get("formatCode") == "d mmm"
    else:
        assert b'chartooo:axis-type="date"' in etree.tostring(chart)
    again = by_libreoffice(data, to, tmp_path)
    assert again.find(".//{*}dateAx") is not None and again.find(".//{*}catAx") is None


# --------------------------------------------------------------------------------------- charts claudia does not draw
SMOOTH = (b'<c:smooth val="0"/>', b'<c:smooth val="1"/>')
NOT_OURS = {
    "line chart with smoothed lines": ("line", "gaps", *SMOOTH),
    "area chart stacked to 100 percent": ("area", "stacked_with_a_gap", b'val="stacked"', b'val="percentStacked"'),
    "scatter chart with smoothed lines": ("scatter", "several_y", *SMOOTH),
    "3D line chart": ("line", "gaps", b"lineChart>", b"line3DChart>"),
}


@pytest.mark.parametrize("chart", NOT_OURS)
def test_a_chart_of_a_file_that_claudia_does_not_draw_stays_as_it_is(chart):
    kind, name, old, new = NOT_OURS[chart]
    parts = read_parts(workbook_to_xlsx(a_workbook(kind, name)))
    assert old in parts["xl/charts/chart1.xml"]
    parts["xl/charts/chart1.xml"] = drawn = parts["xl/charts/chart1.xml"].replace(old, new)
    original = write_parts(parts)
    baseline, current = xlsx_to_workbook(original), xlsx_to_workbook(original)
    assert current.charts == {} and [loss.kind for loss in xlsx_import_losses(original)] == ["chart"]
    current.store(current.sheets[next(iter(current.sheets))], 40, 0, content_of("changed"))
    saved = apply_edits_to_xlsx(original, baseline, current)
    assert read_parts(saved)["xl/charts/chart1.xml"] == drawn


@pytest.mark.parametrize(
    ("kind", "name", "old", "new"),
    [
        ("line", "gaps", b'chart:class="chart:line"', b'chart:class="chart:line" chart:interpolation="cubic-spline"'),
        ("area", "stacked_with_a_gap", b'chart:stacked="true"', b'chart:percentage="true"'),
    ],
    ids=["smoothed lines", "stacked to 100 percent"],
)
def test_an_ods_chart_that_claudia_does_not_draw_stays_as_it_is(kind, name, old, new):
    data = workbook_to_ods(a_workbook(kind, name))
    parts = read_parts(data)
    (part,) = [n for n in parts if n.endswith("content.xml") and n.startswith("Object")]
    if b"interpolation" in new:  # (a property of the plot area's style)
        old, new = (
            b'chart:include-hidden-cells="false"',
            b'chart:include-hidden-cells="false" chart:interpolation="cubic-spline"',
        )
    assert old in parts[part]
    parts[part] = drawn = parts[part].replace(old, new)
    original = write_parts(parts)
    baseline, current = ods_to_workbook(original), ods_to_workbook(original)
    assert current.charts == {} and [loss.kind for loss in ods_import_losses(original)] == ["chart"]
    current.store(current.sheets[next(iter(current.sheets))], 40, 0, content_of("changed"))
    assert read_parts(apply_edits_to_ods(original, baseline, current))[part] == drawn


# ------------------------------------------------------------------------------------------------------------- losses
@pytest.mark.parametrize("kind", ["line", "area", "scatter"])
@FORMATS
def test_a_chart_split_by_a_column_is_still_a_loss(kind, to):
    model = a_workbook(kind, "split_is_a_loss")
    losses = (xlsx_export_losses if to == "xlsx" else ods_export_losses)(model)
    assert [(loss.kind, loss.detail) for loss in losses if loss.kind == "chart"] == [("chart", "cells")]
