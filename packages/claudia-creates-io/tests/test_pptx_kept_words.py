"""CODE-134, D2023: new words in a kept pptx keep the look the file gave the words around them, unless the person
changed the look."""

from __future__ import annotations

from io import BytesIO

import pptx
from claudia_creates_io import apply_edits_to_pptx, pptx_to_slides
from lxml import etree
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt


def _kept_deck() -> bytes:
    """One text box: a 28 pt line with one bold word, then a second paragraph in 14 pt."""
    prs = pptx.Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    frame = slide.shapes.add_textbox(Emu(762_000), Emu(762_000), Emu(6_096_000), Emu(1_524_000)).text_frame
    first = frame.paragraphs[0]
    for words, bold in (("Our ", False), ("best", True), (" year", False)):
        run = first.add_run()
        run.text, run.font.size, run.font.bold = words, Pt(28), bold
    second = frame.add_paragraph()
    run = second.add_run()
    run.text, run.font.size = "Details follow", Pt(14)
    out = BytesIO()
    prs.save(out)
    return out.getvalue()


def _typed(original: bytes, words: str) -> pptx.presentation.Presentation:
    baseline, current = pptx_to_slides(original), pptx_to_slides(original)
    obj = current.objects_on("s1")[0]
    current.replace_object(obj.with_body(paragraph=obj.body.paragraph.with_text(words, ()).written_by("ana")))
    return pptx.Presentation(BytesIO(apply_edits_to_pptx(original, baseline, current)))


def _runs(prs: pptx.presentation.Presentation) -> list[list[tuple[str, float | None, bool | None]]]:
    frame = prs.slides[0].shapes[0].text_frame
    return [
        [(run.text, run.font.size.pt if run.font.size else None, run.font.bold) for run in paragraph.runs]
        for paragraph in frame.paragraphs
    ]


def test_typing_keeps_the_size_and_weight_the_file_gave_the_words():
    original = _kept_deck()
    assert pptx_to_slides(original).objects_on("s1")[0].body.paragraph.text == "Our best year\nDetails follow"

    runs = _runs(_typed(original, "Our very best year\nDetails follow soon"))

    assert runs == [
        [("Our very ", 28, False), ("best", 28, True), (" year", 28, False)],
        [("Details follow soon", 14, None)],
    ]


def test_the_look_the_person_changed_is_written():
    original = _kept_deck()
    baseline, current = pptx_to_slides(original), pptx_to_slides(original)
    obj = current.objects_on("s1")[0]
    style = obj.body.paragraph.style
    current.styles.set_css(style, {**current.styles.get(style).css, "font-size": "40px"})
    current.replace_object(obj.with_body(paragraph=obj.body.paragraph.with_text("Our year", ()).written_by("ana")))

    prs = pptx.Presentation(BytesIO(apply_edits_to_pptx(original, baseline, current)))

    sizes = {run.font.size for paragraph in prs.slides[0].shapes[0].text_frame.paragraphs for run in paragraph.runs}
    assert sizes != {Pt(28)} and len(sizes) == 1


def test_words_typed_into_an_empty_box_take_the_size_the_box_has_for_them():
    prs = pptx.Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    box = slide.shapes.add_textbox(Emu(762_000), Emu(762_000), Emu(6_096_000), Emu(1_524_000))
    box.text_frame.text = "x"
    paragraph = box.text_frame.paragraphs[0]
    paragraph.runs[0]._r.getparent().remove(paragraph.runs[0]._r)
    paragraph._p.get_or_add_endParaRPr().set("sz", "4000")
    out = BytesIO()
    prs.save(out)

    runs = _runs(_typed(out.getvalue(), "Hello"))

    assert runs == [[("Hello", 40, None)]]


_FIELD_ID = "{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}"


def _deck_with_a_field() -> bytes:
    """One text box: "Slide " and a slide-number field that shows "3", then " of 9"."""
    prs = pptx.Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    frame = slide.shapes.add_textbox(Emu(762_000), Emu(762_000), Emu(6_096_000), Emu(1_524_000)).text_frame
    frame.text = "Slide "
    paragraph = frame.paragraphs[0]._p
    field = paragraph.makeelement(qn("a:fld"), {"id": _FIELD_ID, "type": "slidenum"})
    etree.SubElement(field, qn("a:rPr"), {"lang": "en-US", "sz": "2000"})
    etree.SubElement(field, qn("a:t")).text = "3"
    paragraph.append(field)
    tail = paragraph.makeelement(qn("a:r"), {})
    etree.SubElement(tail, qn("a:t")).text = " of 9"
    paragraph.append(tail)
    out = BytesIO()
    prs.save(out)
    return out.getvalue()


def _fields(prs: pptx.presentation.Presentation) -> list[tuple[str | None, str | None, str]]:
    body = prs.slides[0].shapes[0].text_frame._txBody
    return [(f.get("type"), f.get("id"), f.findtext(qn("a:t"))) for f in body.iter(qn("a:fld"))]


def test_a_field_stays_a_field_when_the_words_around_it_change():
    """CODE-163: the slide number still follows the slide."""
    original = _deck_with_a_field()
    assert pptx_to_slides(original).objects_on("s1")[0].body.paragraph.text == "Slide 3 of 9"

    prs = _typed(original, "Page 3 of 9")

    assert prs.slides[0].shapes[0].text_frame.text == "Page 3 of 9"
    assert _fields(prs) == [("slidenum", _FIELD_ID, "3")]


def test_a_field_whose_words_were_typed_over_becomes_those_words():
    prs = _typed(_deck_with_a_field(), "Slide 4 of 9")

    assert prs.slides[0].shapes[0].text_frame.text == "Slide 4 of 9"
    assert _fields(prs) == []


def test_a_field_stays_a_field_and_takes_the_new_look_when_the_look_of_its_box_changes():
    original = _deck_with_a_field()
    baseline, current = pptx_to_slides(original), pptx_to_slides(original)
    obj = current.objects_on("s1")[0]
    style = obj.body.paragraph.style
    current.styles.set_css(style, {**current.styles.get(style).css, "font-size": "60px"})
    current.replace_object(obj.with_body(paragraph=obj.body.paragraph.with_text("Page 3 of 9", ()).written_by("ana")))

    prs = pptx.Presentation(BytesIO(apply_edits_to_pptx(original, baseline, current)))

    assert prs.slides[0].shapes[0].text_frame.text == "Page 3 of 9"
    assert _fields(prs) == [("slidenum", _FIELD_ID, "3")]
    body = prs.slides[0].shapes[0].text_frame._txBody
    looks = [element.find(qn("a:rPr")) for element in body.iter(qn("a:r"), qn("a:fld"))]
    sizes = {look.get("sz") if look is not None else None for look in looks}
    assert len(sizes) == 1 and not sizes & {None, "2000"}
