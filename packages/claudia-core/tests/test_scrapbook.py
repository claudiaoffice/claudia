"""A person's scrapbook (E16.8, D2121): notes, folders and pins, and how they are kept as the blocks of her private
notes."""

from __future__ import annotations

import json

import pytest
from test_assets import gif_bytes, png_bytes

from claudia_core import (
    MAX_NOTE_CHARS,
    Pin,
    Scrapbook,
    ScrapbookRefusal,
    UnreadableScrapbook,
)

NOW = "2026-12-05T10:00:00.000Z"
LATER = "2026-12-05T11:00:00.000Z"
PICTURE = png_bytes(3, 2)


def jotted(*texts: str) -> Scrapbook:
    book = Scrapbook()
    for number, text in enumerate(texts, start=1):
        book = book.jot(f"n{number}", text, made=NOW)
    return book


# --- notes --------------------------------------------------------------------------------------------------------


def test_a_new_scrapbook_is_empty() -> None:
    book = Scrapbook()
    assert (book.notes, book.folders, book.inbox, book.media) == ((), (), (), ())


def test_a_jotted_note_lands_in_the_inbox_with_its_text_and_time() -> None:
    book = Scrapbook().jot("n1", "Is 11 % weather-corrected?", made=NOW)
    (note,) = book.inbox
    assert (note.id, note.text, note.made, note.folder, note.image, note.pins) == (
        "n1",
        "Is 11 % weather-corrected?",
        NOW,
        None,
        None,
        (),
    )
    assert note.kind == "text"


def test_an_image_note_keeps_the_picture_and_shows_in_media_and_the_inbox() -> None:
    book = Scrapbook().add_image("n1", PICTURE, made=NOW, text="Boiler room, school 7")
    (note,) = book.media
    assert note.kind == "image"
    assert note.text == "Boiler room, school 7"
    assert book.image(note) == PICTURE
    assert book.inbox == (note,)


def test_something_that_is_not_a_picture_is_refused() -> None:
    with pytest.raises(ScrapbookRefusal):
        Scrapbook().add_image("n1", b"not a picture", made=NOW)


def test_a_note_can_be_edited_and_removed() -> None:
    book = jotted("first", "second").edit("n1", "first, better")
    assert [note.text for note in book.notes] == ["first, better", "second"]
    assert [note.id for note in book.remove("n1").notes] == ["n2"]


def test_removing_the_last_note_of_a_picture_lets_the_picture_go() -> None:
    book = Scrapbook().add_image("n1", PICTURE, made=NOW).add_image("n2", PICTURE, made=NOW)
    assert len(book.remove("n1").images) == 1
    assert book.remove("n1").remove("n2").images == {}


def test_an_id_is_used_once() -> None:
    with pytest.raises(ScrapbookRefusal):
        jotted("first").jot("n1", "again", made=LATER)


def test_a_note_that_is_not_there_is_refused() -> None:
    with pytest.raises(ScrapbookRefusal):
        Scrapbook().edit("nowhere", "text")


def test_a_text_note_is_not_empty_and_not_too_long() -> None:
    with pytest.raises(ScrapbookRefusal):
        Scrapbook().jot("n1", "   ", made=NOW)
    with pytest.raises(ScrapbookRefusal):
        Scrapbook().jot("n1", "x" * (MAX_NOTE_CHARS + 1), made=NOW)


def test_search_finds_notes_by_their_words_whatever_the_letter_case() -> None:
    book = jotted("Tariff rises 3 %/yr", "Rounding: 2 decimals", "Ask Mara about the TARIFF sheet")
    assert [note.id for note in book.search("tariff")] == ["n1", "n3"]
    assert book.search("   ") == book.notes


# --- folders ------------------------------------------------------------------------------------------------------


def test_a_note_filed_into_a_folder_leaves_the_inbox() -> None:
    book = jotted("first", "second").make_folder("f1", "Interviews").file("n1", "f1")
    assert [note.id for note in book.in_folder("f1")] == ["n1"]
    assert [note.id for note in book.inbox] == ["n2"]


def test_a_note_is_in_one_folder_at_a_time_and_can_go_back_to_the_inbox() -> None:
    book = jotted("first").make_folder("f1", "Interviews").make_folder("f2", "Sources")
    book = book.file("n1", "f1").file("n1", "f2")
    assert (book.in_folder("f1"), [note.id for note in book.in_folder("f2")]) == ((), ["n1"])
    assert [note.id for note in book.file("n1", None).inbox] == ["n1"]


def test_folder_names_are_unique_whatever_the_letter_case() -> None:
    book = Scrapbook().make_folder("f1", "Interviews")
    with pytest.raises(ScrapbookRefusal):
        book.make_folder("f2", "interviews")
    with pytest.raises(ScrapbookRefusal):
        book.make_folder("f2", " ")


def test_a_folder_can_be_renamed() -> None:
    book = Scrapbook().make_folder("f1", "Interviews").rename_folder("f1", "Talks")
    assert [folder.name for folder in book.folders] == ["Talks"]


