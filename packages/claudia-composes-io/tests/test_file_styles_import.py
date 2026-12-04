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

from claudia_composes import Paragraph, TextModel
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


def _odt_with(styles: tuple[tuple[str, str, str], ...], *paragraphs: tuple[str | None, int | None]) -> bytes:
    """An odt with common paragraph ``styles`` (name, the one it is based on, its font) and a paragraph for each of
    ``paragraphs`` (its style, or ``None`` for Body text; its outline level, or ``None`` for no heading)."""
    words = [("body", f"Words {number}") for number in range(len(paragraphs))]
    parts = read_parts(text_to_odt(model_of(*words)))
    root = etree.fromstring(parts["styles.xml"])
    common = root.find("office:styles", NS)
    assert common is not None
    for name, parent, font in styles:
        style = etree.SubElement(common, f"{{{NS['style']}}}style")
        style.set(f"{{{NS['style']}}}name", name)
        style.set(f"{{{NS['style']}}}family", "paragraph")
        style.set(f"{{{NS['style']}}}parent-style-name", parent)
        text = etree.SubElement(style, f"{{{NS['style']}}}text-properties")
        text.set(f"{{{NS['fo']}}}font-family", font)
        text.set(f"{{{NS['fo']}}}font-size", "8pt")
    parts["styles.xml"] = etree.tostring(root, xml_declaration=True, encoding="UTF-8")
    content = etree.fromstring(parts["content.xml"])
    for paragraph, (name, level) in zip(content.findall(".//text:p", NS), paragraphs, strict=True):
        if name is not None:
            paragraph.set(f"{{{NS['text']}}}style-name", name)
        if level is not None:
            paragraph.tag = f"{{{NS['text']}}}h"
            paragraph.set(f"{{{NS['text']}}}outline-level", str(level))
    parts["content.xml"] = etree.tostring(content, xml_declaration=True, encoding="UTF-8")
    return write_parts(parts)


def _footer_odt(name: str = "Footer") -> bytes:
    return _odt_with(((name, "Standard", "'Segoe UI'"),), (None, None), (name, None))


def test_an_odt_paragraph_style_of_its_own_comes_in_with_its_font():
    model = odt_to_text(_footer_odt())

    footer = _style_named(model, "Footer")
    assert (footer.based_on, footer.origin) == ("body", "document")
    assert "Segoe UI" in footer.css["font-family"]
    assert model.paragraphs[1].style == footer.id
    assert not [loss for loss in odt_import_losses(_footer_odt()) if loss.kind == "style"]


def _style_in(data: bytes, name: str) -> etree._Element:
    found = etree.fromstring(read_parts(data)["styles.xml"]).find(
        f"office:styles/style:style[@style:name='{name}']", NS
    )
    assert found is not None
    return found


def test_a_kept_odt_keeps_its_own_style_when_another_style_changes():
    original = _footer_odt()
    baseline, current = odt_to_text(original), odt_to_text(original)
    current.styles.set_css("quote", {**current.styles.get("quote").css, "font-size": "20pt"})

    patched = apply_edits_to_odt(original, baseline, current)

    assert etree.tostring(_style_in(patched, "Footer")) == etree.tostring(_style_in(original, "Footer"))


def test_a_docx_style_of_its_own_keeps_its_name_in_a_fresh_file():
    """python-docx's template has a "Footer" of its own; the text's "Footer" is written as that one, not "Footer 2"."""
    model = docx_to_text(_footer_docx())

    again = Document(BytesIO(text_to_docx(model)))

    assert again.paragraphs[1].style.name == "Footer"
    assert _style_named(docx_to_text(text_to_docx(model)), "Footer").id == model.paragraphs[1].style


_CHAPTER = ("Chapter_20_heading", "Standard", "Garamond")


def _chapter_heading_odt() -> bytes:
    """A heading of level 2 in the file's own "Chapter heading" (Garamond), which sets no outline level."""
    return _odt_with((_CHAPTER,), (None, None), ("Chapter_20_heading", 2))


def test_an_odt_heading_in_a_style_of_its_own_keeps_it_and_stays_a_heading():
    """CODE-164, D2025: the style comes in based on the heading of the paragraph's outline level."""
    model = odt_to_text(_chapter_heading_odt())

    chapter = _style_named(model, "Chapter heading")
    assert (chapter.based_on, chapter.origin) == ("heading-2", "document")
    assert "Garamond" in chapter.css["font-family"]
    assert model.paragraphs[1].style == chapter.id
    assert model.heading_level(model.paragraphs[1]) == 2
    assert not [loss for loss in odt_import_losses(_chapter_heading_odt()) if loss.kind == "style"]


