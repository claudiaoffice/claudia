"""docx_import_losses / docx_export_losses: what the model does not show of a docx, and what a docx cannot hold of
the model (D299, D405)."""

from __future__ import annotations

from io import BytesIO

from claudia_composes_io import docx_export_losses, docx_import_losses, text_to_docx
from claudia_office_io import Loss
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.shared import Cm, RGBColor

from claudia_composes import PageSetup, Paragraph, Proposal, TextModel, TextRange
from claudia_core import ListBook, ListDef, ListItem


def saved(document) -> bytes:
    out = BytesIO()
    document.save(out)
    return out.getvalue()


def test_a_plain_file_has_nothing_the_model_does_not_show():
    document = Document()
    document.add_paragraph("Title", style="Title")
    document.add_paragraph("words")
    assert docx_import_losses(saved(document)) == ()


def test_what_the_model_does_not_show_is_listed_with_how_many():
    document = Document()
    document.add_paragraph("words", style="List Bullet")  # a list the model draws its own way
    red = document.add_paragraph().add_run("red")
    red.font.color.rgb = RGBColor(255, 0, 0)  # a colour of its own (bold would be the word style Strong, E9.35)
    document.add_table(rows=1, cols=2)  # a regular table: the text holds it (E9.32)
    assert docx_import_losses(saved(document)) == (  # "List Bullet" is a style of the document (CODE-138)
        Loss("list-look", "", 1),
        Loss("formatting", "", 1),
    )


def test_a_tracked_change_in_the_file_is_listed():
    proposal = Proposal("s1", "ada", TextRange("b1", 0, 5), "Hello", "Howdy", "tone")
    model = TextModel([Paragraph("b1", "body", "Hello")])
    model.proposals["s1"] = proposal
    assert Loss("tracked-change", "", 2) in docx_import_losses(text_to_docx(model))


def test_a_model_a_docx_holds_whole_has_no_export_losses():
    assert docx_export_losses(TextModel([Paragraph("b1", "title", "x"), Paragraph("b2", "body", "y")])) == ()


def test_a_style_a_docx_cannot_name_is_written_as_normal():
    assert docx_export_losses(TextModel([Paragraph("b1", "my-style", "x")])) == (Loss("style", "my-style", 1),)


def test_authorship_remarks_and_lost_anchors_are_listed():
    model = TextModel([Paragraph("b1", "body", "Hello").written_by("ada")])
    model.proposals["s1"] = Proposal("s1", "bob", TextRange("b1", 0, 2), "He", None, "a remark")  # a remark
    model.proposals["s2"] = Proposal("s2", "bob", TextRange("b1", 3, 99), "lo", "x", "tone")  # past the text
    assert docx_export_losses(model) == (
        Loss("authorship", "", 1),
        Loss("remark", "", 1),
        Loss("proposal-anchor", "", 1),
    )


def test_proposals_are_a_loss_when_tracking_is_off():
    model = TextModel([Paragraph("b1", "body", "Hello")])
    model.proposals["s1"] = Proposal("s1", "bob", TextRange("b1", 0, 5), "Hello", "Howdy", "tone")
    assert docx_export_losses(model, track_proposals=False) == (Loss("proposal", "", 1),)


def test_what_the_converter_writes_is_no_loss_for_a_fresh_file():
    items = [Paragraph("b1", "body", "one", item=ListItem("l1", 0))]
    model = TextModel(items, lists=ListBook([ListDef("l1", "bullets")]), page=PageSetup.preset("letter"))
    assert docx_export_losses(model) == ()  # the page and the list are written


def test_the_run_properties_of_a_paragraph_mark_are_not_a_loss():
    """CODE-105: Word gives nearly every paragraph mark properties of its own (``w:pPr/w:rPr``); they show nothing."""
    document = Document()
    paragraph = document.add_paragraph("words")
    mark = paragraph._p.get_or_add_pPr()
    properties = OxmlElement("w:rPr")
    properties.append(OxmlElement("w:b"))
    mark.append(properties)
    assert docx_import_losses(saved(document)) == ()


def test_a_paragraphs_own_formatting_is_a_loss():
    """CODE-175: a paragraph centred or indented in the file comes in as its style draws it; the import says so."""
    document = Document()
    document.add_paragraph("centred").alignment = WD_ALIGN_PARAGRAPH.CENTER
    document.add_paragraph("indented").paragraph_format.left_indent = Cm(2)
    document.add_paragraph("plain")
    assert docx_import_losses(saved(document)) == (Loss("paragraph-formatting", "", 2),)


def test_a_paragraphs_style_and_section_are_no_formatting_of_its_own():
    document = Document()
    document.add_paragraph("one", style="Title")
    document.add_section()
    document.add_paragraph("two")
    assert docx_import_losses(saved(document)) == ()
