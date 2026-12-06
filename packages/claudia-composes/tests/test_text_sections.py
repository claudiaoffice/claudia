"""Sections of a text and moving them (E9.12): what the outline panel and the corkboard (E16.4) list, and the one
command that moves a section, ``MoveParagraphs`` (D1105's ``move_section``)."""

from __future__ import annotations

import pytest

from claudia_composes import (
    InsertText,
    JoinParagraphs,
    MoveParagraphs,
    ParagraphsMoved,
    SplitParagraph,
    TextModel,
    TextRange,
)
from claudia_core import (
    Document,
    MemoryStore,
    Paragraph,
    Refusal,
    RegionHeld,
    Run,
    Section,
    UndoConflict,
    encode,
)
from claudia_core.testing import FakeClock

#: The text of every test: (id, style, words). Paragraph b2 stands before the first heading.
TEXT = [
    ("b1", "title", "Field study"),
    ("b2", "body", "A note before any heading."),
    ("b3", "heading-1", "Introduction"),
    ("b4", "body", "Why gardens."),
    ("b5", "heading-1", "Methods"),
    ("b6", "heading-2", "Sites"),
    ("b7", "body", "Three gardens."),
    ("b8", "heading-2", "Interviews"),
    ("b9", "body", "Twelve people."),
    ("b10", "heading-1", "Results"),
    ("b11", "body", "Much grew."),
]


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def doc(clock):
    paragraphs = [Paragraph(i, style, words, (Run(len(words), "ann"),)) for i, style, words in TEXT]
    return Document(TextModel(paragraphs), store=MemoryStore(), clock=clock.time, lock_clock=clock.lock_time)


def order(doc):
    return [paragraph.id for paragraph in doc.model.paragraphs]


ORIGINAL = [i for i, _, _ in TEXT]
METHODS = ["b5", "b6", "b7", "b8", "b9"]


# ----------------------------------------------------------------------------- moving
@pytest.mark.must_not_break("E9.12")
def test_moving_a_section_keeps_every_paragraph_once_and_one_undo_puts_it_back(doc):
    """The key risk of E9.12: a move that loses, doubles or splits the paragraphs of a section."""
    doc.execute(MoveParagraphs("b5", "b9", None), author="ann")  # Methods to the end
    assert order(doc) == ["b1", "b2", "b3", "b4", "b10", "b11", *METHODS]
    assert [p.text for p in doc.model.paragraphs if p.id == "b7"] == ["Three gardens."]
    doc.undo("ann")
    assert order(doc) == ORIGINAL
    doc.redo("ann")
    assert order(doc) == ["b1", "b2", "b3", "b4", "b10", "b11", *METHODS]


def test_a_section_moves_before_a_paragraph(doc):
    doc.execute(MoveParagraphs("b10", "b11", "b3"), author="ann")  # Results before Introduction
    assert order(doc) == ["b1", "b2", "b10", "b11", "b3", "b4", *METHODS]


def test_the_clients_are_told_what_moved_where(doc):
    told: list = []
    doc.subscribe(lambda event: told.append(event) if isinstance(event, ParagraphsMoved) else None)
    doc.execute(MoveParagraphs("b10", "b11", "b5"), author="ann")
    assert told == [ParagraphsMoved("b10", "b11", "b5")]
    assert told[0].to_data() == {"type": "move", "first": "b10", "last": "b11", "before": "b5"}


@pytest.mark.parametrize(
    "bad",
    [
        MoveParagraphs("b5", "b9", "b7"),  # into itself
        MoveParagraphs("b9", "b5", None),  # last before first
        MoveParagraphs("b5", "b9", "b10"),  # where it is already
        MoveParagraphs("nope", "b9", None),
        MoveParagraphs("b5", "b9", "nope"),
    ],
)
def test_a_move_that_makes_no_sense_is_refused_and_changes_nothing(doc, bad):
    with pytest.raises((Refusal, KeyError)):
        doc.execute(bad, author="ann")
    assert order(doc) == ORIGINAL


def test_moving_changes_the_structure_so_numbers_are_counted_again(doc):
    before = doc.model.structure_version
    doc.execute(MoveParagraphs("b10", "b11", "b3"), author="ann")
    assert doc.model.structure_version != before


def test_a_move_travels_as_data_and_reads_back_the_same():
    undo = MoveParagraphs("b5", "b9", "b10", ("b5", "b6", "b7", "b8", "b9"))
    for move in (MoveParagraphs("b5", "b9", "b3"), MoveParagraphs("b5", "b9", None), undo):
        assert TextModel.registry.decode(encode(move)) == move


# ----------------------------------------------------------------------------- colleagues
def test_a_colleague_typing_inside_the_section_does_not_stop_it_and_keeps_typing_there(doc):
    doc.lock("ben", [TextRange("b7", 0, 5)], ttl=5)
    doc.execute(MoveParagraphs("b5", "b9", None), author="ann")
    assert doc.presence.of("ben").regions == (TextRange("b7", 0, 5),)
    doc.execute(InsertText("b7", 5, " big"), author="ben")
    assert doc.model.paragraph("b7").text == "Three big gardens."


