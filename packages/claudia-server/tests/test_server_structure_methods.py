"""Lists, numbered headings and numbering schemes on the wire, the same in composes and creates (E9.21, E9.22, step D).

The methods work on paragraph ids in reading order: in a presentation the words of the text boxes, slide by slide,
so a list runs on from one text box to the next."""

import pytest

from claudia_composes import TextModel
from claudia_core import Document, MemoryStore
from claudia_creates import SlideModel
from claudia_server.apps.composes.methods import composes_methods
from claudia_server.apps.creates.methods import creates_methods
from claudia_server.auth import Account
from claudia_server.protocol import Context, Limits, RequestError

ANN = Account("ann", "owner")
VERA = Account("vera", "viewer")


def call(doc, name, params=None, account=ANN):
    methods = creates_methods if isinstance(doc.model, SlideModel) else composes_methods
    ctx = Context(doc, account, Limits(), users=lambda: ["ann"], lock_seconds=30.0)
    return methods.dispatch(ctx, name, params)


@pytest.fixture
def deck():
    """Two slides; on the first a title and a text box, on the second a title and two text boxes. Each slide reads its
    title first and then its boxes in the order of their names: the stack is read front first (D1740), so the one read
    last is put in first."""
    doc = Document(SlideModel.empty(), store=MemoryStore())
    second = call(doc, "add_slide")["slide"]
    ids = {}
    for name, slide in (("a", "s1"), ("t1", "s1"), ("c", second), ("b", second), ("t2", second)):
        given = {"slide": slide, "kind": "text", "x": 100, "y": 100, "w": 400, "h": 120, "text": name}
        ids[name] = call(doc, "add_object", given)["object"]
    for title in ("t1", "t2"):
        call(doc, "set_paragraph_style", {"id": ids[title], "style": "slide-title"})
    doc.ids = ids
    return doc


@pytest.fixture
def paper():
    doc = Document(TextModel(), store=MemoryStore())
    call(
        doc,
        "replace_text",
        {"paragraph": "b1", "start": 0, "end_paragraph": "b1", "end": 0, "text": "Why\none\nAsked\nHow"},
    )
    for paragraph, style in (("b1", "heading-1"), ("b3", "heading-2"), ("b4", "heading-1")):
        call(doc, "set_style", {"paragraph": paragraph, "style": style})
    return doc


def markers(doc):
    return {k: v["marker"] for k, v in call(doc, "lists")["labels"].items()}


def test_both_apps_have_the_methods():
    wanted = {"lists", "make_list", "indent_item", "continue_list", "list_start", "number_headings"}
    wanted |= {"new_scheme", "change_scheme", "reset_scheme", "remove_scheme", "set_style_numbering"}
    assert wanted <= composes_methods.names()
    assert wanted <= creates_methods.names()


def test_a_list_runs_on_across_the_text_boxes_of_a_presentation(deck):
    ids = deck.ids
    call(deck, "make_list", {"paragraphs": [ids["a"], ids["b"], ids["c"]], "scheme": "numbers"})
    assert markers(deck) == {ids["a"]: "1.", ids["b"]: "2.", ids["c"]: "3."}
    call(deck, "indent_item", {"paragraphs": [ids["c"]], "by": 1})
    assert markers(deck)[ids["c"]] == "a."
    call(deck, "make_list", {"paragraphs": [ids["b"]], "scheme": "numbers"})  # asked for what it is: out of the list
    assert ids["b"] not in markers(deck)


def test_a_paragraph_the_document_does_not_have_is_a_command_error(deck):
    with pytest.raises(RequestError) as caught:
        call(deck, "make_list", {"paragraphs": ["o-nothing"], "scheme": "numbers"})
    assert caught.value.code == "command_error"


def test_number_all_slide_titles_numbers_the_title_style_and_switching_it_off_takes_it_back(deck):
    ids = deck.ids
    call(deck, "number_headings", {"on": True})
    assert markers(deck) == {ids["t1"]: "1", ids["t2"]: "2"}
    styles = {s["id"]: s for s in call(deck, "styles")}
    assert styles["slide-title"]["numbered"] == "outline"
    call(deck, "number_headings", {"on": False})
    assert markers(deck) == {}
    assert call(deck, "number_headings", {"on": False})["revision"] is not None, "nothing to do is no step"


