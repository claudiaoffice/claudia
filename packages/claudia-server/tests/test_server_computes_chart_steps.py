"""A chart becomes a slide on the wire (E6.31 step 3, D1475): `insert_chart` makes a chart with its definition in one
step, on a new slide, on the slide shown or on a sheet; `move_to_slide` puts a chart of a sheet on a new slide,
`move_to_sheet` a chart of a slide beside its cells (D1867); `remove_object` takes a chart's definition and an emptied
slide along. A slide made for a chart is the next free "Slide n" in the language of the one who asked, and the chart
keeps its name."""

import pytest
from test_server_computes import BEN, VERA, call, typed

from claudia_computes import AddSheet, DefineName, NamedRange, NumberFormat, SetCellStyle, SheetId, WorkbookModel
from claudia_computes.names import id_of
from claudia_computes.testing import chart_definition
from claudia_core import SLIDE_HEIGHT, SLIDE_WIDTH, Document, MemoryStore, ObjectSet, StyleDef
from claudia_server.protocol import RequestError


def _ref(row: int, col: int) -> dict:
    return {"row": row, "col": col, "sheet": "s1", "row_abs": False, "col_abs": False}


BAR = chart_definition(range={"first": _ref(0, 0), "last": _ref(3, 1)}, series_in="columns", title="Sales")


@pytest.fixture
def book():
    doc = Document(WorkbookModel(), store=MemoryStore())
    doc.execute(AddSheet("s1", "Sheet1"), author="ann")
    doc.execute(AddSheet("s2", "Costs"), author="ann")
    typed(doc, "s1", [(0, 0, "Region"), (0, 1, "Amount"), (1, 0, "East"), (1, 1, "300"), (2, 0, "West")])
    return doc


def tab_names(doc) -> list[tuple[str, str]]:
    return [(tab["kind"], tab["name"]) for tab in call(doc, "tabs")]


def as_slide(doc, name="Sales", after="s1", **kw):
    params = {"definition": BAR, "show_as": "slide", "name": name, "place": {"after": after}}
    return call(doc, "insert_chart", params, **kw)


def on_sheet(doc, name="Sales"):
    place = {"sheet": "s1", "row": 5, "col": 1, "w": 480, "h": 300}
    return call(doc, "insert_chart", {"definition": BAR, "show_as": "sheet", "name": name, "place": place})


def frame_of(doc, slide, object_id):
    (obj,) = [o for o in call(doc, "slide", {"slide": slide})["objects"] if o["id"] == object_id]
    return obj["anchor"]["x"], obj["anchor"]["y"], obj["w"], obj["h"]


# -- insert_chart -----------------------------------------------------------------------------------------------------
def test_a_chart_as_a_slide_is_slide_1_right_after_the_tab_and_the_chart_keeps_its_name(book):
    made = as_slide(book)
    assert tab_names(book) == [("sheet", "Sheet1"), ("slide", "Slide 1"), ("sheet", "Costs")]
    assert frame_of(book, made["slide"], made["object"]) == (0, 0, SLIDE_WIDTH, SLIDE_HEIGHT)
    assert call(book, "thing_details", {"id": made["object"]})["name"] == "Sales"


def test_the_slide_is_called_in_the_language_of_the_one_who_asked(book):
    as_slide(book, locale="de")
    assert ("slide", "Folie 1") in tab_names(book)


def test_one_undo_takes_the_slide_the_chart_and_its_definition_away(book):
    as_slide(book)
    book.undo("ann")
    assert tab_names(book) == [("sheet", "Sheet1"), ("sheet", "Costs")]
    assert call(book, "charts") == []


def test_a_second_chart_goes_on_the_slide_shown(book):
    made = as_slide(book)
    params = {"definition": BAR, "show_as": "on_slide", "name": "Sales 2", "place": {"slide": made["slide"]}}
    second = call(book, "insert_chart", params)
    assert second["slide"] == made["slide"]
    assert frame_of(book, made["slide"], second["object"]) == (
        SLIDE_WIDTH // 4,
        SLIDE_HEIGHT // 4,
        SLIDE_WIDTH // 2,
        SLIDE_HEIGHT // 2,
    )
    assert len(tab_names(book)) == 3


def test_a_chart_floats_on_a_sheet_with_a_definition_of_its_own(book):
    first, second = on_sheet(book, "One"), on_sheet(book, "Two")
    objects = {o["id"]: o for o in call(book, "objects", {"sheet": "s1"})["objects"]}
    assert objects[first["object"]]["ref"] != objects[second["object"]]["ref"]
    assert len(call(book, "charts")) == 2


