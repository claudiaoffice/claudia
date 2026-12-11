"""The language of a paragraph and of a few words (E17.7, D1843, D1858; ``specs/composes/language.feature``): stated
apart from style, the most specific winning; a paragraph's on the paragraph, a few words' on their runs, so that they
follow every edit and undo."""

from __future__ import annotations

import pytest

from claudia_composes import (
    InsertText,
    JoinParagraphs,
    SetParagraphLanguage,
    SetWordsLanguage,
    SplitParagraph,
    TextModel,
)
from claudia_core import DeleteText, Document, MemoryStore, SetLanguage
from claudia_core.paragraphs import NO_LANGUAGE, Paragraph, Run, stated_spans


def text(*paragraphs: str, language: str | None = "de") -> Document:
    """A text in ``language`` with one paragraph per argument, ``b1``, ``b2`` …, all written by Ann."""
    doc = Document(TextModel.empty(), store=MemoryStore())
    doc.execute(SetLanguage(language), author="ann")
    doc.execute(InsertText("b1", 0, paragraphs[0]), author="ann")
    at = len(paragraphs[0])
    for n, words in enumerate(paragraphs[1:], start=2):
        doc.execute(SplitParagraph(f"b{n - 1}", at, f"b{n}", "body"), author="ann")
        doc.execute(InsertText(f"b{n}", 0, words), author="ann")
        at = len(words)
    return doc


def paragraph(doc: Document, pid: str = "b1") -> Paragraph:
    return doc.model.paragraph(pid)


def languages(p: Paragraph) -> list[tuple[str, str | None]]:
    """The words of each run and their stated language."""
    out, at = [], 0
    for run in p.runs:
        out.append((p.text[at : at + run.length], run.language))
        at += run.length
    return out


# ------------------------------------------------------------------------------------------------- a paragraph's
def test_a_paragraph_is_stated_in_a_language_in_one_step_and_undo_takes_it_back():
    doc = text("Thank you for the afternoon", "Bis bald")
    doc.execute(SetParagraphLanguage(("b1",), "en-gb"), author="ann")
    assert (paragraph(doc).language, paragraph(doc, "b2").language) == ("en-GB", None)
    doc.undo("ann")
    assert paragraph(doc).language is None


def test_several_paragraphs_are_stated_in_one_step_and_each_gets_back_what_it_had():
    doc = text("one", "two", "three")
    doc.execute(SetParagraphLanguage(("b1",), "fr"), author="ann")
    doc.execute(SetParagraphLanguage(("b1", "b2"), "en"), author="ann")
    assert [paragraph(doc, p).language for p in ("b1", "b2", "b3")] == ["en", "en", None]
    doc.undo("ann")
    assert [paragraph(doc, p).language for p in ("b1", "b2", "b3")] == ["fr", None, None]


def test_no_language_is_a_statement_of_its_own_and_not_stated_is_none():
    doc = text("Claudia Office")
    doc.execute(SetParagraphLanguage(("b1",), NO_LANGUAGE), author="ann")
    assert paragraph(doc).language == "zxx"
    doc.execute(SetParagraphLanguage(("b1",), None), author="ann")
    assert paragraph(doc).language is None


def test_a_tag_that_is_no_language_tag_is_refused():
    doc = text("words")
    with pytest.raises(ValueError, match="language"):
        doc.execute(SetParagraphLanguage(("b1",), "not a tag!"), author="ann")


# ------------------------------------------------------------------------------------------------- a few words'
def test_a_few_words_are_stated_on_their_runs_and_the_rest_keeps_none():
    doc = text("Sie sagte nur: take care")
    doc.execute(SetWordsLanguage.of("b1", 15, 24, "en"), author="ann")
    assert languages(paragraph(doc)) == [("Sie sagte nur: ", None), ("take care", "en")]
    doc.undo("ann")
    assert languages(paragraph(doc)) == [("Sie sagte nur: take care", None)]


def test_words_typed_inside_stated_words_take_their_language():
    doc = text("take care")
    doc.execute(SetWordsLanguage.of("b1", 0, 9, "en"), author="ann")
    doc.execute(InsertText("b1", 5, "good "), author="ben")
    assert languages(paragraph(doc)) == [("take ", "en"), ("good ", "en"), ("care", "en")]  # Ben wrote "good "


def test_words_typed_right_after_stated_words_take_theirs_and_at_the_start_the_next_ones():
    doc = text("care")
    doc.execute(SetWordsLanguage.of("b1", 0, 4, "en"), author="ann")
    doc.execute(InsertText("b1", 4, "ful"), author="ann")
    doc.execute(InsertText("b1", 0, "take "), author="ann")
    assert languages(paragraph(doc)) == [("take careful", "en")]


def test_deleting_and_undoing_puts_the_words_back_with_their_language():
    doc = text("Sie sagte: take care")
    doc.execute(SetWordsLanguage.of("b1", 11, 20, "en"), author="ann")
    doc.execute(DeleteText("b1", 8, 12), author="ann")
    doc.undo("ann")
    assert languages(paragraph(doc)) == [("Sie sagte: ", None), ("take care", "en")]


# ------------------------------------------------------------------------------------------------- split and join
def test_a_new_paragraph_starts_in_the_language_of_the_one_it_was_split_from():
    doc = text("Thank you")
    doc.execute(SetParagraphLanguage(("b1",), "en"), author="ann")
    doc.execute(SplitParagraph("b1", 9, "b2", "body"), author="ann")
    assert paragraph(doc, "b2").language == "en"


