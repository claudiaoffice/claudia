"""AR-37 in composes: an undo never overwrites what a colleague did since (D46), decided by the footprints of the
commands, and goes through where they did something else."""

import pytest
from composes_helpers import SENTENCE, text_of

from claudia_composes import (
    AcceptProposal,
    AddBibliographyEntry,
    DeleteText,
    InsertText,
    JoinParagraphs,
    MoveParagraphs,
    PageSetup,
    ParagraphAnchor,  # noqa: I001  (kept beside the other anchor names in the package)
    Propose,
    RemoveBibliographyEntry,
    RenameBibliographyEntry,
    ResolveProposal,
    SetObjectWrap,
    SetPageSetup,
    SetParagraphLanguage,
    SetStyle,
    SetWordsLanguage,
    SplitParagraph,
)
from claudia_core import (
    FIELD_CHAR,
    CiteField,
    MoveObject,
    ObjectBody,
    RefField,
    SetField,
    SetText,
    UndoConflict,
    VisualObject,
    paragraph_for,
)

QUICK = SENTENCE.index("quick")
BIB = '@article{meadows1999leverage, author = "Meadows, Donella", title = {Leverage Points}, year = 1999}'


def with_box(doc):
    box = ObjectBody("o1", "text", 200, 80, "plain-box", paragraph_for("o1", "body", "a note"))
    doc.model.insert_object(VisualObject(box, ParagraphAnchor("b1", 6)))
    return doc


def refused(doc, who="ann", told="ben"):
    """The undo is refused: it names ben, or says why it would not run when that is a sentence for people (D2261)."""
    with pytest.raises(UndoConflict, match=told):
        doc.undo(who)


# -- the style and the language of a paragraph ----------------------------------------------------------------------
def test_undo_of_a_paragraph_style_is_refused_once_a_colleague_set_another(doc):
    doc.execute(SetStyle("b1", "quote"), author="ann")
    doc.execute(SetStyle("b1", "heading-1"), author="ben")
    refused(doc)
    assert doc.model.paragraph("b1").style == "heading-1"


def test_undo_of_a_paragraph_style_goes_through_when_a_colleague_typed_in_it(doc):
    doc.execute(SetStyle("b1", "quote"), author="ann")
    doc.execute(InsertText("b1", 0, "So: "), author="ben")
    doc.undo("ann")
    assert doc.model.paragraph("b1").style != "quote" and text_of(doc).startswith("So: ")


def test_undo_of_a_paragraph_style_is_refused_once_a_colleague_joined_the_paragraph_away(doc):
    doc.execute(SplitParagraph("b1", 10, "b2", "body"), author="ann")
    doc.execute(SetStyle("b2", "quote"), author="ann")
    doc.execute(JoinParagraphs("b2", "b1", 10), author="ben")
    refused(doc)


def test_undo_of_a_paragraph_language_is_refused_once_a_colleague_stated_another(doc):
    doc.execute(SetParagraphLanguage(("b1",), "de"), author="ann")
    doc.execute(SetParagraphLanguage(("b1",), "fr"), author="ben")
    refused(doc)
    assert doc.model.paragraph("b1").language == "fr"


def test_undo_of_a_paragraph_language_goes_through_when_a_colleague_stated_the_language_of_some_words(doc):
    doc.execute(SetParagraphLanguage(("b1",), "de"), author="ann")
    doc.execute(SetWordsLanguage("b1", QUICK, ((5, "fr"),)), author="ben")
    doc.undo("ann")
    assert doc.model.paragraph("b1").language is None


def test_undo_of_the_language_of_some_words_is_refused_once_a_colleague_typed_inside_them(doc):
    doc.execute(SetWordsLanguage("b1", QUICK, ((5, "fr"),)), author="ann")
    doc.execute(InsertText("b1", QUICK + 2, "xx"), author="ben")
    refused(doc)


def test_undo_of_the_language_of_some_words_follows_typing_before_them(doc):
    doc.execute(SetWordsLanguage("b1", QUICK, ((5, "fr"),)), author="ann")
    doc.execute(InsertText("b1", 0, "So: "), author="ben")
    doc.undo("ann")
    assert all(run.language is None for run in doc.model.paragraph("b1").runs)


# -- the page --------------------------------------------------------------------------------------------------------
def test_undo_of_the_page_setup_is_refused_once_a_colleague_set_it_again(doc):
    doc.execute(SetPageSetup(PageSetup.preset("letter")), author="ann")
    doc.execute(SetPageSetup(PageSetup.preset("a5")), author="ben")
    refused(doc)
    assert doc.model.page == PageSetup.preset("a5")


# -- objects in the text ---------------------------------------------------------------------------------------------
def test_undo_of_a_wrap_is_refused_once_a_colleague_set_another(doc):
    with_box(doc)
    doc.execute(SetObjectWrap("o1", "around", 16), author="ann")
    doc.execute(SetObjectWrap("o1", "behind", 16), author="ben")
    refused(doc)


def test_undo_of_my_typing_in_a_box_is_refused_once_a_colleague_replaced_its_words(doc):
    """The other direction of #958: taking my words out would cut into the words ben put there."""
    with_box(doc)
    doc.execute(InsertText("o1", 6, " here"), author="ann")
    doc.execute(SetText("o1", "ben's note"), author="ben")
    refused(doc)
    assert doc.model.objects["o1"].body.paragraph.text == "ben's note"


# -- proposals -------------------------------------------------------------------------------------------------------
def propose(doc, author="ai"):
    original = text_of(doc)[QUICK : QUICK + 5]
    doc.execute(Propose("s1", "b1", QUICK, QUICK + 5, original, "fast", "shorter"), author=author)


