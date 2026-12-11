"""An undo never overwrites a colleague's work, on slides, layouts and the deck's settings (D46, AR-37): each command
says what it writes and needs (its footprint), and the kernel refuses an undo that would meet a colleague's later step.

Two authors each time: ann's step, ben's step after it, ann's Ctrl+Z."""

import pytest
from conftest import SLIDE, add, move, put, text_box

from claudia_core import (
    Column,
    CreateList,
    DescribeThing,
    InsertText,
    ListDef,
    ListItem,
    ObjectBody,
    PageSetup,
    RenameThing,
    SetColumn,
    SetListItem,
    SetObjectStyle,
    SetParagraphStyle,
    SetTableOptions,
    SetText,
    SlideAnchor,
    TableDef,
    UndoConflict,
    VisualObject,
)
from claudia_creates import (
    AddSlide,
    DefineLayout,
    DescribeLayout,
    HideLayout,
    MoveLayout,
    PrintSetup,
    RemoveSlide,
    RenameLayout,
    SetPlaceholder,
    SetPrintSetup,
    SetSlideLayout,
    SetSlideNotes,
)
from claudia_creates.template import SetTemplate, TemplateInfo


def refused(doc, told: str = "ben") -> None:
    """Ann's undo is refused, and changes nothing. It names ben, or says why it would not run when that is a sentence
    for people (D2261)."""
    before = doc.model.serialize()
    with pytest.raises(UndoConflict, match=told):
        doc.undo("ann")
    assert doc.model.serialize() == before


# -- a slide ann added ----------------------------------------------------------------------------------------------
@pytest.mark.parametrize(
    "colleagues",
    [
        pytest.param(lambda: RenameThing("s2", "Agenda"), id="named it"),
        pytest.param(lambda: SetSlideLayout("s2", "two"), id="put it on a layout"),
    ],
)
def test_taking_back_my_new_slide_is_refused_once_a_colleague_worked_on_it(doc, colleagues):
    doc.execute(DefineLayout("two", "Two"), author="ben")
    doc.execute(AddSlide("s2"), author="ann")
    doc.execute(colleagues(), author="ben")
    refused(doc)
    assert "s2" in doc.model.slides


def test_taking_back_my_new_slide_goes_through_when_a_colleague_worked_on_another(doc):
    doc.execute(AddSlide("s2"), author="ann")
    doc.execute(DescribeThing(SLIDE, "the first"), author="ben")
    doc.undo("ann")
    assert "s2" not in doc.model.slides


def test_my_notes_of_a_slide_a_colleague_took_away_are_not_put_back(doc):
    doc.execute(AddSlide("s2"), author="ben")
    doc.execute(SetSlideNotes("s2", "mine"), author="ann")
    doc.execute(RemoveSlide("s2"), author="ben")
    refused(doc)


def test_undo_of_my_slide_layout_is_refused_when_a_colleague_chose_another(doc):
    doc.execute(DefineLayout("two", "Two"), author="ben")
    doc.execute(SetSlideLayout(SLIDE, "two"), author="ann")
    doc.execute(SetSlideLayout(SLIDE, "basic"), author="ben")
    refused(doc)


def test_undo_of_my_slide_layout_goes_through_when_a_colleague_wrote_notes(doc):
    doc.execute(DefineLayout("two", "Two"), author="ben")
    doc.execute(SetSlideLayout(SLIDE, "two"), author="ann")
    doc.execute(SetSlideNotes(SLIDE, "notes"), author="ben")
    doc.undo("ann")
    assert doc.model.layout_of(SLIDE) == "basic"