def test_number_headings_numbers_every_heading_style_as_one_outline_in_one_step(paper):
    call(paper, "number_headings", {"on": True})
    paragraphs = {b["id"]: b for b in call(paper, "paragraphs")["paragraphs"]}
    assert {i: b["label"]["marker"] for i, b in paragraphs.items() if "label" in b} == {
        "b1": "1",
        "b3": "1.1",
        "b4": "2",
    }
    assert "item" not in paragraphs["b1"], "a numbered heading is numbered by its style, not an item of its own"
    call(paper, "undo")
    assert markers(paper) == {}, "the list, the scheme and the styles were one step"


def test_a_scheme_is_made_changed_reset_and_removed_through_the_numbering_manager(paper):
    made = call(paper, "new_scheme", {"like": "chapters", "name": "Appendix"})["scheme"]
    scheme = next(s for s in call(paper, "lists")["schemes"] if s["id"] == made)
    scheme["levels"][0] = {**scheme["levels"][0], "format": "upper-alpha", "before": "Appendix "}
    call(paper, "change_scheme", {"scheme": scheme})
    call(paper, "number_headings", {"on": True})
    call(paper, "list_start", {"list": "outline", "start": 1})
    lists = call(paper, "lists")["lists"]
    outline = next(each for each in lists if each["id"] == "outline")
    assert outline["scheme"] == "chapters"
    call(paper, "remove_scheme", {"scheme": made})
    assert made not in [s["id"] for s in call(paper, "lists")["schemes"]]
    chapters = next(s for s in call(paper, "lists")["schemes"] if s["id"] == "chapters")
    call(paper, "change_scheme", {"scheme": {**chapters, "gap": 1}})
    call(paper, "reset_scheme", {"scheme": "chapters"})
    assert next(s for s in call(paper, "lists")["schemes"] if s["id"] == "chapters") == chapters


def test_a_scheme_in_use_cannot_be_removed_and_a_bad_one_is_refused_with_a_sentence(paper):
    call(paper, "number_headings", {"on": True})
    with pytest.raises(RequestError, match="used by the list"):
        call(paper, "remove_scheme", {"scheme": "chapters"})
    with pytest.raises(RequestError, match="not a numbering scheme"):
        call(paper, "change_scheme", {"scheme": {"id": "chapters", "levels": []}})
    with pytest.raises(RequestError, match="built-in"):
        made = call(paper, "new_scheme", {"like": "numbers", "name": "Mine"})["scheme"]
        call(paper, "reset_scheme", {"scheme": made})


def test_a_heading_style_is_numbered_in_a_list_by_hand(paper):
    call(paper, "make_list", {"paragraphs": ["b2"], "scheme": "numbers"})
    (list_id,) = [each["id"] for each in call(paper, "lists")["lists"]]
    call(paper, "set_style_numbering", {"style": "heading-1", "numbering": list_id})
    assert markers(paper) == {"b1": "1.", "b2": "2.", "b4": "3."}
    with pytest.raises(RequestError, match="no list"):
        call(paper, "set_style_numbering", {"style": "heading-2", "numbering": "ghost"})


def test_a_viewer_may_read_the_lists_but_not_change_them(deck):
    assert call(deck, "lists", account=VERA)["schemes"]
    with pytest.raises(RequestError):
        call(deck, "number_headings", {"on": True}, account=VERA)


# ----------------------------------------------------------------------------- tables of contents and agendas (E)
def entries_of(doc, paragraph):
    return [(e["target"], e["number"], e["text"], e["place"]) for e in call(doc, "contents")["entries"][paragraph]]


