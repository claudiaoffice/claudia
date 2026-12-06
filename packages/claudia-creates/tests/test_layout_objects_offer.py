"""The offer for the other objects of a layout (E10.5): a logo or a footer is drawn on every slide that follows its
layout; changing it on one slide, which the person says by naming the slide, is offered like changing a placeholder's
box: the slide follows a provisional layout of its own at once, and Update layout makes the change for every slide."""

import pytest
from conftest import add, frame, move, reopen, text_box

from claudia_core import Batch, RemoveObject, SetObjectStyle, word_changes
from claudia_creates import AddSlide, DefineLayout, SetSlideLayout
from claudia_creates.layout_plans import update_layout_instead


@pytest.fixture
def deck(doc):
    """Three slides on "Branded" (a Title placeholder, a logo and a footer), each with its title box."""
    doc.execute(DefineLayout("branded", "Branded"), author="ana")
    doc.execute(add(text_box("title", slide="branded", purpose="Title", x=100, y=40, w=1000, h=120)), author="ana")
    doc.execute(add(text_box("logo", slide="branded", text="ACME", x=1400, y=40, w=160, h=80)), author="ana")
    doc.execute(add(text_box("footer", slide="branded", text="Acme 2026", x=100, y=820, w=600, h=50)), author="ana")
    for slide in ("s1", "s2", "s3"):
        if slide != "s1":
            doc.execute(AddSlide(slide), author="ana")
        doc.execute(SetSlideLayout(slide, "branded"), author="ana")
        doc.execute(add(text_box(f"title-{slide}", slide=slide, bound_to_placeholder="title")), author="ana")
    return doc


def on(doc, slide: str, command) -> None:
    """Execute ``command`` as the object methods do when the person changes it on ``slide``."""
    doc.execute(doc.model.planned(command, slide), author="ana")


def logo_of(doc, slide: str):
    """The logo the layout of ``slide`` draws on it, or ``None``."""
    found = [obj for obj in doc.model.objects_drawn_on(slide) if obj.body.paragraph and "ACME" in str(obj.body)]
    return found[0] if found else None


@pytest.mark.must_not_break("E10.5")
def test_moving_the_logo_on_one_slide_moves_it_only_there_and_one_undo_takes_it_back(deck):
    """The key risk: moving a logo seen on one slide moves it on every slide, with no offer."""
    before = deck.model.serialize()
    on(deck, "s2", move("logo", 1300, 60, slide="s2"))
    provisional = deck.model.layouts[deck.model.layout_of("s2")]
    assert (provisional.name, provisional.to_name, provisional.parent) == ("Branded 2", True, "branded")
    assert (logo_of(deck, "s2").anchor.x, logo_of(deck, "s2").anchor.y) == (1300, 60)
    assert logo_of(deck, "s2").holder == provisional.id
    assert frame(deck, "logo") == (1400, 40, 160, 80), "the layout's own logo stays"
    assert [deck.model.layout_of(s) for s in ("s1", "s3")] == ["branded", "branded"]
    assert reopen(deck).model.serialize() == deck.model.serialize()
    deck.undo("ana")
    assert deck.model.serialize() == before


def test_a_copy_on_a_provisional_layout_remembers_what_it_was_copied_from(deck):
    on(deck, "s2", move("logo", 1300, 60, slide="s2"))
    copy = logo_of(deck, "s2")
    assert copy.anchor.copied_from == "logo"
    assert reopen(deck).model.get(copy.id).anchor.copied_from == "logo"


def test_a_change_to_the_logo_named_on_no_slide_is_made_on_the_layout_as_the_layout_editor_does(deck):
    assert deck.model.planned(move("logo", 1300, 60, slide="branded")) == move("logo", 1300, 60, slide="branded")
    assert deck.model.planned(RemoveObject("logo")) == RemoveObject("logo")


def test_a_change_to_the_logo_on_a_slide_that_does_not_follow_its_layout_is_refused(deck):
    deck.execute(AddSlide("s4"), author="ana")
    other = next(layout for layout in deck.model.layouts.ids() if layout != "branded")
    deck.execute(SetSlideLayout("s4", other), author="ana")
    with pytest.raises(ValueError):
        deck.model.planned(SetObjectStyle("logo", "plain-box"), "s4")


