"""The methods a text view needs: the paragraphs, editing a range, styles, cursors and zones, proposals (composes)."""

import base64
import re
from itertools import chain, repeat

import pytest

from claudia_composes import TextModel
from claudia_core import CiteField, DefineAsset, Document, MemoryStore
from claudia_opc_io import read_parts
from claudia_server.apps.composes.methods import composes_methods
from claudia_server.apps.registry import MODEL_METHODS
from claudia_server.auth import Account
from claudia_server.protocol import Context, Limits, RequestError, answered, core_methods

ANN = Account("ann", "owner")
BEN = Account("ben", "editor")
VERA = Account("vera", "viewer")
AI = Account.for_ai()
AI_AS_DEPLOYED = Account.for_ai(MODEL_METHODS["composes"])  # what a server gives it (SEC-10, D640)


@pytest.fixture
def paper():
    return Document(TextModel(), store=MemoryStore())


def call(doc, name, params=None, account=ANN):
    ctx = Context(doc, account, Limits(), users=lambda: ["ann", "ben"], lock_seconds=30.0)
    return answered(composes_methods.dispatch(ctx, name, params))


def type_(doc, text, at=0, *, paragraph="b1", account=ANN, end=None, end_paragraph=None):
    params = {
        "paragraph": paragraph,
        "start": at,
        "end_paragraph": end_paragraph or paragraph,
        "end": at if end is None else end,
        "text": text,
    }
    return call(doc, "replace_text", params, account)


def texts(doc):
    return [b["text"] for b in call(doc, "paragraphs")["paragraphs"]]


# ----------------------------------------------------------------------------- reading
def test_composes_has_everything_the_core_has_and_more():
    assert core_methods.names() <= composes_methods.names()
    assert {"paragraphs", "replace_text", "set_style", "look", "hold", "proposals"} <= composes_methods.names()


def test_a_new_document_has_one_empty_body_paragraph_and_the_styles(paper):
    answer = call(paper, "paragraphs")
    assert [(b["id"], b["style"], b["text"]) for b in answer["paragraphs"]] == [("b1", "body", "")]
    assert [s["id"] for s in answer["styles"]][:3] == ["body", "title", "heading-1"]
    assert all({"name", "purpose", "css", "computed", "based_on", "to_name"} <= set(s) for s in answer["styles"])
    assert answer["revision"] is None


# ----------------------------------------------------------------------------- typing
def test_typing_returns_where_the_cursor_ends_up(paper):
    answer = type_(paper, "Hello")
    assert answer["revision"] == "main:1" and (answer["paragraph"], answer["offset"]) == ("b1", 5)
    assert texts(paper) == ["Hello"]
    assert call(paper, "paragraphs")["paragraphs"][0]["runs"] == [[5, "ann", None]]


def test_a_newline_in_the_text_starts_a_new_paragraph(paper):
    type_(paper, "one\ntwo\n\nthree")
    assert texts(paper) == ["one", "two", "", "three"]
    answer = call(paper, "paragraphs")
    assert [b["id"] for b in answer["paragraphs"]] == ["b1", "b2", "b3", "b4"]


def test_enter_in_the_middle_splits_and_keeps_the_style_enter_at_the_end_follows_the_style_rule(paper):
    type_(paper, "Title words")
    call(paper, "set_style", {"paragraph": "b1", "style": "title"})
    type_(paper, "\n", at=5)  # in the middle: both halves are a title
    assert [b["style"] for b in call(paper, "paragraphs")["paragraphs"]] == ["title", "title"]
    type_(paper, "\n", at=len(" words"), paragraph="b2")  # at the end: what follows a title is body text
    assert [b["style"] for b in call(paper, "paragraphs")["paragraphs"]] == ["title", "title", "body"]


def test_replacing_a_range_inside_one_paragraph(paper):
    type_(paper, "the quick fox")
    answer = type_(paper, "slow", at=4, end=9)
    assert texts(paper) == ["the slow fox"] and answer["offset"] == 8


def test_deleting_across_paragraphs_joins_what_is_left(paper):
    type_(paper, "one\ntwo\nthree\nfour")
    answer = type_(paper, "", at=2, end=2, end_paragraph="b4")  # from "on|e" to "fo|ur"
    assert texts(paper) == ["onur"] and (answer["paragraph"], answer["offset"]) == ("b1", 2)


def test_backspace_at_the_start_of_a_paragraph_joins_it_to_the_one_before(paper):
    type_(paper, "one\ntwo")
    type_(paper, "", at=3, end=0, end_paragraph="b2")
    assert texts(paper) == ["onetwo"]


def test_pasting_several_lines_over_a_selection(paper):
    type_(paper, "alpha beta\ngamma")
    type_(paper, "X\nY\nZ", at=6, end=5, end_paragraph="b2")  # replaces "beta\ngamma"
    assert texts(paper) == ["alpha X", "Y", "Z"]


def test_one_edit_is_one_undo_step(paper):
    type_(paper, "one\ntwo\nthree")
    type_(paper, "", at=1, end=2, end_paragraph="b3")
    assert texts(paper) == ["oree"]
    call(paper, "undo")
    assert texts(paper) == ["one", "two", "three"]


def test_nothing_to_do_is_not_an_edit(paper):
    answer = type_(paper, "", at=0)
    assert answer["revision"] is None and paper.revision is None