def test_joining_keeps_the_first_language_and_states_the_second_s_words_in_theirs():
    doc = text("Thank you.", "Bis bald.")
    doc.execute(SetParagraphLanguage(("b1",), "en"), author="ann")
    doc.execute(JoinParagraphs("b2", "b1", 10), author="ann")
    joined = paragraph(doc)
    assert joined.language == "en"
    assert languages(joined) == [("Thank you.", None), ("Bis bald.", "de")]  # the document's language, now stated


def test_undoing_a_join_gives_both_paragraphs_back_as_they_were():
    doc = text("Thank you.", "Bis bald.")
    doc.execute(SetParagraphLanguage(("b1",), "en"), author="ann")
    doc.execute(JoinParagraphs("b2", "b1", 10), author="ann")
    doc.undo("ann")
    assert (paragraph(doc).language, paragraph(doc, "b2").language) == ("en", None)
    assert languages(paragraph(doc, "b2")) == [("Bis bald.", None)]


def test_joining_paragraphs_of_one_language_states_nothing_on_the_words():
    doc = text("Eins.", "Zwei.")
    doc.execute(JoinParagraphs("b2", "b1", 5), author="ann")
    assert languages(paragraph(doc)) == [("Eins.Zwei.", None)]


# ------------------------------------------------------------------------------------------------- reading them
def test_the_stated_spans_of_a_paragraph_are_the_words_that_differ_from_it():
    p = Paragraph("b1", "body", "Sie sagte: take care", (Run(11, "ann"), Run(9, "ann", language="en")), language="de")
    assert stated_spans(p) == ((11, 20, "en"),)
    assert stated_spans(Paragraph("b1", "body", "x", (Run(1, "ann", language="de"),), language="de")) == ()


def test_languages_survive_the_plain_data_form_and_older_data_reads_as_none():
    p = Paragraph("b1", "body", "ab", (Run(1, "ann"), Run(1, "ann", language="en")), language="zxx")
    assert Paragraph.from_data(p.to_data()) == p
    assert Paragraph.from_data({"id": "b1", "style": "body", "text": "a", "runs": [[1, "ann", None]]}).language is None


def test_runs_of_one_author_with_different_languages_are_not_joined():
    p = Paragraph("b1", "body", "").typed(0, "ab", [Run(1, "ann"), Run(1, "ann", language="en")])
    assert len(p.runs) == 2


def test_a_text_with_stated_languages_is_restored_as_it_was():
    doc = text("Thank you", "Bis bald")
    doc.execute(SetParagraphLanguage(("b1",), "en"), author="ann")
    doc.execute(SetWordsLanguage.of("b2", 0, 3, NO_LANGUAGE), author="ann")
    again = TextModel.restore(doc.model.serialize())
    assert again.paragraph("b1").language == "en"
    assert languages(again.paragraph("b2"))[0] == ("Bis", "zxx")
    assert TextModel.state_schema >= 18  # 18 brought the languages; later schemas keep them


# ------------------------------------------------------------------------------------------------- the commands
def test_the_commands_are_written_to_the_history_and_read_back_as_they_were():
    for command in (
        SetParagraphLanguage(("b1", "b2"), "en"),
        SetParagraphLanguage(("b1", "b2"), None, ("en", None)),
        SetWordsLanguage("b1", 3, ((2, "en"), (4, None))),
    ):
        assert type(command).from_data(command.to_data(), None) == command


def test_the_commands_say_what_they_did_in_the_history():
    assert SetParagraphLanguage(("b1",), "en").summary == "stated the language of 1 paragraph"
    assert SetParagraphLanguage(("b1", "b2"), "en").label == "Set paragraph language"
    assert SetWordsLanguage.of("b1", 0, 9, "en").summary == "stated the language of 9 characters"
    assert SetWordsLanguage.of("b1", 0, 1, "en").label == "Set language of words"


def test_a_stretch_of_no_words_and_a_language_for_each_paragraph_that_does_not_fit_are_refused():
    with pytest.raises(ValueError, match="stretch"):
        SetWordsLanguage.of("b1", 4, 4, "en")
    with pytest.raises(ValueError, match="each paragraph"):
        SetParagraphLanguage(("b1", "b2"), None, ("en",))
    doc = text("short")
    with pytest.raises(IndexError, match="outside"):
        doc.execute(SetWordsLanguage.of("b1", 2, 40, "en"), author="ann")


def test_a_stated_stretch_follows_a_colleague_s_typing_before_it_and_gives_way_to_typing_inside_it():
    words = SetWordsLanguage.of("b1", 5, 9, "en")
    assert words.shifted_by(InsertText("b1", 0, "ab")) == SetWordsLanguage.of("b1", 7, 11, "en")
    assert words.shifted_by(InsertText("b1", 7, "x")) is None
    assert words.shifted_by(DeleteText("b1", 6, 2)) is None
    assert words.shifted_by(SetLanguage("fr")) == words


def test_the_languages_event_carries_the_paragraph_and_its_runs():
    doc = text("Thank you")
    event = doc.model.set_paragraph_language("b1", "en")
    assert event.to_data() == {"type": "languages", "paragraph": "b1", "language": "en", "runs": [[9, "ann", None]]}