def test_removing_a_folder_puts_its_notes_back_into_the_inbox() -> None:
    book = jotted("first").make_folder("f1", "Interviews").file("n1", "f1").remove_folder("f1")
    assert (book.folders, [note.id for note in book.inbox]) == ((), ["n1"])


def test_a_note_cannot_be_filed_into_a_folder_that_is_not_there() -> None:
    with pytest.raises(ScrapbookRefusal):
        jotted("first").file("n1", "nowhere")


# --- pins ---------------------------------------------------------------------------------------------------------


def test_a_note_can_be_pinned_to_several_spots_and_unpinned() -> None:
    first, second = Pin("p-4-1", "heating demand fell by 11 %"), Pin("p-2-3")
    book = jotted("Is 11 % weather-corrected?").pin("n1", first).pin("n1", second)
    assert book.notes[0].pins == (first, second)
    assert book.unpin("n1", first).notes[0].pins == (second,)


def test_pinning_to_the_same_spot_twice_keeps_one_pin() -> None:
    pin = Pin("p-4-1", "heating demand")
    assert jotted("note").pin("n1", pin).pin("n1", pin).notes[0].pins == (pin,)


def test_a_pin_needs_an_element_and_a_quote_is_not_empty() -> None:
    with pytest.raises(ScrapbookRefusal):
        Pin("")
    with pytest.raises(ScrapbookRefusal):
        Pin("p-1", "")


def test_the_notes_pinned_to_an_element_are_found() -> None:
    book = jotted("a", "b").pin("n1", Pin("p-1")).pin("n2", Pin("p-2")).pin("n2", Pin("p-1", "word"))
    assert [note.id for note in book.pinned_to("p-1")] == ["n1", "n2"]


# --- sharing a copy (D1113, D2124) --------------------------------------------------------------------------------


def test_a_shared_note_is_marked_with_when_and_otherwise_stays_as_it_was() -> None:
    book = jotted("Is 11 % weather-corrected?").pin("n1", Pin("p-1"))
    shared = book.mark_shared("n1", at=LATER)
    (note,) = shared.notes
    assert note.shared == LATER
    assert (note.text, note.made, note.pins, note.folder) == ("Is 11 % weather-corrected?", NOW, (Pin("p-1"),), None)
    assert book.notes[0].shared is None


def test_sharing_again_moves_the_mark_to_the_latest_time() -> None:
    later_still = "2026-12-05T12:00:00.000Z"
    assert jotted("a").mark_shared("n1", at=LATER).mark_shared("n1", at=later_still).notes[0].shared == later_still


def test_a_note_that_is_not_there_cannot_be_marked_as_shared() -> None:
    with pytest.raises(ScrapbookRefusal):
        jotted("a").mark_shared("n9", at=LATER)


def test_a_scrapbook_kept_before_the_mark_existed_reads_as_never_shared() -> None:
    record, *pictures = jotted("a").to_payloads()
    data = json.loads(record)
    del data["notes"][0]["shared"]
    book = Scrapbook.from_payloads([json.dumps(data).encode(), *pictures])
    assert book.notes[0].shared is None


# --- how it is kept -----------------------------------------------------------------------------------------------


def full_scrapbook() -> Scrapbook:
    return (
        Scrapbook()
        .jot("n1", "Is 11 % weather-corrected?", made=NOW)
        .add_image("n2", PICTURE, made=LATER, text="Boiler room")
        .add_image("n3", gif_bytes(2, 2), made=LATER)
        .make_folder("f1", "Interviews")
        .file("n1", "f1")
        .pin("n1", Pin("p-4-1", "fell by 11 %"))
        .pin("n2", Pin("s-4"))
        .mark_shared("n2", at=LATER)
    )


def test_a_scrapbook_comes_back_from_its_blocks_as_it_was() -> None:
    book = full_scrapbook()
    assert Scrapbook.from_payloads(book.to_payloads()) == book


def test_the_record_comes_first_and_each_picture_is_a_block_of_its_own() -> None:
    record, *pictures = full_scrapbook().to_payloads()
    assert json.loads(record)["format"] == "claudia-scrapbook"
    assert pictures == [PICTURE, gif_bytes(2, 2)]


def test_private_notes_that_hold_nothing_are_an_empty_scrapbook() -> None:
    assert Scrapbook.from_payloads([]) == Scrapbook()


def test_the_blocks_are_the_same_for_the_same_scrapbook() -> None:
    assert full_scrapbook().to_payloads() == full_scrapbook().to_payloads()


def test_a_scrapbook_of_a_newer_version_is_refused() -> None:
    record, *pictures = full_scrapbook().to_payloads()
    newer = json.dumps({**json.loads(record), "version": 99}).encode()
    with pytest.raises(UnreadableScrapbook, match="newer"):
        Scrapbook.from_payloads([newer, *pictures])


def test_a_picture_that_does_not_match_its_id_is_refused() -> None:
    record, first, _second = full_scrapbook().to_payloads()
    with pytest.raises(UnreadableScrapbook):
        Scrapbook.from_payloads([record, first, png_bytes(9, 9)])