def test_bad_ranges_are_refused_and_change_nothing(paper):
    type_(paper, "one\ntwo")
    for params in (
        {"paragraph": "b9", "start": 0, "end_paragraph": "b9", "end": 0, "text": "x"},
        {"paragraph": "b1", "start": 9, "end_paragraph": "b1", "end": 9, "text": "x"},
        {"paragraph": "b2", "start": 0, "end_paragraph": "b1", "end": 0, "text": "x"},  # backwards
        {"paragraph": "b1", "start": 2, "end_paragraph": "b1", "end": 1, "text": "x"},
    ):
        with pytest.raises(RequestError) as caught:
            call(paper, "replace_text", params)
        assert caught.value.code in {"command_error", "bad_request"}
    assert texts(paper) == ["one", "two"]


def test_a_viewer_cannot_edit_but_can_read_and_look(paper):
    type_(paper, "abc")
    with pytest.raises(RequestError) as caught:
        type_(paper, "x", account=VERA)
    assert caught.value.code == "forbidden"
    assert call(paper, "paragraphs", account=VERA)["paragraphs"][0]["text"] == "abc"
    call(paper, "look", {"paragraph": "b1", "offset": 1}, VERA)


def test_a_stale_view_is_refused(paper):
    type_(paper, "abc")
    call(paper, "save_checkpoint", {"label": "first"})
    type_(paper, "d", at=3)
    paper.restore_checkpoint(1, author="ann")
    params = {"paragraph": "b1", "start": 0, "end_paragraph": "b1", "end": 0, "text": "x", "base": "main:3"}
    with pytest.raises(RequestError) as caught:
        call(paper, "replace_text", params)
    assert caught.value.code == "stale"


# ----------------------------------------------------------------------------- styles
def test_setting_a_style(paper):
    type_(paper, "Intro")
    call(paper, "set_style", {"paragraph": "b1", "style": "heading-1"})
    assert call(paper, "paragraphs")["paragraphs"][0]["style"] == "heading-1"
    for bad in ({"paragraph": "b1", "style": "sparkly"}, {"paragraph": "b9", "style": "title"}):
        with pytest.raises(RequestError) as caught:
            call(paper, "set_style", bad)
        assert caught.value.code == "command_error"


# ----------------------------------------------------------------------------- the page (D904)
def test_the_page_is_read_and_set_in_one_step_for_everybody(paper):
    assert call(paper, "page") == {
        "paper": "a4",
        "width": 595276,
        "height": 841890,
        "orientation": "portrait",
        "margins": [70866, 70866, 70866, 70866],
        "page_numbers": False,
    }
    letter = {
        "paper": "letter",
        "width": 612000,
        "height": 792000,
        "orientation": "landscape",
        "margins": [72000, 72000, 72000, 72000],
        "page_numbers": True,
    }
    answer = call(paper, "set_page", {"setup": letter}, BEN)
    assert "revision" in answer
    assert call(paper, "page", account=VERA) == letter
    assert list(paper.log)[-1].command.summary == "set the page to Letter, landscape, page numbers"
    call(paper, "undo", account=BEN)
    assert call(paper, "page")["paper"] == "a4"


def test_a_page_that_cannot_be_used_is_refused_and_so_is_the_ai(paper):
    with pytest.raises(RequestError) as caught:
        call(paper, "set_page", {"setup": {"paper": "a4", "width": 1, "height": 2}})
    assert caught.value.code == "command_error"
    a5 = {"paper": "a5", "width": 419528, "height": 595276}
    with pytest.raises(RequestError) as caught:
        call(paper, "set_page", {"setup": a5}, VERA)
    assert caught.value.code == "forbidden"
    with pytest.raises(RequestError) as caught:
        call(paper, "set_page", {"setup": a5}, AI)
    assert caught.value.code == "forbidden"


# ----------------------------------------------------------------------------- the bibliography (E9.15, D2183)
VICTOR = (
    "@misc{victor2019accelerating, title = {Accelerating the Low Carbon Transition}, year = 2019,\n"
    " author = {Victor, D. and Geels, F.}}"
)


def test_an_entry_is_added_to_the_bibliography_in_one_step_and_read_by_everybody(paper):
    assert call(paper, "bibliography") == {"entries": []}
    answer = call(paper, "add_bibliography_entry", {"bibtex": VICTOR}, BEN)
    assert "revision" in answer
    assert answer["entry"].startswith("e")
    [entry] = call(paper, "bibliography", account=VERA)["entries"]
    assert entry == {
        "id": answer["entry"],
        "name": "Victor & Geels 2019",
        "named": False,
        "key": "victor2019accelerating",
        "type": "misc",
        "authors": ["Victor", "Geels"],
        "more_authors": False,
        "year": "2019",
        "title": "Accelerating the Low Carbon Transition",
        "text": VICTOR,
    }
    assert list(paper.log)[-1].command.summary == "added victor2019accelerating to the bibliography"
    call(paper, "undo", account=BEN)
    assert call(paper, "bibliography") == {"entries": []}


def test_what_is_not_an_entry_and_a_key_taken_are_refused_with_a_sentence(paper):
    with pytest.raises(RequestError) as caught:
        call(paper, "add_bibliography_entry", {"bibtex": "@misc{k, title = {T}"})
    assert caught.value.code == "command_error"
    call(paper, "add_bibliography_entry", {"bibtex": VICTOR})
    with pytest.raises(RequestError) as caught:
        call(paper, "add_bibliography_entry", {"bibtex": "@book{Victor2019Accelerating}"})
    assert caught.value.code == "command_error"
    assert "victor2019accelerating" in str(caught.value)