def test_without_a_name_the_chart_is_the_next_free_chart_n(book):
    made = call(book, "insert_chart", {"definition": BAR, "show_as": "slide", "place": {"after": "s1"}})
    assert call(book, "thing_details", {"id": made["object"]})["name"] == "Chart 1"
    assert call(book, "free_name", {"kind": "chart"}) == {"name": "Chart 2"}
    assert call(book, "free_name", {"kind": "chart"}, locale="de") == {"name": "Diagramm 1"}  # (another word)


def test_a_name_another_thing_has_is_refused_and_nothing_is_made(book):
    with pytest.raises(RequestError, match="There is already a sheet called “Costs”"):
        as_slide(book, name="costs")
    assert len(tab_names(book)) == 2 and call(book, "charts") == []


@pytest.mark.parametrize(
    "show_as, place",
    [
        ("tab", {"after": "s1"}),
        ("slide", {"after": "nowhere"}),
        ("slide", {}),
        ("on_slide", {"slide": "s1"}),
        ("sheet", {"sheet": "nowhere", "row": 0, "col": 0, "w": 100, "h": 100}),
        ("sheet", {"sheet": "s1", "row": -1, "col": 0, "w": 100, "h": 100}),
        ("sheet", {"sheet": "s1", "row": 0, "col": 0}),
    ],
)
def test_a_place_that_does_not_fit_what_the_chart_is_shown_as_is_refused(book, show_as, place):
    with pytest.raises(RequestError):
        call(book, "insert_chart", {"definition": BAR, "show_as": show_as, "place": place})


def test_a_viewer_inserts_no_chart(book):
    with pytest.raises(RequestError, match="editor role"):
        as_slide(book, account=VERA)


# -- move_to_slide ----------------------------------------------------------------------------------------------------
def test_a_chart_of_a_sheet_moves_to_a_new_slide_after_its_sheet(book):
    made = on_sheet(book)
    moved = call(book, "move_to_slide", {"object": made["object"]})
    assert tab_names(book) == [("sheet", "Sheet1"), ("slide", "Slide 1"), ("sheet", "Costs")]
    assert frame_of(book, moved["slide"], made["object"]) == (0, 0, SLIDE_WIDTH, SLIDE_HEIGHT)
    assert call(book, "objects", {"sheet": "s1"})["objects"] == []
    assert call(book, "thing_details", {"id": made["object"]})["name"] == "Sales"
    book.undo("ann")
    assert [o["id"] for o in call(book, "objects", {"sheet": "s1"})["objects"]] == [made["object"]]
    assert len(tab_names(book)) == 2


def test_only_a_chart_on_a_sheet_moves_to_a_slide(book):
    made = as_slide(book)
    with pytest.raises(RequestError, match="on a sheet"):
        call(book, "move_to_slide", {"object": made["object"]})


def test_a_viewer_moves_no_chart(book):
    made = on_sheet(book)
    with pytest.raises(RequestError, match="editor role"):
        call(book, "move_to_slide", {"object": made["object"]}, account=VERA)


# -- move_to_sheet ----------------------------------------------------------------------------------------------------
def test_a_chart_of_a_slide_moves_beside_its_cells_and_the_empty_slide_goes(book):
    made = as_slide(book, after="s2")
    moved = call(book, "move_to_sheet", {"object": made["object"]})
    assert moved["sheet"] == "s1"
    assert tab_names(book) == [("sheet", "Sheet1"), ("sheet", "Costs")]
    (chart,) = call(book, "objects", {"sheet": "s1"})["objects"]
    assert (chart["anchor"]["row"], chart["anchor"]["col"], chart["w"], chart["h"]) == (0, 3, 480, 300)
    assert chart["name"] == "Sales" and chart["ref"] == made["chart"]
    book.undo("ann")
    assert frame_of(book, made["slide"], made["object"]) == (0, 0, SLIDE_WIDTH, SLIDE_HEIGHT)
    assert tab_names(book) == [("sheet", "Sheet1"), ("sheet", "Costs"), ("slide", "Slide 1")]


def test_only_a_chart_on_a_slide_moves_to_a_sheet(book):
    made = on_sheet(book)
    for wrong in (made["object"], "nothing"):
        with pytest.raises(RequestError) as refused:
            call(book, "move_to_sheet", {"object": wrong})
        assert refused.value.code == "command_error"


def test_a_viewer_moves_no_chart_to_a_sheet(book):
    made = as_slide(book)
    with pytest.raises(RequestError, match="editor role"):
        call(book, "move_to_sheet", {"object": made["object"]}, account=VERA)