def test_undo_of_rejecting_a_proposal_is_refused_once_a_colleague_resolved_it_again(doc):
    propose(doc)
    doc.execute(ResolveProposal("s1", "rejected"), author="ann")
    doc.undo("ann")
    doc.redo("ann")
    doc.execute(ResolveProposal("s1", "open"), author="ben")
    refused(doc)


def test_redo_of_an_accept_follows_typing_before_the_proposal(doc):
    propose(doc)
    p = doc.model.proposal("s1")
    doc.execute(AcceptProposal("s1", "b1", p.anchor.start, p.anchor.end, "fast", "ai"), author="ann")
    doc.undo("ann")
    doc.execute(InsertText("b1", 0, "So: "), author="ben")
    doc.redo("ann")
    assert text_of(doc).startswith("So: ") and "fast" in text_of(doc) and "quick" not in text_of(doc)


# -- the bibliography ------------------------------------------------------------------------------------------------
def test_undo_of_a_rename_of_an_entry_is_refused_once_a_colleague_renamed_it_again(doc):
    doc.execute(AddBibliographyEntry("e1", BIB), author="ann")
    doc.execute(RenameBibliographyEntry("e1", "Meadows"), author="ann")
    doc.execute(RenameBibliographyEntry("e1", "Leverage"), author="ben")
    refused(doc)


def test_undo_of_removing_an_entry_is_refused_once_a_colleague_added_another_where_it_stood(doc):
    doc.execute(AddBibliographyEntry("e1", BIB), author="ann")
    doc.execute(RemoveBibliographyEntry("e1"), author="ann")
    doc.execute(AddBibliographyEntry("e2", BIB.replace("meadows1999leverage", "other")), author="ben")
    refused(doc)


def test_undo_of_adding_an_entry_is_refused_once_a_colleague_renamed_it(doc):
    doc.execute(AddBibliographyEntry("e1", BIB), author="ann")
    doc.execute(RenameBibliographyEntry("e1", "Meadows"), author="ben")
    refused(doc)


# -- sections --------------------------------------------------------------------------------------------------------
def test_undo_of_moving_a_section_is_refused_once_a_colleague_moved_it_again(doc):
    doc.execute(SplitParagraph("b1", 10, "b2", "body"), author="ann")
    doc.execute(SplitParagraph("b2", 5, "b3", "body"), author="ann")
    doc.execute(MoveParagraphs("b3", "b3", "b1"), author="ann")
    doc.execute(MoveParagraphs("b3", "b3", None), author="ben")
    refused(doc, told="would land where they are")


def test_undo_of_typing_goes_through_when_a_colleague_joined_its_paragraph_into_the_one_before(doc):
    doc.execute(SplitParagraph("b1", 10, "b2", "body"), author="ann")
    doc.execute(InsertText("b2", 0, "Then "), author="ann")
    doc.execute(JoinParagraphs("b2", "b1", 10), author="ben")
    doc.undo("ann")
    assert "Then " not in text_of(doc)


def test_undo_of_a_split_goes_through_when_a_colleague_typed_in_the_second_half(doc):
    doc.execute(SplitParagraph("b1", 10, "b2", "body"), author="ann")
    doc.execute(InsertText("b2", 0, "Then "), author="ben")
    doc.undo("ann")
    assert [p.id for p in doc.model.paragraphs] == ["b1"] and "Then " in text_of(doc)


def test_undo_of_deleting_words_follows_a_colleagues_split_before_them(doc):
    doc.execute(DeleteText("b1", 20, 3), author="ann")
    doc.execute(SplitParagraph("b1", 5, "b2", "body"), author="ben")
    doc.undo("ann")
    assert len(doc.model.paragraph("b2").text) + 5 == len(SENTENCE)


def test_undo_of_adding_an_entry_is_refused_once_a_colleague_cited_it(doc):
    doc.execute(AddBibliographyEntry("e1", BIB), author="ann")
    doc.execute(InsertText("b1", 3, FIELD_CHAR, fields=(CiteField(("e1",), "paren"),)), author="ben")
    refused(doc)


def test_undo_of_a_split_is_refused_once_a_colleague_referred_to_the_new_paragraph(doc):
    """The join takes the paragraph away; ben's cross-reference would point at nothing (review of AR-37)."""
    doc.execute(SplitParagraph("b1", 10, "b2", "body"), author="ann")
    doc.execute(InsertText("b1", 3, FIELD_CHAR, fields=(RefField("b2"),)), author="ben")
    with pytest.raises(UndoConflict, match="ben"):
        doc.undo("ann")
    assert [p.id for p in doc.model.paragraphs][:2] == ["b1", "b2"]


# -- places nothing moves: refused rather than put at the wrong character (D2261) -----------------------------------
def test_undo_of_moving_a_box_in_the_text_is_refused_once_a_colleague_wrote_in_the_paragraph_it_sits_in(doc):
    with_box(doc)
    doc.execute(MoveObject("o1", ParagraphAnchor("b1", 10).to_data()), author="ann")
    doc.execute(InsertText("b1", 0, "So: "), author="ben")
    refused(doc)


def test_undo_of_a_field_is_refused_once_a_colleague_typed_in_its_paragraph(doc):
    doc.execute(InsertText("b1", 0, FIELD_CHAR, fields=(RefField("b1"),)), author="ann")
    doc.execute(SetField("b1", 0, RefField("b1", "text")), author="ann")
    doc.execute(InsertText("b1", 5, "very "), author="ben")
    refused(doc)