def test_an_entry_is_renamed_in_one_step_and_a_name_taken_is_refused(paper):
    victor = call(paper, "add_bibliography_entry", {"bibtex": VICTOR})["entry"]
    meadows = call(paper, "add_bibliography_entry", {"bibtex": "@book{meadows, author = {Meadows, D.}, year = 1999}"})
    call(paper, "rename_bibliography_entry", {"entry": victor, "name": "Low carbon"}, BEN)
    assert [e["name"] for e in call(paper, "bibliography")["entries"]] == ["Low carbon", "Meadows 1999"]
    with pytest.raises(RequestError) as caught:
        call(paper, "rename_bibliography_entry", {"entry": meadows["entry"], "name": "low CARBON"})
    assert caught.value.code == "command_error"
    with pytest.raises(RequestError) as caught:
        call(paper, "rename_bibliography_entry", {"entry": "e-none", "name": "x"})
    assert caught.value.code == "command_error"
    with pytest.raises(RequestError) as caught:
        call(paper, "rename_bibliography_entry", {"entry": victor, "name": "x"}, VERA)
    assert caught.value.code == "forbidden"
    call(paper, "undo", account=BEN)
    assert [e["name"] for e in call(paper, "bibliography")["entries"]] == ["Victor & Geels 2019", "Meadows 1999"]


def test_viewers_and_the_ai_do_not_add_to_the_bibliography(paper):
    for account in (VERA, AI):
        with pytest.raises(RequestError) as caught:
            call(paper, "add_bibliography_entry", {"bibtex": VICTOR}, account)
        assert caught.value.code == "forbidden"
    assert call(paper, "bibliography") == {"entries": []}


# ----------------------------------------------------------------------------- citations (E9.16, D2186)
def test_a_citation_is_inserted_in_one_step_and_reads_as_the_style_says(paper):
    entry = call(paper, "add_bibliography_entry", {"bibtex": VICTOR})["entry"]
    first = paper.model.paragraphs[0].id
    call(paper, "insert_citation", {"paragraph": first, "offset": 0, "entries": [entry]}, BEN)
    assert paper.model.paragraphs[0].fields == (CiteField((entry,)),)
    assert call(paper, "fields")["fields"] == {first: [{"text": "(Victor & Geels, 2019)", "state": "ok"}]}
    assert list(paper.log)[-1].command.label == "Insert a citation"
    call(paper, "insert_citation", {"paragraph": first, "offset": 0, "entries": [entry], "mode": "text"})
    assert call(paper, "fields")["fields"][first][0]["text"] == "Victor and Geels (2019)"
    call(paper, "undo", account=BEN)
    assert paper.model.paragraphs[0].fields == (CiteField((entry,), "text"),)


def test_a_citation_of_entries_the_bibliography_lacks_or_in_no_mode_is_refused(paper):
    entry = call(paper, "add_bibliography_entry", {"bibtex": VICTOR})["entry"]
    first = paper.model.paragraphs[0].id
    for params in (
        {"entries": ["e-none"]},
        {"entries": []},
        {"entries": [entry, entry]},
        {"entries": [entry], "mode": "x"},
    ):
        with pytest.raises(RequestError) as caught:
            call(paper, "insert_citation", {"paragraph": first, "offset": 0, **params})
        assert caught.value.code in ("command_error", "bad_request")
    with pytest.raises(RequestError) as caught:
        call(paper, "insert_citation", {"paragraph": first, "offset": 0, "entries": [entry]}, VERA)
    assert caught.value.code == "forbidden"
    assert paper.model.paragraphs[0].fields == ()


def test_the_language_is_read_and_set_in_one_step_for_everybody(paper):
    assert call(paper, "language") == {"language": None}
    call(paper, "set_language", {"language": "de-at"}, BEN)
    assert call(paper, "language", account=VERA) == {"language": "de-AT"}
    assert list(paper.log)[-1].command.summary == "set the language to de-AT"
    call(paper, "set_language", {"language": None}, BEN)
    assert call(paper, "language") == {"language": None}
    with pytest.raises(RequestError) as caught:
        call(paper, "set_language", {"language": "deutsch!"}, BEN)
    assert caught.value.code == "command_error"
    with pytest.raises(RequestError) as caught:
        call(paper, "set_language", {"language": "de"}, VERA)
    assert caught.value.code == "forbidden"


def test_the_floating_objects_their_images_and_outlines_can_be_read_for_printing(paper):
    from pathlib import Path

    from claudia_composes import ParagraphAnchor
    from claudia_core import ImageImport, ObjectBody, VisualObject, decode_image, paragraph_for

    type_(paper, "a text with a note")
    png = (Path(__file__).parents[3] / "layout" / "tests" / "images" / "rgb.png").read_bytes()
    asset = decode_image(png)
    paper.execute(DefineAsset("image", asset.to_data()), author="ann")
    box = ObjectBody("o1", "text", 200, 80, "plain-box", paragraph_for("o1", "body", "a note"))
    record = ImageImport(asset.id, "a picture", "ann", "2026-11-12T10:00:00Z", "disk", "rgb.png")
    picture = ObjectBody("o2", "image", 70, 50, "plain-image", ref=asset.id, imported=record)
    paper.model.insert_object(VisualObject(box, ParagraphAnchor("b1", 2)))
    paper.model.insert_object(VisualObject(picture, ParagraphAnchor("b1", 7)))
    objects = call(paper, "objects", account=VERA)["objects"]
    assert [(o["id"], o["anchor"]) for o in objects] == [
        ("o1", {"kind": "paragraph", "holder": "b1", "offset": 2, "dx": 0, "dy": 0}),
        ("o2", {"kind": "paragraph", "holder": "b1", "offset": 7, "dx": 0, "dy": 0}),
    ]
    assert objects[0]["paragraph"]["text"] == "a note"
    images = call(paper, "images", account=VERA)
    assert [(i["id"], i["format"]) for i in images] == [(asset.id, "png")]
    assert call(paper, "shapes")["document"] == []


