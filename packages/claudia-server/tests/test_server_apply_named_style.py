"""A cell whose text is the name of a style offers to apply it (E6.33 slice C, D1927): `apply_named_style` and what
the model says a cell's text names. The client offers the entry by the same rule; the server decides."""

from __future__ import annotations

import pytest

from claudia_computes import AddSheet, WorkbookModel
from claudia_core import CreateStyle, Document, MemoryStore, StyleDef
from claudia_server.apps.computes.methods import computes_methods
from claudia_server.auth import Account
from claudia_server.protocol import Context, Limits, RequestError, answered

ANN = Account("ann", "owner")
VERA = Account("vera", "viewer")


@pytest.fixture
def book():
    doc = Document(WorkbookModel(), store=MemoryStore())
    doc.execute(AddSheet("s1", "Sheet1"), author="ann")
    doc.execute(
        CreateStyle(StyleDef("revenue", "Revenue", "", "body-text", {"background-color": "#2E7D32"})), author="ann"
    )
    call(doc, "set_cells", {"sheet": "s1", "cells": [{"row": 0, "col": 1, "input": "Revenue"}]})
    return doc


def call(doc, name, params=None, account=ANN):
    ctx = Context(doc, account, Limits(), users=lambda: ["ann", "vera"], lock_seconds=30.0)
    return answered(computes_methods.dispatch(ctx, name, params))


def styles_of(doc, row: int = 0, col: int = 1) -> dict[str, str]:
    found = call(doc, "cell_style_at", {"sheet": "s1", "row": row, "col": col})
    return {slot: one["style"] for slot, one in found.items()}


def named(doc, row: int = 0, col: int = 1):
    found = doc.model.style_named_at("s1", row, col)
    return None if found is None else found.name


def test_a_header_named_like_a_style_gets_it_in_one_step_named_in_the_history(book):
    assert named(book) == "Revenue"
    call(book, "apply_named_style", {"sheet": "s1", "row": 0, "col": 1})
    assert styles_of(book) == {"box": "revenue", "words": "revenue"}
    assert book.history_for("ann").undo_label == "Apply style “Revenue”"
    book.undo("ann")
    assert styles_of(book) == {"box": "body-text", "words": "body-text"}


def test_case_and_spaces_are_compared_as_for_style_names(book):
    call(book, "set_cells", {"sheet": "s1", "cells": [{"row": 0, "col": 4, "input": "  revenue "}]})
    assert named(book, 0, 4) == "Revenue"


def test_not_for_a_built_in_style_a_hidden_one_or_one_the_cell_has(book):
    call(book, "set_cells", {"sheet": "s1", "cells": [{"row": 0, "col": 4, "input": "Header"}]})
    assert named(book, 0, 4) is None
    call(book, "apply_named_style", {"sheet": "s1", "row": 0, "col": 1})
    assert named(book) is None
    book.execute(CreateStyle(StyleDef("secret", "Secret", "", "body-text", {}, hidden=True)), author="ann")
    call(book, "set_cells", {"sheet": "s1", "cells": [{"row": 0, "col": 5, "input": "Secret"}]})
    assert named(book, 0, 5) is None
    with pytest.raises(RequestError):
        call(book, "apply_named_style", {"sheet": "s1", "row": 0, "col": 5})


def test_a_number_or_an_empty_cell_names_no_style(book):
    call(book, "set_cells", {"sheet": "s1", "cells": [{"row": 1, "col": 1, "input": "12"}]})
    assert named(book, 1, 1) is None and named(book, 9, 9) is None


def test_a_cell_of_a_sql_result_is_offered_it_as_any_other(book):
    call(book, "set_cells", {"sheet": "s1", "cells": [{"row": 1, "col": 1, "input": "300"}]})
    where = {"sheet": "s1", "row0": 0, "col0": 1, "row1": 1, "col1": 1}
    call(book, "define_name", {"definition": {"name": "Sales", "range": where, "header": True}})
    query = {"row": 5, "col": 0, "input": '=SQL("SELECT Revenue FROM Sales")'}
    call(book, "set_cells", {"sheet": "s1", "cells": [query]})
    assert named(book, 5, 0) == "Revenue"
    call(book, "apply_named_style", {"sheet": "s1", "row": 5, "col": 0})
    assert styles_of(book, 5, 0)["box"] == "revenue"


def test_a_viewer_may_not(book):
    with pytest.raises(RequestError):
        call(book, "apply_named_style", {"sheet": "s1", "row": 0, "col": 1}, account=VERA)


def test_a_box_style_is_offered_and_fills_the_box_only(book):
    """A cell's box takes a box style (D305, D316), and its background colours a series: it is offered, and goes into
    the one slot that takes it."""
    book.execute(
        CreateStyle(StyleDef("band", "Band", "", None, {"background-color": "#C62828"}, kind="box")), author="ann"
    )
    call(book, "set_cells", {"sheet": "s1", "cells": [{"row": 0, "col": 6, "input": "Band"}]})
    assert named(book, 0, 6) == "Band"
    call(book, "apply_named_style", {"sheet": "s1", "row": 0, "col": 6})
    assert styles_of(book, 0, 6) == {"box": "band", "words": "body-text"}
    assert named(book, 0, 6) is None


def test_an_outline_style_is_not_offered(book):
    """No slot of a cell takes a shape's outline style (D305)."""
    book.execute(CreateStyle(StyleDef("rim", "Rim", "", None, {"stroke": "#C62828"}, kind="outline")), author="ann")
    call(book, "set_cells", {"sheet": "s1", "cells": [{"row": 0, "col": 7, "input": "Rim"}]})
    assert named(book, 0, 7) is None
    with pytest.raises(RequestError):
        call(book, "apply_named_style", {"sheet": "s1", "row": 0, "col": 7})