def test_a_kept_odt_heading_keeps_its_own_style_and_level_when_its_words_change():
    original = _chapter_heading_odt()
    baseline, current = odt_to_text(original), odt_to_text(original)
    current.paragraphs[1] = current.paragraphs[1].with_text("Chapter two", ())

    content = etree.fromstring(read_parts(apply_edits_to_odt(original, baseline, current))["content.xml"])

    heading = content.find(".//text:h", NS)
    assert heading is not None
    assert heading.get(f"{{{NS['text']}}}style-name") == "Chapter_20_heading"
    assert heading.get(f"{{{NS['text']}}}outline-level") == "2"


def test_an_odt_heading_style_based_on_another_of_the_files_own_keeps_the_font_of_that_one():
    """D2025: "Sub chapter" is based on "Chapter heading" (Garamond); the heading of its level goes under both."""
    model = odt_to_text(_odt_with((_CHAPTER, ("Sub_20_chapter", "Chapter_20_heading", "")), ("Sub_20_chapter", 2)))

    sub, chapter = _style_named(model, "Sub chapter"), _style_named(model, "Chapter heading")
    assert (sub.based_on, chapter.based_on) == (chapter.id, "heading-2")
    assert "Garamond" in model.styles.computed(sub.id)["font-family"]
    assert model.heading_level(model.paragraphs[0]) == 2


def test_an_odt_style_that_a_heading_and_body_text_share_keeps_each_paragraph_what_it_is_and_says_so():
    """D2025: the style comes in once; a paragraph that would need it based otherwise keeps its own kind, and the
    import reports the style it could not keep."""
    data = _odt_with((_CHAPTER,), ("Chapter_20_heading", None), ("Chapter_20_heading", 2))
    model = odt_to_text(data)

    assert model.heading_level(model.paragraphs[0]) is None
    assert model.heading_level(model.paragraphs[1]) == 2
    assert [(loss.kind, loss.detail) for loss in odt_import_losses(data) if loss.kind == "style"] == [
        ("style", "Chapter heading")
    ]


def _paragraph_styles_of(data: bytes) -> set[str]:
    names = set()
    for part in ("styles.xml", "content.xml"):
        root = etree.fromstring(read_parts(data)[part])
        names |= {
            style.get(f"{{{NS['style']}}}name") or ""
            for style in root.iter(f"{{{NS['style']}}}style")
            if style.get(f"{{{NS['style']}}}family") == "paragraph"
        }
    return names


def test_a_paragraph_in_a_kept_odt_style_whose_name_does_not_round_trip_keeps_it_when_its_words_change():
    original = _footer_odt("P_Custom")
    baseline, current = odt_to_text(original), odt_to_text(original)
    current.paragraphs[1] = current.paragraphs[1].with_text("Other footer words", ())

    patched = apply_edits_to_odt(original, baseline, current)

    paragraph = etree.fromstring(read_parts(patched)["content.xml"]).findall(".//text:p", NS)[1]
    assert paragraph.get(f"{{{NS['text']}}}style-name") == "P_Custom"
    assert _paragraph_styles_of(patched) == _paragraph_styles_of(original)


def test_a_new_paragraph_in_a_kept_odt_style_whose_name_does_not_round_trip_is_in_the_files_own():
    """CODE-165: ``P_Custom`` decodes to itself and encodes to ``P_5f_Custom``; the patch names it as the file does."""
    original = _footer_odt("P_Custom")
    baseline, current = odt_to_text(original), odt_to_text(original)
    current.paragraphs.append(Paragraph("b-new", current.paragraphs[1].style, "More footer words"))

    patched = apply_edits_to_odt(original, baseline, current)

    paragraph = etree.fromstring(read_parts(patched)["content.xml"]).findall(".//text:p", NS)[-1]
    assert paragraph.get(f"{{{NS['text']}}}style-name") == "P_Custom"
    assert _paragraph_styles_of(patched) == _paragraph_styles_of(original)


def test_a_change_to_a_kept_odt_style_whose_name_does_not_round_trip_is_written_into_it():
    original = _footer_odt("P_Custom")
    baseline, current = odt_to_text(original), odt_to_text(original)
    custom = current.paragraphs[1].style
    current.styles.set_css(custom, {**current.styles.get(custom).css, "font-size": "20pt"})

    patched = apply_edits_to_odt(original, baseline, current)

    properties = _style_in(patched, "P_Custom").find("style:text-properties", NS)
    assert properties is not None
    assert properties.get(f"{{{NS['fo']}}}font-size") == "20pt"
    assert _paragraph_styles_of(patched) == _paragraph_styles_of(original)