def test_a_table_of_contents_goes_in_after_a_paragraph_with_its_title_in_one_step(paper):
    call(paper, "number_headings", {"on": True})
    made = call(paper, "insert_contents", {"paragraph": "b1"})["paragraph"]
    paragraphs = call(paper, "paragraphs")["paragraphs"]
    title, table = paragraphs[1], paragraphs[2]
    assert (title["style"], title["text"]) == ("contents-title", "Contents")
    assert table["id"] == made and table["generated"]["kind"] == "toc"
    assert [(e["target"], e["number"], e["style"]) for e in table["entries"]] == [
        ("b1", "1", "contents-1"),
        ("b3", "1.1", "contents-2"),
        ("b4", "2", "contents-1"),
    ]
    call(paper, "undo")
    assert len(call(paper, "paragraphs")["paragraphs"]) == 4, "title and table were one step"


def test_its_entries_follow_the_headings_and_its_options_change_in_one_step(paper):
    made = call(paper, "insert_contents", {"paragraph": "b4"})["paragraph"]
    call(
        paper, "replace_text", {"paragraph": "b1", "start": 0, "end_paragraph": "b1", "end": 3, "text": "Why we did it"}
    )
    assert entries_of(paper, made)[0] == ("b1", None, "Why we did it", None)
    call(
        paper,
        "set_contents",
        {
            "paragraph": made,
            "options": {"kind": "toc", "first": 2, "last": 2, "numbers": True, "places": True, "leader": "none"},
        },
    )
    assert [e[0] for e in entries_of(paper, made)] == ["b3"]
    with pytest.raises(RequestError, match="levels 1 to 9"):
        call(
            paper,
            "set_contents",
            {
                "paragraph": made,
                "options": {"kind": "toc", "first": 0, "last": 2, "numbers": True, "places": True, "leader": "none"},
            },
        )
    with pytest.raises(RequestError, match="not a table of contents"):
        call(
            paper,
            "set_contents",
            {
                "paragraph": "b1",
                "options": {"kind": "toc", "first": 1, "last": 2, "numbers": True, "places": True, "leader": "none"},
            },
        )


def test_typing_into_a_table_of_contents_is_refused_and_removing_it_keeps_its_title(paper):
    made = call(paper, "insert_contents", {"paragraph": "b4"})["paragraph"]
    with pytest.raises(RequestError):
        call(paper, "replace_text", {"paragraph": made, "start": 0, "end_paragraph": made, "end": 0, "text": "x"})
    call(paper, "remove_contents", {"paragraph": made})
    paragraphs = call(paper, "paragraphs")["paragraphs"]
    assert [b["text"] for b in paragraphs][-1] == "Contents" and all("generated" not in b for b in paragraphs)
    with pytest.raises(RequestError, match="not a table of contents"):
        call(paper, "remove_contents", {"paragraph": "b1"})


def test_an_agenda_lists_the_slide_titles_with_their_slide_numbers(deck):
    ids = deck.ids
    agenda = call(deck, "insert_agenda", {"slide": deck.model.order[0]})["object"]
    assert entries_of(deck, agenda) == [(ids["t1"], None, "t1", "1"), (ids["t2"], None, "t2", "2")]
    call(deck, "number_headings", {"on": True})
    assert [e[1] for e in entries_of(deck, agenda)] == ["1", "2"]
    with pytest.raises(RequestError):
        call(deck, "set_text", {"id": agenda, "text": "typed"})


def test_numbered_titles_and_an_agenda_follow_a_moved_slide(deck):
    """The slide-order scenario "Numbered slide titles and an agenda follow a move" (E10.1, D2221)."""
    ids = deck.ids
    agenda = call(deck, "insert_agenda", {"slide": deck.model.order[0]})["object"]
    call(deck, "number_headings", {"on": True})
    call(deck, "move_slide", {"slide": deck.model.order[1], "at": 0})
    assert entries_of(deck, agenda) == [(ids["t2"], "1", "t2", "1"), (ids["t1"], "2", "t1", "2")]
    call(deck, "undo")
    assert entries_of(deck, agenda) == [(ids["t1"], "1", "t1", "1"), (ids["t2"], "2", "t2", "2")]


# ----------------------------------------------------------------------------- references (step H)
def test_both_apps_have_the_reference_methods():
    wanted = {"fields", "reference_targets", "insert_reference", "set_field"}
    assert wanted <= composes_methods.names()
    assert wanted <= creates_methods.names()


