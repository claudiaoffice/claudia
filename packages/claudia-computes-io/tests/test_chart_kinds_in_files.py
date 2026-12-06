"""What a file makes of every chart kind (E6.33, D1866): one the catalogue calls native goes to a file and comes back as
the same chart, and no kind is called a picture before pictures of charts are written (#607)."""

from __future__ import annotations

import pytest
from bar_cases import S1
from claudia_computes_io import ods_to_workbook, workbook_to_ods, workbook_to_xlsx, xlsx_to_workbook

from claudia_computes import CellAnchor, CellRef, ObjectBody, RangeRef, Sheet, VisualObject, WorkbookModel
from claudia_computes.chart_kinds import CATALOGUE
from claudia_computes.testing import a_chart

FORMATS = {"xlsx": (workbook_to_xlsx, xlsx_to_workbook), "ods": (workbook_to_ods, ods_to_workbook)}


NATIVE = [(kind, format_) for kind in CATALOGUE.values() for format_ in FORMATS if kind.files[format_] == "native"]


@pytest.mark.parametrize(("kind", "format_"), NATIVE, ids=[f"{kind.id}-{format_}" for kind, format_ in NATIVE])
def test_a_native_kind_comes_back_from_a_file_as_it_went(kind, format_):
    """(The first column holds numbers, which every kind takes for what lies along X.) A kind a format holds otherwise,
    as a bar chart of its bins or as a picture (D1941, D1942), has tests of its own."""
    model = WorkbookModel()
    sheet = Sheet(S1, "Data")
    model.add_sheet(sheet, None)
    for row, line in enumerate((("Year", "Amount", "Cost"), (2025, 1, 2), (2026, 3, 4))):
        for col, value in enumerate(line):
            model.store(sheet, row, col, {"t": "text" if isinstance(value, str) else "int", "v": value})
    model.calculate_loaded()
    one_value = any(channel.most == 1 for channel in kind.channels)  # (a pie reads its first column of values only)
    area = RangeRef(CellRef(0, 0, S1), CellRef(2, 1 if one_value else 2, S1))
    spec = a_chart("c1", kind.id, range=area, title="T", x_title="R", y_title="E", gridlines=False)
    model.charts.define(spec)
    model.insert_object(
        VisualObject(ObjectBody("o1", "chart", 480, 300, "plain-image", ref="c1"), CellAnchor(S1, 5, 1))
    )
    write, read = FORMATS[format_]
    (back,) = read(write(model)).charts.values()
    assert (back.title, back.legend, back.subplots) == (spec.title, spec.legend, spec.subplots)
