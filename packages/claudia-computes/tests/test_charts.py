"""Charts (E6.6): a chart definition shared through ``claudia_core`` (E10.16), shown as a tab, a floating
object, or both at once from the very same definition — mirroring how two image objects may share one asset."""

import pytest
from conftest import S1, add, chart_object, chart_spec, image_asset, image_object, put_chart_spec, reopen

from claudia_computes import (
    AddSheet,
    CellRef,
    ChartError,
    ChartSource,
    ChartSpec,
    DeleteRows,
    InsertRows,
    NamedRange,
    RangeRef,
    RemoveObject,
    RemoveSheet,
    Sheet,
    SheetId,
    Structure,
    Subplot,
    WorkbookModel,
)
from claudia_computes.events import ObjectsChanged
from claudia_computes.names import key_of
from claudia_computes.testing import a_chart, chart_definition
from claudia_core import AssetsChanged, Batch, DefineAsset, Document, ForgetAsset, MemoryStore, UpdateAsset, encode


def collect(doc):
    seen = []
    doc.subscribe(seen.append)
    return seen


# -- ChartSpec itself: a self-contained format, same spirit as ShapeDefinition ---------------------------------
def test_a_chart_definition_round_trips_through_plain_data():
    spec = chart_spec(title="Revenue", legend=False)
    assert ChartSpec.from_data(spec.to_data()) == spec


def subplot_data(**changes) -> dict:
    return {**chart_spec().subplot.to_data(), **changes}


def source_data(**changes) -> dict:
    return {**chart_spec().subplot.source.to_data(), **changes}


def test_a_chart_definition_defaults_to_a_header_row_but_may_say_it_has_none():
    assert chart_spec().subplot.source.header_row is True  # the old, implied behaviour stays the default
    turned_off = chart_spec(header_row=False)
    assert ChartSpec.from_data(turned_off.to_data()) == turned_off
    assert ChartSource.from_data(source_data(header_row=False)) == turned_off.subplot.source
    with pytest.raises(ChartError, match="header_row"):
        ChartSource.from_data(source_data(header_row="no"))


def test_a_chart_definition_needs_a_known_kind():
    with pytest.raises(ChartError, match="kind"):
        Subplot.from_data(subplot_data(kind="pie"))  # not yet a kind this version offers


def test_a_chart_definitions_range_must_name_its_sheet():
    """Unlike a formula, a definition has no "current sheet" to default to: it may be shown from elsewhere
    entirely, or from no sheet at all (a slide), so its range always says which sheet it reads."""
    homeless = RangeRef(CellRef(0, 0, None), CellRef(2, 1, None))
    with pytest.raises(ChartError, match="name its sheet"):
        ChartSource.from_data(source_data(range=homeless.to_dict()))


def test_a_chart_definition_rejects_unknown_keys_and_a_wrong_format():
    data = chart_spec().to_data()
    with pytest.raises(ChartError, match="unknown key"):
        ChartSpec.from_data({**data, "surprise": True})
    with pytest.raises(ChartError, match="unknown key"):
        Subplot.from_data(subplot_data(options={"shadow": True}))
    with pytest.raises(ChartError, match="unknown key"):
        Subplot.from_data(subplot_data(axis_titles={"z": "Depth"}))
    with pytest.raises(ChartError, match="gridlines"):
        Subplot.from_data(subplot_data(options={"gridlines": "yes"}))
    with pytest.raises(ChartError, match="format"):
        ChartSpec.from_data({**data, "format": 1})


def test_a_chart_has_one_subplot_whose_channels_are_inferred():
    data = chart_spec().to_data()
    for wrong in ([], data["subplots"] * 2, "one"):
        with pytest.raises(ChartError, match="subplots"):
            ChartSpec.from_data({**data, "subplots": wrong})
    with pytest.raises(ChartError, match="channels"):
        Subplot.from_data(subplot_data(channels={"value": 1}))