# -- a layout ann made or changed -------------------------------------------------------------------------------------
@pytest.mark.parametrize(
    "colleagues",
    [
        pytest.param(lambda: RenameLayout("mine", "Theirs"), id="renamed"),
        pytest.param(lambda: HideLayout("mine", True), id="hid"),
        pytest.param(lambda: DescribeLayout("mine", "Compare two things"), id="described"),
        pytest.param(lambda: MoveLayout("mine", 0), id="moved"),
        pytest.param(lambda: add(text_box("ph", slide="mine", purpose="Title")), id="put a placeholder on"),
        pytest.param(lambda: SetSlideLayout(SLIDE, "mine"), id="put a slide on"),
    ],
)
def test_taking_back_my_new_layout_is_refused_once_a_colleague_worked_on_it(doc, colleagues):
    doc.execute(DefineLayout("mine", "Mine"), author="ann")
    doc.execute(colleagues(), author="ben")
    refused(doc, told="ben|a slide still follows this layout")
    assert "mine" in doc.model.layouts


@pytest.mark.parametrize(
    ("mine", "theirs"),
    [
        pytest.param(RenameLayout("l1", "Ann's"), RenameLayout("l1", "Ben's"), id="names"),
        pytest.param(HideLayout("l1", True), HideLayout("l1", False), id="hidden"),
        pytest.param(DescribeLayout("l1", "Ann's"), DescribeLayout("l1", "Ben's"), id="purposes"),
        pytest.param(MoveLayout("l1", 0), MoveLayout("l1", 1), id="places"),
    ],
)
def test_undo_of_my_change_of_a_layout_is_refused_when_a_colleague_changed_the_same(doc, mine, theirs):
    doc.execute(DefineLayout("l1", "One"), author="ben")
    doc.execute(mine, author="ann")
    doc.execute(theirs, author="ben")
    refused(doc)


def test_undo_of_my_name_of_a_layout_goes_through_when_a_colleague_hid_it(doc):
    doc.execute(DefineLayout("l1", "One"), author="ben")
    doc.execute(RenameLayout("l1", "Ann's"), author="ann")
    doc.execute(HideLayout("l1", True), author="ben")
    doc.undo("ann")
    assert doc.model.layouts["l1"].name == "One"


def test_undo_of_my_placeholder_is_refused_when_a_colleague_gave_it_another_purpose(doc):
    doc.execute(DefineLayout("l1", "One"), author="ben")
    put(doc, text_box("ph", slide="l1"), author="ben")
    doc.execute(SetPlaceholder("ph", "Title"), author="ann")
    doc.execute(SetPlaceholder("ph", "Body"), author="ben")
    refused(doc)


def test_undo_of_my_placeholder_goes_through_when_a_colleague_moved_it(doc):
    doc.execute(DefineLayout("l1", "One"), author="ben")
    put(doc, text_box("ph", slide="l1"), author="ben")
    doc.execute(SetPlaceholder("ph", "Title"), author="ann")
    doc.execute(move("ph", 300, 300, slide="l1"), author="ben")
    doc.undo("ann")
    assert doc.model.get("ph").anchor.purpose == ""


# -- the deck's settings ------------------------------------------------------------------------------------------
def test_undo_of_my_print_setup_is_refused_when_a_colleague_set_another(doc):
    doc.execute(SetPrintSetup(PrintSetup("handouts-3", PageSetup.preset("a4"))), author="ann")
    doc.execute(SetPrintSetup(PrintSetup("handouts-6", PageSetup.preset("letter"))), author="ben")
    refused(doc)


def test_undo_of_my_note_of_the_template_is_refused_when_a_colleague_changed_it(doc):
    doc.execute(SetTemplate(TemplateInfo("Talk", "for talks", "en")), author="ann")
    doc.execute(SetTemplate(None), author="ben")
    refused(doc)


# -- objects, as the kernel's rules apply them on a slide ---------------------------------------------------------
@pytest.mark.parametrize(
    "colleagues",
    [
        pytest.param(lambda doc: SetObjectStyle("t1", "plain-box"), id="styled it"),
        pytest.param(lambda doc: doc.model.restack_command("t1", 1), id="put it behind another"),
        pytest.param(lambda doc: InsertText("t1", 0, "Ben's "), id="typed in it"),
    ],
)
def test_taking_back_my_new_box_is_refused_once_a_colleague_worked_on_it(doc, colleagues):
    put(doc, text_box("t0"), author="ben")
    put(doc, text_box("t1"), author="ann")
    doc.execute(colleagues(doc), author="ben")
    refused(doc)


