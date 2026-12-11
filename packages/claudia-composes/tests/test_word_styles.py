"""Word styles in a composes text (E9.35, D2241, D2242): some words of a paragraph take a style named by purpose, at
most one per character, kept on their runs so that they follow every edit, split, join and undo."""

from __future__ import annotations

import pytest

from claudia_composes import (
    InsertText,
    JoinParagraphs,
    SetStyle,
    SetWordStyle,
    SplitParagraph,
    TextModel,
)
from claudia_core import (
    WORD_KIND,
    CreateStyle,
    DeleteText,
    Document,
    Footprint,
    MemoryStore,
    Spot,
    StyleDef,
    plan_delete_style,
)
from claudia_core.errors import Refusal
from claudia_core.paragraphs import Paragraph


def text(*paragraphs: str) -> Document:
    """A text with one paragraph per argument, ``b1``, ``b2`` …, all written by Ann."""
    doc = Document(TextModel.empty(), store=MemoryStore())
    doc.execute(InsertText("b1", 0, paragraphs[0]), author="ann")
    at = len(paragraphs[0])
    for n, words in enumerate(paragraphs[1:], start=2):
        doc.execute(SplitParagraph(f"b{n - 1}", at, f"b{n}", "body"), author="ann")
        doc.execute(InsertText(f"b{n}", 0, words), author="ann")
        at = len(words)
    return doc


def paragraph(doc: Document, pid: str = "b1") -> Paragraph:
    return doc.model.paragraph(pid)


def styled(p: Paragraph) -> list[tuple[str, str | None]]:
    """The words of the paragraph, cut where their word style changes, with that word style."""
    out: list[tuple[str, str | None]] = []
    at = 0
    for run in p.runs:
        words = p.text[at : at + run.length]
        if out and out[-1][1] == run.word_style:
            out[-1] = (out[-1][0] + words, run.word_style)
        else:
            out.append((words, run.word_style))
        at += run.length
    return out


# ------------------------------------------------------------------------------------------------- the built-ins
def test_a_new_text_has_the_built_in_word_styles():
    book = TextModel.empty().styles
    words = [s for s in book if s.kind == WORD_KIND]
    assert [s.name for s in words] == [
        "Emphasis",
        "Strong",
        "Code",
        "Foreign word",
        "Small caps",
        "Raised",
        "Lowered",
        "Link",
    ]
    assert all(s.origin == "builtin" and s.purpose for s in words)
    assert book.get("emphasis").css == {"font-style": "opposite"}
    assert book.get("strong").css == {"font-weight": "bolder"}


# ------------------------------------------------------------------------------------------------- applying
@pytest.mark.must_not_break("E9.35")
def test_a_word_style_goes_on_some_words_keeps_who_wrote_them_and_undo_takes_it_off():
    """The key risk of E9.35: styling a few words must change only those words, keep who wrote them, and come off
    again in one undo, so that a word style never costs anybody their authorship or their text."""
    doc = text("it is never cool at night")
    doc.execute(InsertText("b1", 0, "Yes, "), author="ben")
    doc.execute(SetWordStyle.of("b1", 11, 16, "emphasis"), author="ann")
    assert styled(paragraph(doc)) == [("Yes, it is ", None), ("never", "emphasis"), (" cool at night", None)]
    assert [run.author for run in paragraph(doc).runs] == ["ben", "ann", "ann", "ann"]
    doc.undo("ann")
    assert styled(paragraph(doc)) == [("Yes, it is never cool at night", None)]


def test_applying_replaces_the_word_styles_that_were_there_and_none_takes_them_off():
    doc = text("a very warm night")
    doc.execute(SetWordStyle.of("b1", 2, 6, "emphasis"), author="ann")
    doc.execute(SetWordStyle.of("b1", 2, 11, "strong"), author="ann")
    assert styled(paragraph(doc)) == [("a ", None), ("very warm", "strong"), (" night", None)]
    doc.execute(SetWordStyle.of("b1", 2, 11, None), author="ann")
    assert styled(paragraph(doc)) == [("a very warm night", None)]
    doc.undo("ann")
    doc.undo("ann")
    assert styled(paragraph(doc)) == [("a ", None), ("very", "emphasis"), (" warm night", None)]


def test_only_a_word_style_goes_on_words_and_a_word_style_never_goes_on_a_paragraph():
    doc = text("words")
    with pytest.raises(Refusal, match="Body text"):
        doc.execute(SetWordStyle.of("b1", 0, 5, "body"), author="ann")
    with pytest.raises(ValueError, match="no style"):
        doc.execute(SetWordStyle.of("b1", 0, 5, "nothing"), author="ann")
    with pytest.raises(Refusal, match="Emphasis"):
        doc.execute(SetStyle("b1", "emphasis"), author="ann")


# ------------------------------------------------------------------------------------------------- typing
def test_words_typed_take_the_word_style_of_the_character_before_them():
    doc = text("the heat island")
    doc.execute(SetWordStyle.of("b1", 4, 15, "strong"), author="ann")
    doc.execute(InsertText("b1", 15, " effect"), author="ann")
    doc.execute(InsertText("b1", 4, "urban "), author="ann")
    assert styled(paragraph(doc)) == [("the urban ", None), ("heat island effect", "strong")]


def test_deleting_and_undoing_puts_the_words_back_with_their_word_style():
    doc = text("a very warm night")
    doc.execute(SetWordStyle.of("b1", 2, 6, "emphasis"), author="ann")
    doc.execute(DeleteText("b1", 0, 11), author="ann")
    doc.undo("ann")
    assert styled(paragraph(doc)) == [("a ", None), ("very", "emphasis"), (" warm night", None)]