def test_a_chart_a_colleague_holds_is_not_moved(book):
    made = as_slide(book)
    book.lock("ben", [ObjectSet(made["slide"], frozenset({made["object"]}))], 60)
    with pytest.raises(RequestError, match="ben is working there") as refused:
        call(book, "move_to_sheet", {"object": made["object"]})
    assert refused.value.code == "locked"
    assert ("slide", "Slide 1") in tab_names(book)


# -- remove_object ----------------------------------------------------------------------------------------------------
def test_removing_the_last_chart_of_a_slide_takes_the_slide_and_the_definition_along(book):
    made = as_slide(book)
    call(book, "remove_object", {"id": made["object"]})
    assert tab_names(book) == [("sheet", "Sheet1"), ("sheet", "Costs")]
    assert call(book, "charts") == []
    book.undo("ann")
    assert ("slide", "Slide 1") in tab_names(book)


def test_removing_a_chart_on_a_sheet_forgets_its_definition(book):
    made = on_sheet(book)
    call(book, "remove_object", {"id": made["object"]})
    assert call(book, "charts") == []


# -- the chart tab and the old chart names are gone (D1475, D1476) --------------------------------------------------
@pytest.mark.parametrize("method", ["add_chart", "remove_chart", "add_diagram_object", "define_diagram", "diagrams"])
def test_the_methods_of_the_chart_tab_and_the_old_chart_names_are_gone(book, method):
    with pytest.raises(RequestError, match="unknown|method"):
        call(book, method, {})


# -- update_chart (D1876) and what a preview reads (E6.33 slice A) ---------------------------------------------------
def definition_of(doc, chart) -> dict:
    (found,) = [one for one in call(doc, "charts") if one["id"] == chart]
    return {key: found[key] for key in ("title", "legend", "subplots")}


def test_a_chart_is_changed_and_named_in_one_step(book):
    made = on_sheet(book)
    was = definition_of(book, made["chart"])
    new = {**was, "title": "By region", "legend": False}
    call(book, "update_chart", {"id": made["chart"], "definition": new, "was": was, "name": "Regions"})
    assert definition_of(book, made["chart"]) == new
    assert call(book, "thing_details", {"id": made["object"]})["name"] == "Regions"
    book.undo("ann")
    assert definition_of(book, made["chart"]) == was
    assert call(book, "thing_details", {"id": made["object"]})["name"] == "Sales"


def test_a_change_of_a_chart_that_somebody_else_changed_is_refused(book):
    """The later of two changes won, unseen."""
    made = on_sheet(book)
    was = definition_of(book, made["chart"])
    call(book, "update_chart", {"id": made["chart"], "definition": {**was, "title": "Theirs"}, "was": was}, BEN)
    with pytest.raises(RequestError) as caught:
        call(book, "update_chart", {"id": made["chart"], "definition": {**was, "title": "Mine"}, "was": was})
    assert (caught.value.code, caught.value.detail) == ("conflict", "chart_changed")
    assert definition_of(book, made["chart"])["title"] == "Theirs"
    theirs = definition_of(book, made["chart"])
    call(book, "update_chart", {"id": made["chart"], "definition": {**was, "title": "Mine"}, "was": theirs})
    book.undo("ann")
    assert definition_of(book, made["chart"])["title"] == "Theirs"


def test_a_definition_that_says_less_is_the_one_that_says_the_same(book):
    made = on_sheet(book)
    call(book, "update_chart", {"id": made["chart"], "definition": {**BAR, "title": "T"}, "was": BAR})
    assert definition_of(book, made["chart"])["title"] == "T"


def test_a_chart_with_nothing_to_draw_is_not_inserted_and_one_there_can_still_be_renamed(book):
    texts = chart_definition(range={"first": _ref(0, 0), "last": _ref(3, 0)}, title="T")
    place = {"sheet": "s1", "row": 5, "col": 1, "w": 480, "h": 300}
    typed(book, "s1", [(3, 0, "North")])
    with pytest.raises(RequestError, match="needs a column of numbers"):
        call(book, "insert_chart", {"definition": texts, "show_as": "sheet", "place": place})
    made = on_sheet(book)
    with pytest.raises(RequestError, match="needs a column of numbers"):
        call(book, "update_chart", {"id": made["chart"], "definition": texts})
    call(book, "structure", {"sheet": "s1", "axis": "col", "insert": False, "at": 1, "count": 1})  # the numbers go
    call(
        book, "update_chart", {"id": made["chart"], "definition": {**definition_of(book, made["chart"]), "title": "T"}}
    )
    assert definition_of(book, made["chart"])["title"] == "T"