def test_a_draft_has_the_figure_the_chart_will_have_and_leaves_no_trace(doc):
    draft = chart_definition(range=chart_spec().subplot.source.to_data()["range"], title="Sales")
    figure = doc.model.draft_figure(draft)
    assert not list(doc.model.charts.values())
    put_chart_spec(doc, title="Sales")
    assert figure == doc.model.chart_figure("c1")


# -- the model is the one door a definition's own geometry enters through ---------------------------------------
def test_a_chart_definition_needs_a_sheet_this_document_actually_has(doc):
    spec = chart_spec(sheet="nope")
    with pytest.raises(ValueError, match="does not know the sheet"):
        doc.execute(DefineAsset("chart", spec.to_data()), author="ana")


def test_a_chart_definitions_range_must_fit_inside_the_sheet(doc):
    from claudia_computes.model import MAX_COLS, MAX_ROWS

    spec = chart_spec(first=(0, 0), last=(MAX_ROWS, 0))  # one row past the edge
    with pytest.raises(ValueError, match="inside the sheet"):
        doc.execute(DefineAsset("chart", spec.to_data()), author="ana")
    spec = chart_spec(first=(0, 0), last=(0, MAX_COLS))
    with pytest.raises(ValueError, match="inside the sheet"):
        doc.execute(DefineAsset("chart", spec.to_data()), author="ana")


# -- the whole story: define, place as a floating object, move, remove, undo ------------------------------------
def test_a_chart_is_added_with_its_definition_and_undo_takes_both_away(doc):
    spec = put_chart_spec(doc)
    doc.execute(add(chart_object(spec_id=spec.id)), author="ana")
    assert doc.model.get_object("d1").body.chart == spec.id
    doc.undo("ana")  # the object
    doc.undo("ana")  # the definition
    assert doc.model.objects == {} and doc.model.charts == {}


def test_a_chart_object_needs_no_shape_or_image_and_keeps_no_fixed_aspect(doc):
    put_chart_spec(doc)
    doc.execute(add(chart_object(w=400, h=100)), author="ana")  # any size above the minimum is fine
    doc.execute(add(chart_object("d2", w=50, h=900)), author="ana")


def test_a_chart_object_needs_a_known_definition(doc):
    with pytest.raises(ValueError, match="does not know the chart"):
        doc.execute(add(chart_object(spec_id="ghost")), author="ana")


def test_a_chart_object_cannot_point_at_a_shape_and_an_image_object_not_at_a_chart(doc):
    """One ``ref`` serves every kind, and the kind says where it is looked up: another kind's id finds nothing."""
    put_chart_spec(doc)
    with pytest.raises(ValueError, match="does not know the chart 'circle'"):
        doc.execute(add(chart_object(spec_id="circle")), author="ana")
    asset = image_asset()
    doc.execute(DefineAsset("image", asset.to_data()), author="ana")
    bad = image_object(asset=asset, ref="c1")
    with pytest.raises(ValueError, match="does not know the image 'c1'"):
        doc.execute(add(bad), author="ana")


# -- what forget_chart and define_chart refuse ---------------------------------------------------------------
def test_a_chart_in_use_cannot_be_forgotten_and_one_that_exists_cannot_be_defined_again(doc):
    spec = put_chart_spec(doc)
    doc.execute(add(chart_object(spec_id=spec.id)), author="ana")
    with pytest.raises(ValueError, match="in use"):
        doc.execute(ForgetAsset("chart", spec.id), author="ana")
    with pytest.raises(ValueError, match="already"):
        doc.execute(DefineAsset("chart", spec.to_data()), author="ana")
    doc.execute(RemoveObject("d1"), author="ana")
    doc.execute(ForgetAsset("chart", spec.id), author="ana")
    assert doc.model.charts == {}


