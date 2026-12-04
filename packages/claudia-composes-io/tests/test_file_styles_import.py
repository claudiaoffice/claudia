"""CODE-138: a paragraph style a docx or an odt has of its own (a custom one, or one of the program's like "Footer")
comes in as a style of the document, based on the style of the text its file style is based on (else Body text), with
the font the file gives it; a kept file keeps that style as it had it."""

from __future__ import annotations

from io import BytesIO

from claudia_composes_io import (
    apply_edits_to_docx,
    apply_edits_to_odt,
    docx_import_losses,
    docx_to_text,
    odt_import_losses,
    odt_to_text,
    text_to_docx,
    text_to_odt,
)
from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from lxml import etree
from test_odt import model_of

from claudia_composes import TextModel
from claudia_core import FontUse
from claudia_odf_io import NS
from claudia_opc_io import read_parts, write_parts


def _style_named(model: TextModel, name: str):
    return next(style for style in model.styles if style.name == name)


def _footer_docx() -> bytes:
    document = Document()
    styles = document.styles
    footer = next((s for s in styles if s.name == "Footer"), None) or styles.add_style(
        "Footer", WD_STYLE_TYPE.PARAGRAPH
    )
    footer.base_style = styles["Normal"]
    footer.font.name = "Segoe UI"
    document.add_paragraph("Ein Text.")
    document.add_paragraph("Page footer words", style="Footer")
    document.add_paragraph("A quotation.", style="Quote")
    out = BytesIO()
    document.save(out)
    return out.getvalue()


def test_a_docx_paragraph_style_of_its_own_comes_in_with_its_font():
    model = docx_to_text(_footer_docx())

    footer = _style_named(model, "Footer")
    assert (footer.based_on, footer.origin) == ("body", "document")
    assert "Segoe UI" in footer.css["font-family"]
    assert model.paragraphs[1].style == footer.id
    assert FontUse(footer.id, True) in model.styles.font_usage()["Segoe UI"]
    assert not [loss for loss in docx_import_losses(_footer_docx()) if loss.kind == "style"]


def test_a_kept_docx_keeps_its_own_style_when_another_style_changes():
    original = _footer_docx()
    baseline, current = docx_to_text(original), docx_to_text(original)
    current.styles.set_css("quote", {**current.styles.get("quote").css, "font-size": "20pt"})

    patched = Document(BytesIO(apply_edits_to_docx(original, baseline, current)))

    assert patched.paragraphs[1].style.name == "Footer"
    assert patched.styles["Footer"].element.xml == Document(BytesIO(original)).styles["Footer"].element.xml


def _footer_odt() -> bytes:
    parts = read_parts(text_to_odt(model_of(("body", "Ein Text."), ("body", "Page footer words"))))
    styles = etree.fromstring(parts["styles.xml"])
    common = styles.find("office:styles", NS)
    assert common is not None
    footer = etree.SubElement(common, f"{{{NS['style']}}}style")
    footer.set(f"{{{NS['style']}}}name", "Footer")
    footer.set(f"{{{NS['style']}}}family", "paragraph")
    footer.set(f"{{{NS['style']}}}parent-style-name", "Standard")
    text = etree.SubElement(footer, f"{{{NS['style']}}}text-properties")
    text.set(f"{{{NS['fo']}}}font-family", "'Segoe UI'")
    text.set(f"{{{NS['fo']}}}font-size", "8pt")
    parts["styles.xml"] = etree.tostring(styles, xml_declaration=True, encoding="UTF-8")
    content = etree.fromstring(parts["content.xml"])
    paragraph = content.findall(".//text:p", NS)[1]
    paragraph.set(f"{{{NS['text']}}}style-name", "Footer")
    parts["content.xml"] = etree.tostring(content, xml_declaration=True, encoding="UTF-8")
    return write_parts(parts)


def test_an_odt_paragraph_style_of_its_own_comes_in_with_its_font():
    model = odt_to_text(_footer_odt())

    footer = _style_named(model, "Footer")
    assert (footer.based_on, footer.origin) == ("body", "document")
    assert "Segoe UI" in footer.css["font-family"]
    assert model.paragraphs[1].style == footer.id
    assert not [loss for loss in odt_import_losses(_footer_odt()) if loss.kind == "style"]


def test_a_kept_odt_keeps_its_own_style_when_another_style_changes():
    original = _footer_odt()
    baseline, current = odt_to_text(original), odt_to_text(original)
    current.styles.set_css("quote", {**current.styles.get("quote").css, "font-size": "20pt"})

    patched = apply_edits_to_odt(original, baseline, current)

    def footer_of(data: bytes) -> bytes:
        found = etree.fromstring(read_parts(data)["styles.xml"]).find(
            "office:styles/style:style[@style:name='Footer']", NS
        )
        assert found is not None
        return etree.tostring(found)

    assert footer_of(patched) == footer_of(original)


def test_a_docx_style_of_its_own_keeps_its_name_in_a_fresh_file():
    """python-docx's template has a "Footer" of its own; the text's "Footer" is written as that one, not "Footer 2"."""
    model = docx_to_text(_footer_docx())

    again = Document(BytesIO(text_to_docx(model)))

    assert again.paragraphs[1].style.name == "Footer"
    assert _style_named(docx_to_text(text_to_docx(model)), "Footer").id == model.paragraphs[1].style