def test_the_picker_lists_headings_with_their_numbers_then_numbered_items_then_named_things(paper):
    call(paper, "number_headings", {"on": True})
    call(paper, "make_list", {"paragraphs": ["b2"], "scheme": "numbers"})
    targets = call(paper, "reference_targets")
    assert [(t["id"], t["kind"], t["level"], t["number"], t["text"]) for t in targets[:3]] == [
        ("b1", "heading", 1, "1", "Why"),
        ("b3", "heading", 2, "1.1", "Asked"),
        ("b4", "heading", 1, "2", "How"),
    ]
    assert ("b2", "item") in [(t["id"], t["kind"]) for t in targets]
    assert [t["id"] for t in call(paper, "reference_targets", {"query": "ask"})] == ["b3"]


def test_a_reference_is_put_in_shows_its_target_and_its_show_can_change(paper):
    call(paper, "number_headings", {"on": True})
    call(paper, "insert_reference", {"paragraph": "b2", "offset": 3, "target": "b3"})
    paragraphs = {b["id"]: b for b in call(paper, "paragraphs")["paragraphs"]}
    assert paragraphs["b2"]["text"] == "one￼" and paragraphs["b2"]["fields"] == [
        {"kind": "ref", "target": "b3", "show": "number"}
    ]
    assert paragraphs["b2"]["shown"] == [{"text": "1.1", "state": "ok"}]
    assert call(paper, "fields")["fields"] == {"b2": [{"text": "1.1", "state": "ok"}]}
    call(paper, "set_field", {"paragraph": "b2", "index": 0, "show": "text"})
    assert call(paper, "fields")["fields"]["b2"] == [{"text": "Asked", "state": "ok"}]
    revision = call(paper, "set_field", {"paragraph": "b2", "index": 0, "show": "text"})["revision"]
    assert revision == paper.revision.to_data()
    with pytest.raises(RequestError):
        call(paper, "set_field", {"paragraph": "b2", "index": 3, "show": "text"})
    with pytest.raises(RequestError):
        call(paper, "set_field", {"paragraph": "b2", "index": 0, "show": "colour"})


def test_typed_words_make_no_reference(paper):
    call(paper, "replace_text", {"paragraph": "b2", "start": 0, "end_paragraph": "b2", "end": 0, "text": "x￼y"})
    assert call(paper, "paragraphs")["paragraphs"][1]["text"] == "xyone"


def test_a_reference_in_a_text_box_to_a_slide_title_shows_its_words_or_its_slide(deck):
    call(deck, "insert_reference", {"paragraph": deck.ids["a"], "offset": 0, "target": deck.ids["t2"]})
    assert call(deck, "fields")["fields"][deck.ids["a"]] == [{"text": "t2", "state": "ok"}]
    call(deck, "set_field", {"paragraph": deck.ids["a"], "index": 0, "show": "page"})
    assert call(deck, "fields")["fields"][deck.ids["a"]] == [{"text": "2", "state": "ok"}]
    assert any(t["id"] == deck.ids["t2"] and t["kind"] == "heading" for t in call(deck, "reference_targets"))


# ------------------------------------------------------------------------- the end of the text (UX-104, D1780)
def test_a_paragraph_is_made_after_a_table_of_contents_that_ends_the_text(paper):
    last = call(paper, "paragraphs")["paragraphs"][-1]["id"]
    made = call(paper, "insert_contents", {"paragraph": last})["paragraph"]
    new = call(paper, "add_paragraph_after", {"paragraph": made})["paragraph"]
    paragraphs = call(paper, "paragraphs")["paragraphs"]
    assert [b["id"] for b in paragraphs][-2:] == [made, new]
    assert paragraphs[-2]["generated"]["kind"] == "toc", "the table of contents is still one"
    assert "generated" not in paragraphs[-1] and paragraphs[-1]["text"] == "", "the new paragraph is one to write in"
    call(paper, "replace_text", {"paragraph": new, "start": 0, "end_paragraph": new, "end": 0, "text": "Next"})
    call(paper, "undo")
    call(paper, "undo")
    assert call(paper, "paragraphs")["paragraphs"][-1]["id"] == made, "one step made it, one undo takes it back"