# -- editing a chart in place: the one way its content ever changes --------------------------------------------
def test_updating_a_chart_changes_it_in_place_for_every_user_and_undo_restores_it(doc):
    spec = put_chart_spec(doc, title="Before")
    doc.execute(add(chart_object(spec_id=spec.id)), author="ana")
    changed = spec.to_data() | {"title": "After"}
    doc.execute(UpdateAsset("chart", spec.id, changed), author="ana")
    assert doc.model.charts[spec.id].title == "After"
    doc.undo("ana")
    assert doc.model.charts[spec.id].title == "Before"


def test_updating_a_chart_cannot_change_its_id(doc):
    spec = put_chart_spec(doc)
    with pytest.raises(ValueError, match="cannot change its id"):
        doc.execute(UpdateAsset("chart", spec.id, chart_spec("other").to_data()), author="ana")


# -- a sheet a chart still reads from cannot be removed -----------------------------------------------------------
def test_a_sheet_a_charts_range_still_reads_from_cannot_be_removed(doc):
    doc.execute(AddSheet("s2", "Sheet2"), author="ana")
    put_chart_spec(doc, sheet="s2")
    with pytest.raises(ValueError, match="still has the data of the chart"):
        doc.execute(RemoveSheet("s2"), author="ana")
    doc.execute(RemoveSheet(S1), author="ana")  # a different sheet: nothing stops this


def test_removing_a_sheet_removes_its_chart_objects_but_not_their_definitions(doc):
    spec = put_chart_spec(doc)  # the definition's range is on S1, same as the object
    doc.execute(AddSheet("s2", "Sheet2"), author="ana")
    doc.execute(add(chart_object(sheet="s2", spec_id=spec.id)), author="ana")
    with pytest.raises(ValueError, match="still has the data of the chart"):
        doc.execute(RemoveSheet(S1), author="ana")  # the definition's own range is still here
    doc.execute(RemoveSheet("s2"), author="ana")  # only the floating object sat here
    assert doc.model.objects == {}
    assert spec.id in doc.model.charts


# -- views are told ------------------------------------------------------------------------------------------------
def test_views_hear_about_charts(doc):
    seen = collect(doc)
    spec = chart_spec()
    doc.execute(DefineAsset("chart", spec.to_data()), author="ana")
    changed = [e for e in seen if (isinstance(e, AssetsChanged) and e.kind.name == "chart")]
    assert changed[0].to_data() == {"type": "chart", "id": spec.id, "definition": spec.to_data()}
    doc.execute(ForgetAsset("chart", spec.id), author="ana")
    assert [e for e in seen if (isinstance(e, AssetsChanged) and e.kind.name == "chart")][-1].to_data() == {
        "type": "chart",
        "id": spec.id,
        "definition": None,
    }


def test_adding_a_chart_object_emits_objects_changed(doc):
    seen = collect(doc)
    spec = put_chart_spec(doc)
    doc.execute(add(chart_object(spec_id=spec.id)), author="ana")
    told = next(e for e in seen if isinstance(e, ObjectsChanged) and e.changed)
    assert told.changed[0].body.kind == "chart"


# -- the history reads like sentences -------------------------------------------------------------------------
def test_the_history_has_a_sentence_for_a_chart_object():
    spec = chart_spec()
    obj = chart_object(spec_id=spec.id)
    assert add(obj).label == "Add chart"
    assert add(obj).summary == "Added a chart"


# -- documents are forever: schema, round trips, snapshots -----------------------------------------------------
def test_command_data_round_trips_for_charts():
    spec = chart_spec()
    obj = chart_object(spec_id=spec.id)
    core_commands = (DefineAsset("chart", spec.to_data()), ForgetAsset("chart", spec.id), add(obj))
    for command in core_commands:
        # Chart definitions are shared by all three apps, so their commands are namespaced ``core.`` (E10.16).
        assert command.kind.startswith("core.")
        assert WorkbookModel.registry.decode(encode(command)) == command


def test_every_chart_command_survives_the_log_and_a_model_survives_its_snapshot(doc):
    spec = put_chart_spec(doc)
    doc.execute(add(chart_object(spec_id=spec.id)), author="ana")
    assert reopen(doc).model.serialize() == doc.model.serialize()
    assert WorkbookModel.restore(doc.model.serialize()).serialize() == doc.model.serialize()