def test_a_colleague_writing_at_the_drop_point_refuses_the_move(doc):
    doc.lock("ben", [TextRange("b3", 0, 5)], ttl=5)
    with pytest.raises(RegionHeld):
        doc.execute(MoveParagraphs("b10", "b11", "b3"), author="ann")
    assert order(doc) == ORIGINAL


def test_a_colleague_writing_at_the_end_refuses_a_move_to_the_end(doc):
    doc.lock("ben", [TextRange("b11", 8, 10)], ttl=5)
    with pytest.raises(RegionHeld):
        doc.execute(MoveParagraphs("b5", "b9", None), author="ann")


def test_undo_after_a_colleague_typed_in_the_section_moves_it_back(doc):
    doc.execute(MoveParagraphs("b5", "b9", None), author="ann")
    doc.execute(InsertText("b7", 0, "Only "), author="ben")
    doc.undo("ann")
    assert order(doc) == ORIGINAL
    assert doc.model.paragraph("b7").text == "Only Three gardens."


def test_undo_takes_along_a_paragraph_a_colleague_split_off_the_end_of_the_section(doc):
    doc.execute(MoveParagraphs("b5", "b9", None), author="ann")
    doc.execute(SplitParagraph("b9", 6, "b12", "body"), author="ben")
    doc.undo("ann")
    assert order(doc) == [*ORIGINAL[:9], "b12", "b10", "b11"]


def test_undo_is_refused_when_the_first_paragraph_of_the_section_was_joined_away(doc):
    doc.execute(MoveParagraphs("b10", "b11", "b3"), author="ann")  # b2, b10, b11, b3, …
    doc.execute(JoinParagraphs("b10", "b2", len("A note before any heading.")), author="ben")
    with pytest.raises(UndoConflict):
        doc.undo("ann")


@pytest.mark.must_not_break("E9.12")
def test_undo_is_refused_when_a_colleague_dropped_a_section_inside_the_one_moved(doc):
    """Ann's undo would carry Ben's section along: it lies between the first and the last paragraph Ann moved."""
    doc.execute(MoveParagraphs("b3", "b4", "b10"), author="ann")  # Introduction after Methods
    doc.execute(MoveParagraphs("b10", "b11", "b4"), author="ben")  # Results between Introduction and its paragraph
    moved = order(doc)
    with pytest.raises(UndoConflict):
        doc.undo("ann")
    assert order(doc) == moved


def test_undo_is_refused_when_a_colleague_took_part_of_the_section_away(doc):
    doc.execute(MoveParagraphs("b5", "b9", None), author="ann")
    doc.execute(MoveParagraphs("b6", "b7", "b10"), author="ben")  # Sites out of Methods
    with pytest.raises(UndoConflict):
        doc.undo("ann")


def test_undo_after_a_colleague_split_and_joined_inside_the_section_still_moves_it_back(doc):
    doc.execute(MoveParagraphs("b5", "b9", None), author="ann")
    doc.execute(SplitParagraph("b7", 5, "b12", "body"), author="ben")
    doc.execute(JoinParagraphs("b9", "b8", len("Interviews")), author="ben")
    doc.undo("ann")
    assert order(doc) == ["b1", "b2", "b3", "b4", "b5", "b6", "b7", "b12", "b8", "b10", "b11"]


def test_a_move_follows_joins_and_splits_of_colleagues_and_keeps_its_shape_when_redacted():
    move = MoveParagraphs("b5", "b9", "b3")
    assert move.shifted_by(JoinParagraphs("b9", "b8", 10)) == MoveParagraphs("b5", "b8", "b3")
    assert move.shifted_by(JoinParagraphs("b7", "b6", 5)) is move  # inside the section: it still runs to b9
    assert move.shifted_by(JoinParagraphs("b3", "b2", 4)) is None  # the drop point went into another paragraph
    assert move.shifted_by(SplitParagraph("b6", 2, "b12", "body")) is move
    assert move.shifted_by(InsertText("b7", 0, "x")) is move
    undo = MoveParagraphs("b5", "b7", "b8", ("b5", "b6", "b7"))
    assert undo.shifted_by(SplitParagraph("b6", 2, "b12", "body")).paragraphs == ("b5", "b6", "b12", "b7")
    assert undo.shifted_by(JoinParagraphs("b7", "b6", 5)) == MoveParagraphs("b5", "b6", "b8", ("b5", "b6"))
    assert move.redacted() is move
    assert (move.label, move.summary) == ("Move section", "moved a section")


# ----------------------------------------------------------------------------- sections
def test_the_sections_are_the_headings_with_their_last_paragraph_and_the_title_starts_none(doc):
    assert doc.model.structure.sections() == [
        Section("b3", 1, "b4", 2),
        Section("b5", 1, "b9", 5),
        Section("b6", 2, "b7", 2),
        Section("b8", 2, "b9", 2),
        Section("b10", 1, "b11", 2),
    ]


def test_the_sections_follow_a_move(doc):
    doc.execute(MoveParagraphs("b5", "b9", None), author="ann")
    assert [(s.heading, s.last) for s in doc.model.structure.sections()][-3:] == [
        ("b5", "b9"),
        ("b6", "b7"),
        ("b8", "b9"),
    ]


def test_a_text_without_headings_has_no_sections():
    assert TextModel().structure.sections() == []
    assert Document(TextModel(), store=MemoryStore()).model.structure.sections() == []
