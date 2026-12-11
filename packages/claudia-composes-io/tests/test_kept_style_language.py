"""CODE-147: a style of a kept docx or odt that the person changed keeps the language the file gave it."""

from __future__ import annotations

from io import BytesIO

from claudia_composes_io import (
    apply_edits_to_docx,
    apply_edits_to_odt,
    docx_to_text,
    odt_to_text,
    text_to_docx,
    text_to_odt,
)
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from lxml import etree

from claudia_composes import Paragraph, TextModel
from claudia_odf_io import NS
from claudia_opc_io import read_parts, write_parts


def _model() -> TextModel:
    return TextModel([Paragraph("b1", "body", "Ein Text."), Paragraph("b2", "quote", "To be or not to be.")])


def _bigger_quote(model: TextModel) -> TextModel:
    model.styles.set_css("quote", {**model.styles.get("quote").css, "font-size": "20pt"})
    return model


def _english_quote_docx() -> bytes:
    document = Document(BytesIO(text_to_docx(_model())))
    language = OxmlElement("w:lang")
    language.set(qn("w:val"), "en-GB")
    document.styles["Quote"].element.get_or_add_rPr().append(language)
    out = BytesIO()
    document.save(out)
    return out.getvalue()


def test_a_changed_style_of_a_kept_docx_keeps_its_language():
    original = _english_quote_docx()
    baseline = docx_to_text(original)

    patched = Document(BytesIO(apply_edits_to_docx(original, baseline, _bigger_quote(docx_to_text(original)))))

    quote = patched.styles["Quote"]
    assert quote.font.size.pt == 20
    language = quote.element.rPr.find(qn("w:lang"))
    assert language is not None and language.get(qn("w:val")) == "en-GB"


def _english_quote_odt() -> bytes:
    parts = read_parts(text_to_odt(_model()))
    root = etree.fromstring(parts["styles.xml"])
    quote = root.find("office:styles/style:style[@style:name='Quotations']", NS)
    assert quote is not None
    text = quote.find("style:text-properties", NS)
    if text is None:
        text = etree.SubElement(quote, f"{{{NS['style']}}}text-properties")
    text.set(f"{{{NS['fo']}}}language", "en")
    text.set(f"{{{NS['fo']}}}country", "GB")
    parts["styles.xml"] = etree.tostring(root, xml_declaration=True, encoding="UTF-8")
    return write_parts(parts)


def test_a_changed_style_of_a_kept_odt_keeps_its_language():
    original = _english_quote_odt()
    baseline = odt_to_text(original)

    patched = apply_edits_to_odt(original, baseline, _bigger_quote(odt_to_text(original)))

    root = etree.fromstring(read_parts(patched)["styles.xml"])
    text = root.find("office:styles/style:style[@style:name='Quotations']/style:text-properties", NS)
    assert text is not None
    assert text.get(f"{{{NS['fo']}}}font-size") == "20pt"
    assert (text.get(f"{{{NS['fo']}}}language"), text.get(f"{{{NS['fo']}}}country")) == ("en", "GB")