# ----------------------------------------------------------------------------- cursors and zones
def test_looking_shows_the_zone_and_the_caret_but_locks_nothing(paper):
    type_(paper, "the quick brown fox jumps")
    call(paper, "look", {"paragraph": "b1", "offset": 12, "words": 1})
    zone, caret = paper.presence.of("ann").regions
    assert (zone.start, zone.end, caret.start, caret.end) == (4, 19, 12, 12)
    type_(paper, "!", at=5, account=BEN)  # nothing is held, so the edit goes through


def test_holding_locks_the_zone_for_the_others_and_says_why(paper):
    type_(paper, "the quick brown fox jumps")
    call(paper, "hold", {"paragraph": "b1", "offset": 12, "words": 1})
    with pytest.raises(RequestError) as caught:
        type_(paper, "!", at=5, account=BEN)
    assert caught.value.code == "locked" and "ann" in caught.value.message
    type_(paper, "!", at=0, account=BEN)  # outside the zone
    type_(paper, "?", at=6, account=ANN)  # the holder's own edits are fine
    assert texts(paper) == ["!the q?uick brown fox jumps"]


def test_two_people_cannot_hold_overlapping_zones(paper):
    type_(paper, "the quick brown fox jumps")
    call(paper, "hold", {"paragraph": "b1", "offset": 12, "words": 1})
    with pytest.raises(RequestError) as caught:
        call(paper, "hold", {"paragraph": "b1", "offset": 14, "words": 1}, BEN)
    assert caught.value.code == "locked"


def test_the_zone_width_is_limited_and_the_place_must_exist(paper):
    type_(paper, "abc")
    for bad in (
        {"paragraph": "b1", "offset": 1, "words": 99},
        {"paragraph": "b1", "offset": 9},
        {"paragraph": "b9", "offset": 0},
    ):
        with pytest.raises(RequestError):
            call(paper, "look", bad)


# ----------------------------------------------------------------------------- proposals
def propose(doc, start=4, end=9, replacement="fast", account=AI):
    return call(
        doc,
        "propose",
        {"paragraph": "b1", "start": start, "end": end, "replacement": replacement, "reason": "shorter"},
        account,
    )


def test_only_the_ai_proposes_and_in_act_mode_it_writes_the_text_too(paper):
    type_(paper, "the quick brown fox")
    for account in (ANN, BEN):
        with pytest.raises(RequestError) as caught:
            propose(paper, account=account)
        assert caught.value.code == "forbidden"
    type_(paper, "a ", account=AI_AS_DEPLOYED)
    call(paper, "set_style", {"paragraph": "b1", "style": "title"}, AI_AS_DEPLOYED)
    assert texts(paper) == ["a the quick brown fox"], "D640: in a text the ai writes as in the other apps"


def test_a_proposal_is_listed_and_changes_no_text(paper):
    type_(paper, "the quick brown fox")
    answer = propose(paper)
    assert answer["proposal"] == "s1"
    (item,) = call(paper, "proposals")
    assert (item["author"], item["original"], item["replacement"], item["outdated"]) == ("ai", "quick", "fast", False)
    assert texts(paper) == ["the quick brown fox"]


def test_a_remark_has_no_replacement(paper):
    type_(paper, "the quick brown fox")
    call(paper, "propose", {"paragraph": "b1", "start": 0, "end": 9, "reason": "long"}, AI)
    assert call(paper, "proposals")[0]["replacement"] is None


def test_accepting_edits_as_the_accepter(paper):
    type_(paper, "the quick brown fox")
    propose(paper)
    call(paper, "accept_proposal", {"id": "s1"}, BEN)
    paragraph = call(paper, "paragraphs")["paragraphs"][0]
    assert paragraph["text"] == "the fast brown fox" and [4, "ben", "ai"] in paragraph["runs"]
    assert call(paper, "proposals") == []


def test_an_outdated_proposal_cannot_be_accepted(paper):
    type_(paper, "the quick brown fox")
    propose(paper)
    type_(paper, "X", at=6, account=BEN)
    assert call(paper, "proposals")[0]["outdated"] is True
    with pytest.raises(RequestError) as caught:
        call(paper, "accept_proposal", {"id": "s1"})
    assert caught.value.code == "command_error" and "changed" in caught.value.message


def test_rejecting_and_dismissing(paper):
    type_(paper, "the quick brown fox")
    propose(paper)
    call(paper, "propose", {"paragraph": "b1", "start": 0, "end": 9, "reason": "long"}, AI)
    call(paper, "reject_proposal", {"id": "s1"})
    call(paper, "reject_proposal", {"id": "s2"})
    assert call(paper, "proposals") == []
    summaries = [e["summary"] for e in call(paper, "log")][-2:]
    assert summaries == ["rejected a proposal", "dismissed a remark"]