def test_a_record_that_is_not_a_scrapbook_is_refused() -> None:
    for record in (b"not json", b"[]", json.dumps({"format": "something else", "version": 1}).encode()):
        with pytest.raises(UnreadableScrapbook):
            Scrapbook.from_payloads([record])


def broken(change) -> list[bytes]:
    record, *pictures = full_scrapbook().to_payloads()
    data = json.loads(record)
    change(data)
    return [json.dumps(data).encode(), *pictures]


@pytest.mark.parametrize(
    "change",
    [
        lambda data: data["notes"][0].update(folder="nowhere"),
        lambda data: data["notes"][1].update(image="0" * 64),
        lambda data: data["notes"][0].update(id=7),
        lambda data: data["notes"][0].update(pins=[{"element": f"p-{n}", "quote": None} for n in range(51)]),
        lambda data: data["notes"].append(dict(data["notes"][0])),
        lambda data: data["folders"].append({"id": "f2", "name": "INTERVIEWS"}),
        lambda data: data.pop("notes"),
        lambda data: data.update(version="one"),
        lambda data: data["notes"].pop(2),
    ],
    ids=[
        "folder not there",
        "image not there",
        "id not a text",
        "too many pins",
        "id twice",
        "folder name twice",
        "no notes",
        "no version",
        "an image no note shows",
    ],
)
def test_a_record_that_breaks_the_rules_is_refused(change) -> None:
    with pytest.raises(UnreadableScrapbook):
        Scrapbook.from_payloads(broken(change))


def test_the_limits_hold(monkeypatch: pytest.MonkeyPatch) -> None:
    from claudia_core import scrapbook

    monkeypatch.setattr(scrapbook, "MAX_NOTES", 1)
    monkeypatch.setattr(scrapbook, "MAX_FOLDERS", 1)
    monkeypatch.setattr(scrapbook, "MAX_PINS", 1)
    book = jotted("one").make_folder("f1", "One").pin("n1", Pin("p-1"))
    for change in (
        lambda: book.jot("n2", "two", made=NOW),
        lambda: book.make_folder("f2", "Two"),
        lambda: book.pin("n1", Pin("p-2")),
    ):
        with pytest.raises(ScrapbookRefusal):
            change()


def test_a_folder_id_is_used_once() -> None:
    with pytest.raises(ScrapbookRefusal):
        Scrapbook().make_folder("f1", "One").make_folder("f1", "Two")


def test_an_image_note_may_lose_its_text_but_a_text_note_may_not() -> None:
    book = Scrapbook().add_image("n1", PICTURE, made=NOW, text="caption").jot("n2", "text", made=NOW)
    assert book.edit("n1", "").notes[0].text == ""
    with pytest.raises(ScrapbookRefusal):
        book.edit("n2", " ")


def test_a_scrapbook_whose_picture_is_missing_is_refused() -> None:
    record, first, _second = full_scrapbook().to_payloads()
    with pytest.raises(UnreadableScrapbook):
        Scrapbook.from_payloads([record, first])


# ------------------------------------------------------------------ the glasses she wears (E17.6, D1857)
def test_the_glasses_she_wears_are_kept_in_the_same_record():
    from claudia_core import Scrapbook, WornGlasses

    worn = WornGlasses(("spelling",), (("spelling", "b1", 11, 17, "Adress"),))
    book = Scrapbook().jot("n1", "a note", made="2026-12-06T10:00:00Z").wearing(worn)
    kept = Scrapbook.from_payloads(book.to_payloads())
    assert kept.glasses == worn
    assert kept.notes == book.notes
    assert kept.remove("n1").glasses == worn  # a change to the notes keeps the glasses


def test_a_record_without_glasses_wears_none_and_stays_as_it_was():
    from claudia_core import Scrapbook, WornGlasses

    record = json.loads(Scrapbook().to_payloads()[0])
    assert "glasses" not in record
    assert Scrapbook.from_payloads(Scrapbook().to_payloads()).glasses == WornGlasses()


def test_what_is_not_a_name_or_a_dismissal_is_left_out_of_the_glasses():
    from claudia_core import WornGlasses

    data = {
        "on": ["spelling", "", 3, "spelling"],
        "dismissed": [["spelling", "b1", 1, 2, "x"], ["spelling", "b1", True, 2, "x"], ["short"], "nonsense"],
    }
    assert WornGlasses.from_data(data) == WornGlasses(("spelling",), (("spelling", "b1", 1, 2, "x"),))
    assert WornGlasses.from_data(None) == WornGlasses()


def test_only_the_latest_dismissals_are_kept():
    from claudia_core import Scrapbook, WornGlasses
    from claudia_core.scrapbook import MAX_DISMISSED

    many = tuple(("spelling", "b1", i, i + 1, "x") for i in range(MAX_DISMISSED + 5))
    assert Scrapbook().wearing(WornGlasses(("spelling",), many)).glasses.dismissed == many[-MAX_DISMISSED:]
