"""Series colours follow their cells (E6.33 slice C, D1926): a style deleted while a name cell has it leaves the chart
what the deletion leaves the cell. Nothing of the colours is stored, so the chart needs nothing of its own."""

from __future__ import annotations

import pytest

from claudia_computes import AddSheet, WorkbookModel
from claudia_computes.chart_colours import SERIES_COLOURS
from claudia_computes.testing import chart_definition
from claudia_core import CreateStyle, Document, MemoryStore, StyleDef
from claudia_server.apps.computes.methods import computes_methods
from claudia_server.auth import Account
from claudia_server.protocol import Context, Limits, answered

ANN = Account("ann", "owner")
GREEN, RED = "#2E7D32", "#C62828"
ROWS = [["Region", "Revenue", "Cost"], ["East", "300", "200"], ["West", "180", "120"]]


def call(doc, name, params=None):
    ctx = Context(doc, ANN, Limits(), users=lambda: ["ann"], lock_seconds=30.0)
    return answered(computes_methods.dispatch(ctx, name, params))


@pytest.fixture
def book():
    doc = Document(WorkbookModel(), store=MemoryStore())
    doc.execute(AddSheet("s1", "Sheet1"), author="ann")
    for style_id, name, colour in (("money-in", "Money in", GREEN), ("money-out", "Money out", RED)):
        doc.execute(CreateStyle(StyleDef(style_id, name, "", "body-text", {"background-color": colour})), author="ann")
    typed = [{"row": r, "col": c, "input": v} for r, line in enumerate(ROWS) for c, v in enumerate(line)]
    call(doc, "set_cells", {"sheet": "s1", "cells": typed})
    call(doc, "apply_style", {"targets": [{"sheet": "s1", "range": [0, 1, 0, 1]}], "style": "money-in"})
    where = {"first": {"row": 0, "col": 0, "sheet": "s1"}, "last": {"row": 2, "col": 2, "sheet": "s1"}}
    place = {"sheet": "s1", "row": 5, "col": 1, "w": 300, "h": 200}
    made = call(doc, "insert_chart", {"definition": chart_definition(range=where), "show_as": "sheet", "place": place})
    doc.chart = made["chart"]
    return doc


def revenue(doc) -> str:
    figure = call(doc, "chart_figure", {"chart": doc.chart})["figure"]
    return next(one["marker"]["color"] for one in figure["data"] if one["name"] == "Revenue")


@pytest.mark.parametrize(
    ("how", "target", "colour"),
    [("assign", "body-text", SERIES_COLOURS[0]), ("assign", "money-out", RED), ("rebase", "body-text", GREEN)],
    ids=["a built-in style in its place", "another style in its place", "kept as it looks"],
)
def test_a_style_deleted_while_a_name_cell_has_it(book, how, target, colour):
    assert revenue(book) == GREEN
    call(book, "delete_style", {"style": "money-in", "how": how, "target": target})
    assert revenue(book) == colour