def test_unknown_proposals_and_ranges_are_refused(paper):
    type_(paper, "abc")
    for name, params, account in (
        ("accept_proposal", {"id": "s9"}, ANN),
        ("reject_proposal", {"id": "s9"}, ANN),
        ("propose", {"paragraph": "b1", "start": 2, "end": 9, "replacement": "x", "reason": "r"}, AI),
        ("propose", {"paragraph": "b9", "start": 0, "end": 1, "replacement": "x", "reason": "r"}, AI),
    ):
        with pytest.raises(RequestError) as caught:
            call(paper, name, params, account)
        assert caught.value.code == "command_error"


# ----------------------------------------------------------------------------- styles (E9.7, E9.8)
def style(doc, style_id):
    return next(s for s in call(doc, "styles") if s["id"] == style_id)


def test_the_styles_come_with_their_css_and_the_paragraphs_answer_lists_the_same(paper):
    listed = call(paper, "styles")
    assert [s["id"] for s in listed][:3] == ["body", "title", "heading-1"]
    heading = style(paper, "heading-1")
    assert heading["based_on"] == "body" and heading["css"]["font-size"] == "19pt"
    assert heading["computed"]["color"] == style(paper, "body")["css"]["color"]  # inherited from Body text
    assert heading["to_name"] is False and heading["purpose"]
    assert call(paper, "paragraphs")["styles"] == listed


def test_changing_a_style_by_properties(paper):
    answer = call(paper, "change_style", {"style": "heading-1", "set": {"color": "#5B4BC4"}, "unset": ["font-weight"]})
    assert answer["revision"] == "main:1"
    heading = style(paper, "heading-1")
    assert heading["css"]["color"] == "#5B4BC4" and "font-weight" not in heading["css"]
    assert style(paper, "heading-2")["computed"]["color"] == style(paper, "body")["computed"]["color"]


def test_changing_a_style_by_its_css_text_replaces_its_own_declarations(paper):
    call(paper, "change_style", {"style": "quote", "text": "font-size: 15pt;\ncolor: #333333;"})
    assert style(paper, "quote")["css"] == {"font-size": "15pt", "color": "#333333"}
    log = [e["summary"] for e in call(paper, "log")]
    assert log[-1].startswith("changed the style quote")


def test_changing_a_style_to_what_it_is_already_is_not_an_edit(paper):
    same = style(paper, "quote")["css"]
    answer = call(paper, "change_style", {"style": "quote", "set": dict(list(same.items())[:2])})
    assert answer["revision"] is None and paper.revision is None


def test_bad_css_is_refused_and_changes_nothing(paper):
    for params in (
        {"style": "quote", "set": {"color": "url(http://example.com/x)"}},
        {"style": "quote", "set": {"position": "absolute"}},
        {"style": "quote", "text": "color: red;\nfont-size: huge"},
        {"style": "quote", "set": {"color": "red"}, "text": "color: blue"},  # one way or the other, not both
        {"style": "nope", "set": {"color": "red"}},
    ):
        with pytest.raises(RequestError) as caught:
            call(paper, "change_style", params)
        assert caught.value.code in {"command_error", "bad_request"}
    assert paper.revision is None


def test_checking_css_names_the_lines_and_changes_nothing_so_viewers_may_do_it(paper):
    answer = call(paper, "check_css", {"text": "color: red;\nfont-size: huge;\nposition: absolute"}, VERA)
    assert answer["css"] == {"color": "red"}
    assert [(p["line"], p["property"]) for p in answer["problems"]] == [(2, "font-size"), (3, "position")]
    good = call(paper, "check_css", {"text": "FONT-WEIGHT: BOLD;color:#fff"})
    assert good["problems"] == [] and good["text"] == "font-weight: bold;\ncolor: #fff;"
    assert paper.revision is None


def test_deviating_makes_a_style_with_a_provisional_name_and_applies_it_in_one_step(paper):
    type_(paper, "Intro")
    answer = call(paper, "deviate_style", {"parent": "heading-1", "paragraphs": ["b1"], "set": {"color": "#D6477A"}})
    assert answer["style"] == "heading-1-changed" and answer["name"] == "Heading 1 (changed)"
    made = style(paper, answer["style"])
    assert (made["based_on"], made["to_name"], made["css"]) == ("heading-1", True, {"color": "#D6477A"})
    assert made["kind"] == "paragraph"  # a deviation keeps its parent's kind (D305)
    assert call(paper, "paragraphs")["paragraphs"][0]["style"] == answer["style"]
    call(paper, "undo")
    assert call(paper, "paragraphs")["paragraphs"][0]["style"] == "body"
    assert all(s["id"] != answer["style"] for s in call(paper, "styles"))


def test_a_second_deviation_from_the_same_style_gets_the_next_free_name(paper):
    first = call(paper, "deviate_style", {"parent": "quote", "paragraphs": [], "set": {"font-size": "16pt"}})
    second = call(paper, "deviate_style", {"parent": "quote", "paragraphs": [], "set": {"font-size": "17pt"}})
    third = call(paper, "deviate_style", {"parent": first["style"], "paragraphs": [], "text": "color: red"})
    assert [first["name"], second["name"], third["name"]] == [
        "Quote (changed)",
        "Quote (changed 2)",
        "Quote (changed 3)",
    ]
    assert first["style"] != second["style"] != third["style"]