def test_a_free_box_changed_on_its_own_slide_is_itself(deck):
    deck.execute(add(text_box("mine", slide="s2", x=10, y=10, w=50, h=50)), author="ana")
    assert deck.model.planned(move("mine", 20, 20, slide="s2"), "s2") == move("mine", 20, 20, slide="s2")


@pytest.mark.must_not_break("E10.5")
def test_update_layout_instead_puts_the_logo_in_its_new_place_on_every_slide(deck):
    on(deck, "s2", move("logo", 1300, 60, slide="s2"))
    deck.execute(update_layout_instead(deck.model, "s2"), author="ana")
    assert [deck.model.layout_of(s) for s in ("s1", "s2", "s3")] == ["branded"] * 3
    assert frame(deck, "logo") == (1300, 60, 160, 80)
    assert len(deck.model.layouts.ids()) == 2, "the provisional layout is gone"


def test_deleting_the_logo_on_one_slide_is_offered_and_update_takes_it_off_the_layout(deck):
    on(deck, "s2", RemoveObject("logo"))
    assert logo_of(deck, "s2") is None
    assert logo_of(deck, "s1") is not None and deck.model.layouts[deck.model.layout_of("s2")].to_name
    deck.execute(update_layout_instead(deck.model, "s2"), author="ana")
    assert "logo" not in deck.model.objects
    assert logo_of(deck, "s3") is None
    assert "footer" in deck.model.objects


def test_a_later_change_to_the_logo_on_the_same_slide_goes_into_its_provisional_layout(deck):
    on(deck, "s2", move("logo", 1300, 60, slide="s2"))
    provisional = deck.model.layout_of("s2")
    copy = logo_of(deck, "s2").id
    on(deck, "s2", SetObjectStyle(copy, "plain-box"))
    assert deck.model.layout_of("s2") == provisional
    assert deck.model.get(copy).body.style == "plain-box"
    deck.execute(update_layout_instead(deck.model, "s2"), author="ana")
    assert deck.model.get("logo").body.style == "plain-box"
    assert frame(deck, "logo") == (1300, 60, 160, 80)


def words(doc, obj) -> str:
    return obj.body.paragraph.text


def footer_of(doc, slide: str):
    """The footer the layout of ``slide`` draws on it."""
    return next(o for o in doc.model.objects_drawn_on(slide) if o.body.paragraph and "Acme" in o.body.paragraph.text)


def typed(doc, object_id: str, text: str):
    """The words of an object written as a person types them: only what differs (as ``write_words`` does)."""
    return Batch(word_changes(object_id, doc.model.get(object_id).body.paragraph.text, text), "Edit text")


@pytest.mark.must_not_break("E10.5")
def test_new_words_of_the_footer_on_one_slide_are_only_there_and_update_puts_them_on_every_slide(deck):
    """The key risk: the footer typed on one slide changes every slide, with no offer."""
    on(deck, "s2", typed(deck, "footer", "Acme 2027"))
    assert words(deck, footer_of(deck, "s2")) == "Acme 2027"
    assert deck.model.layouts[deck.model.layout_of("s2")].to_name
    assert words(deck, footer_of(deck, "s1")) == "Acme 2026" == words(deck, deck.model.get("footer"))
    assert reopen(deck).model.serialize() == deck.model.serialize()
    deck.execute(update_layout_instead(deck.model, "s2"), author="ana")
    assert {words(deck, footer_of(deck, s)) for s in ("s1", "s2", "s3")} == {"Acme 2027"}
    assert footer_of(deck, "s3").id == "footer"


def test_typing_in_a_box_of_the_slide_and_in_the_footer_of_a_layout_being_edited_is_itself(deck):
    change = typed(deck, "title-s2", "Results")
    assert deck.model.planned(change, "s2") == change
    change = typed(deck, "footer", "Acme 2027")
    assert deck.model.planned(change) == change