def test_a_chart_may_be_made_to_read_a_result_that_fails_at_the_moment(book):
    made = on_sheet(book)
    typed(book, "s1", [(0, 6, '=SQL("SELECT nothing FROM nowhere")')])
    book.execute(DefineName(NamedRange("Later", None, header=True, anchor=(SheetId("s1"), 0, 6))), author="ann")
    later = chart_definition(source="Later")
    call(book, "update_chart", {"id": made["chart"], "definition": later})
    assert definition_of(book, made["chart"])["subplots"][0]["source"]["named"] == id_of(None, "Later")
    place = {"sheet": "s1", "row": 5, "col": 1, "w": 480, "h": 300}
    with pytest.raises(RequestError):
        nowhere = chart_definition(source="Nowhere")
        call(book, "insert_chart", {"definition": nowhere, "show_as": "sheet", "place": place})


def test_a_chart_that_gets_a_name_somebody_has_is_not_changed_at_all(book):
    made, other = on_sheet(book), on_sheet(book, name="Other")
    with pytest.raises(RequestError):
        call(book, "update_chart", {"id": made["chart"], "definition": {**BAR, "title": "New"}, "name": "Other"})
    assert definition_of(book, made["chart"])["title"] == "Sales" and other["object"] != made["object"]


def test_a_preview_says_what_it_read(book):
    reading = call(book, "preview_figure", {"draft": BAR})["reading"]
    assert reading == {
        "columns": [
            {"pointer": 0, "name": "Region", "type": "category"},
            {"pointer": 1, "name": "Amount", "type": "number"},
        ],
        "channels": {"category": [0], "value": [1]},
        "left_out": [],
        "axis_titles": {"x": "Region", "y": "Amount"},
        "options": {"gridlines": True},
        "problems": [],
    }


def test_a_preview_says_what_an_automatic_option_is_for_the_chart(book):
    """Names at the ends of lines are on from two series (D1925): the panel shows what the chart does."""
    typed(book, "s1", [(0, 0, "Month"), (0, 1, "East"), (0, 2, "West"), (1, 0, "Jan"), (1, 1, "3"), (1, 2, "4")])

    def names_at_ends(last_col: int) -> bool:
        draft = chart_definition("line", range={"first": _ref(0, 0), "last": _ref(1, last_col)})
        return call(book, "preview_figure", {"draft": draft})["reading"]["options"]["end_names"]

    assert (names_at_ends(1), names_at_ends(2)) == (False, True)


def test_columns_and_rows_without_a_header_go_by_their_place_in_the_readers_language(book):
    cells = {"first": _ref(1, 1), "last": _ref(2, 3)}
    typed(book, "s1", [(1, 2, "7"), (1, 3, "8"), (2, 1, "9")])

    def names(locale="en", **flat):
        reading = call(book, "preview_figure", {"draft": chart_definition(range=cells, **flat)}, locale=locale)[
            "reading"
        ]
        return [column["name"] for column in reading["columns"]]

    assert names(header_row=False) == ["Column B", "Column C", "Column D"]
    assert names("de", header_row=False) == ["Spalte B", "Spalte C", "Spalte D"]
    assert names(header_row=False, series_in="rows") == ["Row 2", "Row 3"]
    cells = {"first": _ref(1, 0), "last": _ref(2, 3)}
    assert names(header_row=False, series_in="rows") == ["East", "West"]


def test_a_preview_says_what_is_wrong_in_the_readers_language(book):
    texts = chart_definition(range={"first": _ref(0, 0), "last": _ref(2, 0)})
    reading = call(book, "preview_figure", {"draft": texts}, locale="de")["reading"]
    assert reading["problems"] == [{"text": "„Wert“ braucht eine Spalte mit Zahlen", "hint": "", "blocks": True}]


def test_each_person_reads_the_dates_of_a_chart_in_her_language(book):
    """The key risk of one figure for all: one person reads a date that another person's cells show in another way."""
    book.model.number_formats.add(NumberFormat("short", "Short date", "m/d/yyyy"))
    book.model.styles.add(StyleDef("day", "Day", "", "body-text", {}, number_format="short"))
    typed(book, "s1", [(0, 0, "Day"), (1, 0, "46082"), (2, 0, "46083"), (3, 0, "46084")])
    book.execute(SetCellStyle.put(SheetId("s1"), "words", (1, 0, 3, 0), "day"), author="ann")
    chart = on_sheet(book)["chart"]

    def x(locale):
        return call(book, "chart_figure", {"chart": chart}, locale=locale)["figure"]["data"][0]["x"][0]

    assert (x("en"), x("de")) == ("3/1/2026", "01.03.2026")