def test_a_deviation_must_differ_from_its_parent(paper):
    parent = style(paper, "quote")["computed"]
    for params in (
        {"parent": "quote", "paragraphs": [], "set": {}},
        {"parent": "quote", "paragraphs": [], "set": {"font-size": parent["font-size"]}},
        {"parent": "nope", "paragraphs": [], "set": {"color": "red"}},
        {"parent": "quote", "paragraphs": ["b9"], "set": {"color": "red"}},
    ):
        with pytest.raises(RequestError) as caught:
            call(paper, "deviate_style", params)
        assert caught.value.code == "command_error"
    assert paper.revision is None


def test_naming_a_style_ends_the_invitation(paper):
    made = call(paper, "deviate_style", {"parent": "quote", "paragraphs": [], "set": {"font-size": "16pt"}})
    call(paper, "rename_style", {"style": made["style"], "name": "Epigraph"})
    assert (style(paper, made["style"])["name"], style(paper, made["style"])["to_name"]) == ("Epigraph", False)
    with pytest.raises(RequestError) as caught:
        call(paper, "rename_style", {"style": "quote", "name": "epigraph"})
    assert caught.value.code == "command_error" and "already a style named" in caught.value.message


def test_a_style_is_given_a_heading_level_and_every_style_says_the_level_it_gives(paper):
    assert style(paper, "heading-3")["heading"] == 3 and style(paper, "quote")["heading"] is None
    call(paper, "set_heading_level", {"style": "quote", "level": 2})
    assert style(paper, "quote")["heading"] == 2
    call(paper, "set_heading_level", {"style": "heading-1", "level": "body"})
    assert style(paper, "heading-1")["heading"] is None
    call(paper, "set_heading_level", {"style": "heading-1", "level": None})
    assert style(paper, "heading-1")["heading"] is None, "as its parent, body text"
    for level in (12, "two", 1.5):
        with pytest.raises(RequestError) as caught:
            call(paper, "set_heading_level", {"style": "quote", "level": level})
        assert caught.value.code == "command_error" and "heading level" in caught.value.message


def test_a_heading_level_that_does_not_change_is_no_edit(paper):
    before = paper.revision
    assert call(paper, "set_heading_level", {"style": "heading-2", "level": 2})["revision"] == (
        before.to_data() if before else None
    )


def test_viewers_and_the_ai_as_deployed_do_not_change_styles(paper):
    calls = (
        ("change_style", {"style": "quote", "set": {"color": "red"}}),
        ("deviate_style", {"parent": "quote", "paragraphs": [], "set": {"color": "red"}}),
        ("rename_style", {"style": "quote", "name": "Cite"}),
        ("set_heading_level", {"style": "quote", "level": 1}),
    )
    for name, params in calls:
        with pytest.raises(RequestError) as caught:
            call(paper, name, params, VERA)
        assert caught.value.code == "forbidden"
        with pytest.raises(RequestError) as caught:
            call(paper, name, params, AI_AS_DEPLOYED)
        assert caught.value.code == "forbidden"
    assert paper.revision is None


def test_enter_at_the_end_of_a_deviated_heading_starts_body_text(paper):
    type_(paper, "Intro")
    made = call(paper, "deviate_style", {"parent": "heading-1", "paragraphs": ["b1"], "set": {"color": "#D6477A"}})
    type_(paper, "\n", at=5)
    assert [b["style"] for b in call(paper, "paragraphs")["paragraphs"]] == [made["style"], "body"]


# ----------------------------------------------------------------------------- export to Word (D212)
def test_export_office_returns_docx_bytes_that_round_trip(paper):
    from claudia_composes_io import docx_to_text

    type_(paper, "Hello there")
    answer = call(paper, "export_office", {"format": "docx"})
    assert answer["format"] == "docx"
    assert answer["content_type"] == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    raw = base64.b64decode(answer["data"])
    assert raw[:2] == b"PK"  # a docx is a zip
    assert [b.text for b in docx_to_text(raw).paragraphs] == ["Hello there"]


def test_export_office_drops_open_proposals_rather_than_tracking_them(paper):
    from claudia_composes_io import docx_to_text

    type_(paper, "Hello there")
    call(paper, "propose", {"paragraph": "b1", "start": 0, "end": 5, "reason": "greeting", "replacement": "Hi"}, AI)
    raw = base64.b64decode(call(paper, "export_office", {"format": "docx"})["data"])
    assert [b.text for b in docx_to_text(raw).paragraphs] == ["Hello there"]


def test_export_office_returns_an_odt_that_round_trips_and_says_what_it_lost(paper):
    from claudia_composes_io import odt_to_text

    from claudia_odf_io import problems

    type_(paper, "Hello there")
    answer = call(paper, "export_office", {"format": "odt"})
    assert answer["format"] == "odt"
    assert answer["content_type"] == "application/vnd.oasis.opendocument.text"
    raw = base64.b64decode(answer["data"])
    assert problems(raw) == []
    assert [b.text for b in odt_to_text(raw).paragraphs] == ["Hello there"]
    # who typed which words is not something an odt keeps: the one thing this text loses
    assert answer["losses"] == [{"kind": "authorship", "detail": "", "count": 1}]


def test_export_office_to_odt_names_a_style_property_it_cannot_write(paper):
    type_(paper, "Hello there")
    call(paper, "change_style", {"style": "remark", "set": {"word-spacing": "3pt"}})
    losses = call(paper, "export_office", {"format": "odt"})["losses"]
    assert {"kind": "style-property", "detail": "remark: word-spacing", "count": 1} in losses