def test_undo_of_my_box_style_is_refused_when_a_colleague_styled_it_and_goes_through_when_they_moved_it(doc):
    put(doc, text_box("t1"), author="ben")
    doc.execute(SetObjectStyle("t1", "plain-box"), author="ann")
    doc.execute(move("t1", 300, 300), author="ben")
    doc.undo("ann")
    doc.execute(SetObjectStyle("t1", "plain-box"), author="ann")
    doc.execute(SetObjectStyle("t1", "body-text"), author="ben")
    refused(doc)


def test_undo_of_my_group_is_refused_when_a_colleague_moved_a_member_and_not_when_they_styled_one(doc):
    put(doc, text_box("a", x=100, y=100), author="ben")
    put(doc, text_box("b", x=300, y=300), author="ben")
    doc.execute(doc.model.group_command(["a", "b"], "g1", "Group 1"), author="ann")
    doc.execute(SetObjectStyle("a", "plain-box"), author="ben")
    doc.undo("ann")
    assert "g1" not in doc.model.objects
    doc.redo("ann")
    doc.execute(doc.model.member_command("a", 20, 20), author="ben")
    refused(doc)


# -- a box's words, its list item and its place in the stack ------------------------------------------------------
def test_undo_of_my_new_words_is_refused_once_a_colleague_gave_them_another_style(doc):
    """Putting back the whole paragraph would put back its old style over ben's."""
    put(doc, text_box("t1", text="Hello"), author="ann")
    doc.execute(SetText("t1", "Hi"), author="ann")
    doc.execute(SetParagraphStyle("t1", "slide-title"), author="ben")
    refused(doc)


def test_undo_of_a_list_item_is_refused_once_a_colleague_made_it_another(doc):
    doc.execute(CreateList(ListDef("l1", "numbers")), author="ann")
    put(doc, text_box("t1", text="first"), author="ann")
    doc.execute(SetListItem("t1", ListItem("l1")), author="ann")
    doc.execute(SetListItem("t1", ListItem("l1", 1)), author="ben")
    refused(doc)


def test_taking_back_my_new_list_is_refused_once_a_colleague_numbered_a_box_with_it(doc):
    put(doc, text_box("t1", text="first"), author="ann")
    doc.execute(CreateList(ListDef("l1", "numbers")), author="ann")
    doc.execute(SetListItem("t1", ListItem("l1")), author="ben")
    refused(doc, told="is in use")


def test_undo_of_my_restack_is_refused_once_a_colleague_restacked_the_same_box(doc):
    put(doc, text_box("a"), author="ann")
    put(doc, text_box("b", y=300), author="ann")
    put(doc, text_box("c", y=500), author="ann")
    doc.execute(doc.model.restack_command("a", 0), author="ann")
    doc.execute(doc.model.restack_command("a", 2), author="ben")
    refused(doc)


# -- a table on a slide --------------------------------------------------------------------------------------------
def with_table(doc):
    doc.model.tables.put(TableDef.blank("tb", 2, 2))
    body = ObjectBody("tb", "table", 300, 100, "plain-box", ref="tb")
    doc.model.insert_object(VisualObject(body, SlideAnchor(SLIDE, 0, 0)))
    return doc.model.tables.known("tb")


def test_undo_of_a_column_is_refused_once_a_colleague_set_the_same_column(doc):
    column = with_table(doc).column_ids()[0]
    doc.execute(SetColumn("tb", Column(column, "number")), author="ann")
    doc.execute(SetColumn("tb", Column(column, "text", width=4000)), author="ben")
    refused(doc)


def test_undo_of_a_table_option_is_refused_once_a_colleague_set_the_same_and_not_another(doc):
    with_table(doc)
    doc.execute(SetTableOptions("tb", (("banded", True),)), author="ann")
    doc.execute(SetTableOptions("tb", (("look", "grid"),)), author="ben")
    doc.undo("ann")
    doc.execute(SetTableOptions("tb", (("banded", True),)), author="ann")
    doc.execute(SetTableOptions("tb", (("banded", False),)), author="ben")
    refused(doc)