def test_equal_states_serialize_equally_with_a_shared_definition_whatever_order(doc):
    spec = put_chart_spec(doc)
    doc.execute(add(chart_object("d1", spec_id=spec.id)), author="ana")
    other = Document(WorkbookModel(), store=MemoryStore())
    other.execute(AddSheet(S1, "Sheet1"), author="x")
    other.execute(Batch((DefineAsset("chart", spec.to_data()), add(chart_object("d1", spec_id=spec.id)))), author="x")
    assert other.model.serialize() == doc.model.serialize()


# -- a chart's range is frozen, the same policy an object's anchor already has (an open decision, not a bug) ----
def test_a_charts_range_does_not_follow_a_structural_edit():
    """Documented, not (yet) resolved (see ``charts.py``): unlike a formula, inserting or deleting rows above a
    chart's range leaves the range exactly as it was typed, even though the data it named has since moved."""
    doc = Document(WorkbookModel(), store=MemoryStore())
    doc.execute(AddSheet(S1, "Sheet1"), author="ana")
    spec = put_chart_spec(doc, first=(5, 0), last=(7, 1))
    doc.execute(Structure(InsertRows(S1, 0, 3)), author="ana")
    assert doc.model.charts[spec.id].subplot.source.range.to_dict() == spec.subplot.source.range.to_dict()
    doc.execute(Structure(DeleteRows(S1, 0, 3)), author="ana")
    assert doc.model.charts[spec.id].subplot.source.range.to_dict() == spec.subplot.source.range.to_dict()


def test_a_charts_range_may_end_up_pointing_at_rows_that_no_longer_exist():
    """A consequence of the policy above, called out explicitly rather than silently tolerated: deleting the
    rows a chart's range named leaves the range as it was, now describing cells that are gone."""
    doc = Document(WorkbookModel(), store=MemoryStore())
    doc.execute(AddSheet(S1, "Sheet1"), author="ana")
    spec = put_chart_spec(doc, first=(0, 0), last=(2, 1))
    doc.execute(Structure(DeleteRows(S1, 0, 5)), author="ana")
    assert doc.model.charts[spec.id].subplot.source.range.to_dict() == spec.subplot.source.range.to_dict()
    assert doc.model.sheet(SheetId(S1)).rows_used == 0  # the sheet itself is now empty where the range still points


# -- the cells a chart reads, for the writers of files (D462) --------------------------------------------------
def test_a_chart_says_which_cells_it_reads_now():
    model = WorkbookModel()
    model.add_sheet(Sheet(SheetId(S1), "Data"), None)
    model.charts.define(chart_spec("c1", first=(0, 0), last=(3, 2), header_row=False))
    cells = model.chart_cells("c1")
    assert cells is not None
    assert (cells[0].sheet, cells[0].first, cells[0].last, cells[1]) == (
        SheetId(S1),
        CellRef(0, 0, SheetId(S1)),
        CellRef(3, 2, SheetId(S1)),
        False,
    )


def test_a_chart_that_follows_a_name_says_the_cells_the_name_is_today_and_none_when_it_is_gone():
    model = WorkbookModel()
    model.add_sheet(Sheet(SheetId(S1), "Data"), None)
    model.names.put(
        NamedRange("Sales", None, RangeRef(CellRef(1, 1, SheetId(S1)), CellRef(4, 2, SheetId(S1))), header=True)
    )
    model.charts.define(a_chart(source="Sales"))
    cells = model.chart_cells("c1")
    assert cells is not None and (cells[0].first, cells[0].last, cells[1]) == (
        CellRef(1, 1, SheetId(S1)),
        CellRef(4, 2, SheetId(S1)),
        True,
    )
    model.names.put(None, key_of(None, "Sales"))
    assert model.chart_cells("c1") is None
