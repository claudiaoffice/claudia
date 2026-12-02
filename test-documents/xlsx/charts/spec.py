"""Two bar charts LibreOffice saved into an xlsx (a titled one over the columns of a table, one over its rows),
each a ``chartN.xml`` in the drawing of the data sheet, pinned by two cells. Both come in as charts with a floating
object. One is moved and resized, one is added; the chart nobody touched comes back byte for byte (D463)."""

from __future__ import annotations

from dataclasses import replace

from claudia_computes import CellAnchor, ChartSpec, ObjectBody, SheetId, VisualObject, WorkbookModel
from claudia_computes.testing import a_chart
from claudia_test_documents.case import Case

DATA = SheetId("s1")


def import_checks(model: WorkbookModel) -> None:
    first, second = model.charts["c1"], model.charts["c2"]
    assert isinstance(first, ChartSpec) and isinstance(second, ChartSpec)
    assert first == a_chart(first.id, range=first.subplot.source.range, title="Sales", x_title="Region", y_title="Euro")
    assert (second.subplot.source.series_in, second.legend) == ("rows", False)
    assert model.objects["o1"].anchor == CellAnchor(DATA, 6, 1)
    assert model.objects["o2"].anchor == CellAnchor(DATA, 6, 8)
    # (the size LibreOffice states for the frame, not the one the cells it reaches would have in Claudia)
    assert (model.objects["o1"].body.w, model.objects["o1"].body.h) == (480, 300)


def modify(model: WorkbookModel) -> WorkbookModel:
    moved = model.objects["o1"]
    model.replace_object(VisualObject(replace(moved.body, w=600, h=240), CellAnchor(DATA, 12, 1)))
    model.charts.define(
        a_chart(
            "c9",
            range=model.charts["c1"].subplot.source.range,
            title="Another",
            x_title="Region",
            y_title="Euro",
            series_in="rows",
        )
    )
    body = ObjectBody("o9", "chart", 300, 200, "plain-image", ref="c9", description="Sales by region")
    model.insert_object(VisualObject(body, CellAnchor(DATA, 20, 1)))
    return model


def after_checks(model: WorkbookModel) -> None:
    assert len(model.objects) == 3
    moved = next(obj for obj in model.objects.values() if obj.body.w == 600)
    assert (moved.anchor, moved.body.h) == (CellAnchor(DATA, 12, 1), 240)
    added = next(obj for obj in model.objects.values() if obj.body.w == 300)
    assert (added.anchor, added.body.description) == (CellAnchor(DATA, 20, 1), "Sales by region")
    assert model.charts[added.body.chart].title == "Another"
    untouched = next(obj for obj in model.objects.values() if obj.anchor == CellAnchor(DATA, 6, 8))
    assert model.charts[untouched.body.chart].subplot.source.series_in == "rows"


CASE = Case(
    import_checks=import_checks,
    modify=modify,
    after_checks=after_checks,
    preserve_parts=["xl/charts/chart1.xml", "xl/charts/chart2.xml"],
)