def test_export_office_to_docx_says_what_it_cannot_hold(paper):
    type_(paper, "Hello there")
    answer = call(paper, "export_office", {"format": "docx"})
    assert answer["losses"] == [{"kind": "authorship", "detail": "", "count": 1}]
    call(paper, "change_style", {"style": "remark", "set": {"word-spacing": "3pt"}})
    assert {"kind": "style-property", "detail": "remark: word-spacing", "count": 1} in call(
        paper, "export_office", {"format": "docx"}
    )["losses"]


def test_export_office_to_odt_drops_open_proposals_rather_than_tracking_them(paper):
    from claudia_composes_io import odt_to_text

    type_(paper, "Hello there")
    call(paper, "propose", {"paragraph": "b1", "start": 0, "end": 5, "reason": "greeting", "replacement": "Hi"}, AI)
    raw = base64.b64decode(call(paper, "export_office", {"format": "odt"})["data"])
    assert [b.text for b in odt_to_text(raw).paragraphs] == ["Hello there"]
    assert b"tracked-changes" not in read_parts(raw)["content.xml"]


def test_export_office_rejects_an_unknown_format(paper):
    with pytest.raises(RequestError):
        call(paper, "export_office", {"format": "pdf"})


# ---------------------------------------------------------------- tracked changes and dates in an export (D411)
@pytest.fixture
def dated_paper():
    """A text with known times: typed 2026-01-02, a proposal 2026-03-04, typed again 2026-11-11; from then on its
    clock says 2026-11-25 (an export dated by it)."""
    times = chain(
        ["2026-01-02T03:04:05Z", "2026-03-04T05:06:07Z", "2026-11-11T17:13:05Z"], repeat("2026-11-25T08:09:10Z")
    )
    doc = Document(TextModel(), store=MemoryStore(), clock=lambda: next(times))
    type_(doc, "Hello there")
    call(doc, "propose", {"paragraph": "b1", "start": 0, "end": 5, "reason": "greeting", "replacement": "Hi"}, AI)
    type_(doc, "!", at=11)
    return doc


def exported(doc, fmt, **params):
    return base64.b64decode(call(doc, "export_office", {"format": fmt, **params})["data"])


def test_tracked_changes_are_written_when_asked_for_and_dated_when_the_proposal_was_made(dated_paper):
    from lxml import etree

    from claudia_odf_io import NS

    raw = exported(dated_paper, "odt", tracked_changes=True)
    root = etree.fromstring(read_parts(raw)["content.xml"])
    dates = {d.text for d in root.iterfind(".//office:change-info/dc:date", NS)}
    assert dates == {"2026-03-04T05:06:07Z"}
    authors = {a.text for a in root.iterfind(".//office:change-info/dc:creator", NS)}
    assert authors == {AI.user}


def test_an_odt_says_when_it_was_made_and_last_changed_and_by_whom(dated_paper):
    from claudia_odf_io import read_info

    info = read_info(read_parts(exported(dated_paper, "odt"))["meta.xml"])
    assert (info.created, info.creator) == ("2026-01-02T03:04:05Z", ANN.user)
    assert (info.modified, info.modifier) == ("2026-11-11T17:13:05Z", ANN.user)


def test_a_docx_says_when_it_was_made_and_last_changed_and_by_whom_and_not_what_wrote_it(dated_paper):
    core = read_parts(exported(dated_paper, "docx"))["docProps/core.xml"].decode()
    assert "2026-01-02T03:04:05Z" in core and "2026-11-11T17:13:05Z" in core
    assert f">{ANN.user}</dc:creator>" in core and f">{ANN.user}</cp:lastModifiedBy>" in core
    assert "python-docx" not in core and "2013" not in core


def test_a_viewer_receives_who_wrote_which_words_as_part_of_the_content(paper):
    """SEC-22, decided (D1261, note of 2026-11-25): who wrote which stretch is content, as on paper where a viewer sees
    the handwriting, so a viewer receives the runs; this guards the decision, it is not a leak."""
    type_(paper, "Hello there")
    paragraph = call(paper, "paragraphs", {}, VERA)["paragraphs"][0]
    assert {run[1] for run in paragraph["runs"]} == {ANN.user}  # [length, author, …]


def test_a_viewers_odt_and_docx_say_nothing_the_history_holds(dated_paper):
    """SEC-26 (D2008): a viewer cannot read the history, so her export says neither who made or changed the text nor
    when; her open proposals keep who made them (who wrote what is content, SEC-22) but are dated with the export."""
    from lxml import etree

    from claudia_odf_io import NS, read_info

    odt = base64.b64decode(call(dated_paper, "export_office", {"format": "odt", "tracked_changes": True}, VERA)["data"])
    info = read_info(read_parts(odt)["meta.xml"])
    assert (info.creator, info.created, info.modifier, info.modified) == (None, None, None, None)
    content = etree.fromstring(read_parts(odt)["content.xml"])
    dates = {d.text for d in content.iterfind(".//office:change-info/dc:date", NS)}
    assert dates == {"2026-11-25T08:09:10Z"}  # the time of the export, by the document's clock
    assert {a.text for a in content.iterfind(".//office:change-info/dc:creator", NS)} == {AI.user}
    docx = read_parts(
        base64.b64decode(call(dated_paper, "export_office", {"format": "docx", "tracked_changes": True}, VERA)["data"])
    )
    core = docx["docProps/core.xml"].decode()
    assert ANN.user not in core and "2026-01-02" not in core and "2026-11-11" not in core
    changes = re.findall(r'w:date="([^"]+)"', docx["word/document.xml"].decode())
    assert changes and set(changes) == {"2026-11-25T08:09:10Z"}