def test_split_and_join_keep_every_word_s_word_style():
    doc = text("one two")
    doc.execute(SetWordStyle.of("b1", 2, 5, "code"), author="ann")
    doc.execute(SplitParagraph("b1", 3, "b2", "body"), author="ann")
    assert (styled(paragraph(doc)), styled(paragraph(doc, "b2"))) == (
        [("on", None), ("e", "code")],
        [(" t", "code"), ("wo", None)],
    )
    doc.execute(JoinParagraphs("b2", "b1", 3), author="ann")
    assert styled(paragraph(doc)) == [("on", None), ("e t", "code"), ("wo", None)]


# ------------------------------------------------------------------------------------------------- deleting a style
def test_a_word_style_in_use_is_in_use_and_its_deletion_moves_its_words_to_another():
    doc = text("a term defined here")
    doc.execute(
        CreateStyle(
            StyleDef("key-term", "Key term", "a term defined here", None, {"font-weight": "bolder"}, kind=WORD_KIND)
        ),
        author="ann",
    )
    doc.execute(SetWordStyle.of("b1", 2, 6, "key-term"), author="ann")
    assert doc.model.style_in_use("key-term")
    assert doc.model.style_uses()["key-term"] == 1
    doc.execute(plan_delete_style(doc.model, "key-term", target="strong"), author="ann")
    assert "key-term" not in doc.model.styles
    assert styled(paragraph(doc)) == [("a ", None), ("term", "strong"), (" defined here", None)]
    doc.undo("ann")
    assert styled(paragraph(doc)) == [("a ", None), ("term", "key-term"), (" defined here", None)]


def test_deleting_a_word_style_with_none_leaves_its_words_plain_and_is_one_step():
    doc = text("a term defined here")
    doc.execute(
        CreateStyle(StyleDef("key-term", "Key term", "", None, {"font-weight": "bolder"}, kind=WORD_KIND)), author="ann"
    )
    doc.execute(SetWordStyle.of("b1", 2, 6, "key-term"), author="ann")
    doc.execute(plan_delete_style(doc.model, "key-term", how="none"), author="ann")
    assert "key-term" not in doc.model.styles
    assert styled(paragraph(doc)) == [("a term defined here", None)]
    doc.undo("ann")
    assert styled(paragraph(doc)) == [("a ", None), ("term", "key-term"), (" defined here", None)]


def test_only_a_word_style_leaves_what_had_it_with_no_style_and_what_is_based_on_it_moves_up():
    doc = text("words")
    doc.execute(CreateStyle(StyleDef("aside", "Aside", "", "body", {"font-style": "italic"})), author="ann")
    with pytest.raises(Refusal, match="Only a word style"):
        plan_delete_style(doc.model, "aside", how="none")
    doc.execute(
        CreateStyle(StyleDef("term", "Term", "", None, {"font-weight": "bolder"}, kind=WORD_KIND)), author="ann"
    )
    doc.execute(
        CreateStyle(StyleDef("new-term", "New term", "", "term", {"font-style": "opposite"}, kind=WORD_KIND)),
        author="ann",
    )
    doc.execute(SetWordStyle.of("b1", 0, 5, "new-term"), author="ann")
    doc.execute(plan_delete_style(doc.model, "term", how="none"), author="ann")
    # the word style based on it moved up and kept its look: bolder and the opposite slant
    moved = doc.model.styles.get("new-term")
    assert (moved.based_on, moved.css) == (None, {"font-weight": "bolder", "font-style": "opposite"})
    assert styled(paragraph(doc)) == [("words", "new-term")]


# ------------------------------------------------------------------------------------------------- kept and sent
def test_a_text_with_word_styles_is_restored_as_it_was():
    doc = text("it is never cool")
    doc.execute(SetWordStyle.of("b1", 6, 11, "emphasis"), author="ann")
    again = TextModel.restore(doc.model.serialize())
    assert styled(again.paragraph("b1")) == [("it is ", None), ("never", "emphasis"), (" cool", None)]
    assert TextModel.state_schema == 19


def test_the_command_is_written_to_the_history_and_says_what_it_did():
    command = SetWordStyle("b1", 3, ((2, "strong"), (4, None)))
    assert SetWordStyle.from_data(command.to_data(), None) == command
    assert SetWordStyle.of("b1", 0, 9, "strong").summary == "styled 9 characters as strong"
    assert SetWordStyle.of("b1", 0, 1, None).summary == "took the word style off 1 character"
    assert command.label == "Set word style"
    with pytest.raises(ValueError, match="stretch"):
        SetWordStyle.of("b1", 4, 4, "strong")


def test_styled_words_follow_a_colleague_s_typing_before_them_and_give_way_to_typing_inside():
    words = SetWordStyle.of("b1", 5, 9, "strong")
    assert words.through(InsertText("b1", 0, "ab")) == SetWordStyle.of("b1", 7, 11, "strong")
    assert words.through(InsertText("b1", 7, "x")) is None
    assert words.through(DeleteText("b1", 6, 2)) is None


def test_the_footprint_is_the_words_word_style_and_needs_the_word_styles_it_gives():  # D2261
    command = SetWordStyle("b1", 3, ((2, "strong"), (4, None), (1, "emphasis")))
    assert command.footprint() == Footprint.of(
        [Spot("paragraph", "b1", "words-style", (3, 10))], [Spot("style", "emphasis"), Spot("style", "strong")]
    )


def test_the_word_styles_event_carries_the_paragraph_and_its_runs():
    doc = text("never")
    event = doc.model.set_word_style("b1", 0, ((5, "emphasis"),))
    assert event.to_data() == {"type": "word_styles", "paragraph": "b1", "runs": [[5, "ann", None, None, "emphasis"]]}