def test_tracked_changes_in_an_odt_leave_no_proposal_loss(dated_paper):
    losses = call(dated_paper, "export_office", {"format": "odt", "tracked_changes": True})["losses"]
    assert not [loss for loss in losses if loss["kind"] == "proposal"]


def test_without_tracked_changes_the_open_proposal_is_a_loss(dated_paper):
    losses = call(dated_paper, "export_office", {"format": "odt"})["losses"]
    assert {"kind": "proposal", "detail": "", "count": 1} in losses


def test_a_docx_with_tracked_changes_dates_them_too(dated_paper):
    import re

    raw = exported(dated_paper, "docx", tracked_changes=True)
    xml = read_parts(raw)["word/document.xml"].decode()
    assert set(re.findall(r'w:date="([^"]*)"', xml)) == {"2026-03-04T05:06:07Z"}
    assert "<w:ins " in xml


def test_tracked_changes_default_to_off(dated_paper):
    assert b"tracked-changes" not in read_parts(exported(dated_paper, "odt"))["content.xml"]
    assert "<w:ins " not in read_parts(exported(dated_paper, "docx"))["word/document.xml"].decode()


# --------------------------------------------------------------------- floating and turning objects (rotation-ui)
def text_with_a_note(paper):
    from claudia_composes import ParagraphAnchor
    from claudia_core import ObjectBody, VisualObject, paragraph_for

    type_(paper, "a text with a note")
    box = ObjectBody("o1", "text", 200, 80, "plain-box", paragraph_for("o1", "body", "a note"))
    paper.model.insert_object(VisualObject(box, ParagraphAnchor("b1", 2)))


def anchor_of(paper):
    (obj,) = [o for o in call(paper, "objects")["objects"] if o["id"] == "o1"]
    return obj["anchor"]


def test_an_object_floats_at_an_offset_from_the_character_it_hangs_from(paper):
    text_with_a_note(paper)
    call(paper, "move_object", {"id": "o1", "paragraph": "b1", "offset": 7, "dx": 260, "dy": -48})
    assert anchor_of(paper) == {"kind": "paragraph", "holder": "b1", "offset": 7, "dx": 260, "dy": -48}


def test_moving_to_another_character_without_an_offset_keeps_the_offset_the_object_has(paper):
    text_with_a_note(paper)
    call(paper, "move_object", {"id": "o1", "paragraph": "b1", "offset": 7, "dx": 260, "dy": -48})
    call(paper, "move_object", {"id": "o1", "paragraph": "b1", "offset": 9})
    assert anchor_of(paper) == {"kind": "paragraph", "holder": "b1", "offset": 9, "dx": 260, "dy": -48}


def test_an_offset_out_of_reach_is_refused(paper):
    text_with_a_note(paper)
    with pytest.raises(RequestError, match="offset") as caught:
        call(paper, "move_object", {"id": "o1", "paragraph": "b1", "offset": 7, "dx": 10001})
    assert caught.value.code == "command_error"


def test_an_object_in_a_text_turns_and_keeps_its_anchor(paper):
    text_with_a_note(paper)
    call(paper, "move_object", {"id": "o1", "paragraph": "b1", "offset": 7, "dx": 40, "dy": 10})
    call(paper, "rotate_object", {"id": "o1", "rotation": -90})
    (obj,) = call(paper, "objects")["objects"]
    assert obj["rotation"] == 270
    assert obj["anchor"]["dx"] == 40 and obj["anchor"]["offset"] == 7


def test_what_a_person_types_at_an_objects_place_goes_after_it(paper):
    """UX-108 (D2018)."""
    text_with_a_note(paper)
    call(paper, "move_object", {"id": "o1", "paragraph": "b1", "offset": 7})
    type_(paper, "typed ", at=7)
    assert call(paper, "objects")["objects"][0]["anchor"]["offset"] == 7


def test_words_put_in_place_of_others_stay_in_front_of_the_object_behind_them(paper):
    text_with_a_note(paper)
    call(paper, "move_object", {"id": "o1", "paragraph": "b1", "offset": 4})
    type_(paper, "Longer", at=0, end=4)
    assert call(paper, "objects")["objects"][0]["anchor"]["offset"] == 6


def test_the_ai_as_deployed_does_not_turn_objects_in_a_text(paper):
    text_with_a_note(paper)
    with pytest.raises(RequestError) as caught:
        call(paper, "rotate_object", {"id": "o1", "rotation": 10}, AI_AS_DEPLOYED)
    assert caught.value.code in {"forbidden", "command_error"}


def test_the_floating_objects_of_all_paragraphs_are_listed_back_to_front_as_the_texts_one_stack_has_them(paper):
    """CODE-136, D1754: the one in front is listed last, wherever it hangs, so print and the editor draw it on top."""
    from claudia_composes import ParagraphAnchor, SplitParagraph
    from claudia_core import ObjectBody, VisualObject, paragraph_for

    type_(paper, "first second")
    paper.execute(SplitParagraph("b1", 6, "b2", "body"), author="ann")
    for object_id, paragraph in (("behind", "b2"), ("front", "b1")):
        body = ObjectBody(object_id, "text", 200, 80, "plain-box", paragraph_for(object_id, "body", "a note"))
        paper.model.insert_object(VisualObject(body, ParagraphAnchor(paragraph, 0)))
    assert [o["id"] for o in call(paper, "objects", account=VERA)["objects"]] == ["behind", "front"]
