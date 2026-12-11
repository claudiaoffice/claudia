"""E17.7, D1844: the languages a text states for its paragraphs and words, through odt. OpenDocument says a language
in a style's text properties (``fo:language`` and its kin for each kind of script); ``zxx`` is no language. A named
style's language comes in stated on the paragraphs that use it, and the import says so."""

from __future__ import annotations

import pytest
from claudia_composes_io import (
    UnsupportedEdit,
    apply_edits_to_odt,
    odt_export_losses,
    odt_import_losses,
    odt_to_text,
    text_to_odt,
)
from claudia_office_io import Loss
from lxml import etree
from test_odt import DECLS, HEAD, an_odt, body_of

from claudia_composes import Paragraph, Run, TextModel
from claudia_odf_io import NS, problems, read_text
from claudia_opc_io import read_parts

GERMAN = (
    f'{HEAD}<office:document-styles {DECLS} office:version="1.3"><office:styles>'
    '<style:default-style style:family="paragraph"><style:text-properties fo:language="de" fo:country="DE"/>'
    "</style:default-style>"
    '<style:style style:name="Standard" style:family="paragraph" style:class="text"/>'
    '<style:style style:name="Quotations" style:family="paragraph" style:parent-style-name="Standard">'
    '<style:text-properties fo:language="en" fo:country="GB"/></style:style>'
    "</office:styles></office:document-styles>"
)


def _german_text() -> TextModel:
    said = "Sie sagte nur: take care"
    named = "Gebaut mit Claudia Office heute"
    return TextModel(
        [
            Paragraph("b1", "body", "Thank you for the lovely afternoon", (Run(34, None),), language="en-GB"),
            Paragraph("b2", "body", said, (Run(15, None), Run(9, None, None, "en-GB"))),
            Paragraph("b3", "body", named, (Run(11, None), Run(14, None, None, "zxx"), Run(6, None))),
            Paragraph("b4", "body", "ありがとう", (Run(5, None),), language="ja"),
            Paragraph("b5", "body", "Ein deutscher Satz.", (Run(19, None),)),
        ],
        language="de",
    )


def _automatic(data: bytes) -> dict[str, dict[str, str]]:
    """The automatic styles of the file's content, by name: their text properties' attributes (``fo:language``)."""
    root = etree.fromstring(read_parts(data)["content.xml"])
    out = {}
    for style in root.iterfind("office:automatic-styles/style:style", NS):
        properties = style.find("style:text-properties", NS)
        said = {}
        for key, value in properties.attrib.items() if properties is not None else []:
            prefix = next(p for p, uri in NS.items() if key.startswith(f"{{{uri}}}"))
            said[f"{prefix}:{key.split('}')[1]}"] = value
        out[style.get(f"{{{NS['style']}}}name")] = said
    return out


def _spans(paragraph: etree._Element) -> list[tuple[str, str | None]]:
    return [(read_text(span), span.get(f"{{{NS['text']}}}style-name")) for span in paragraph.iterfind("text:span", NS)]


# -- export ----------------------------------------------------------------------------------------------------------
def test_a_paragraph_states_its_language_in_an_automatic_style_based_on_its_own():
    data = text_to_odt(_german_text())
    first = body_of(data).find("text:p", NS)
    name = first.get(f"{{{NS['text']}}}style-name")

    assert _automatic(data)[name] == {"fo:language": "en", "fo:country": "GB"}
    assert read_text(first) == "Thank you for the lovely afternoon"
    assert not problems(data)


def test_words_that_state_a_language_are_a_span_that_says_it():
    data = text_to_odt(_german_text())
    second = body_of(data).findall("text:p", NS)[1]
    spans = _spans(second)

    assert [words for words, _ in spans] == ["Sie sagte nur: ", "take care"]
    assert spans[0][1] is None
    assert _automatic(data)[spans[1][1]] == {"fo:language": "en", "fo:country": "GB"}
    assert read_text(second) == "Sie sagte nur: take care"


def test_words_of_no_language_say_zxx_for_every_script():
    data = text_to_odt(_german_text())
    third = body_of(data).findall("text:p", NS)[2]
    name = _spans(third)[1][1]

    assert _automatic(data)[name]["fo:language"] == "zxx"
    assert _automatic(data)[name]["style:language-asian"] == "zxx"
    assert _automatic(data)[name]["style:language-complex"] == "zxx"


def test_japanese_is_said_in_the_attributes_of_asian_words():
    data = text_to_odt(_german_text())
    fourth = body_of(data).findall("text:p", NS)[3]

    assert _automatic(data)[fourth.get(f"{{{NS['text']}}}style-name")] == {"style:language-asian": "ja"}


def test_a_paragraph_that_states_nothing_is_written_as_before():
    fifth = body_of(text_to_odt(_german_text())).findall("text:p", NS)[4]

    assert fifth.get(f"{{{NS['text']}}}style-name") == "Standard"
    assert fifth.find("text:span", NS) is None


def test_an_export_reports_no_language_it_left_out():
    assert not [loss for loss in odt_export_losses(_german_text()) if loss.kind == "not-written"]


# -- import ----------------------------------------------------------------------------------------------------------
def test_languages_of_spans_and_paragraphs_come_in_as_stated_languages():
    automatic = (
        '<style:style style:name="P1" style:family="paragraph" style:parent-style-name="Standard">'
        '<style:text-properties fo:language="en" fo:country="GB"/></style:style>'
        '<style:style style:name="T1" style:family="text"><style:text-properties fo:language="en" fo:country="GB"/>'
        "</style:style>"
        '<style:style style:name="T2" style:family="text"><style:text-properties fo:language="zxx" fo:country="none"/>'
        "</style:style>"
    )
    body = (
        '<text:p text:style-name="P1">Thank you for the lovely afternoon</text:p>'
        '<text:p text:style-name="Standard">Sie sagte nur: <text:span text:style-name="T1">take care</text:span>'
        " und ging.</text:p>"
        '<text:p text:style-name="Standard">Gebaut mit <text:span text:style-name="T2">Claudia</text:span>'
        " heute.</text:p>"
    )
    data = an_odt(body, automatic=automatic, styles=GERMAN)
    model = odt_to_text(data)

    assert model.language == "de-DE"
    english, words, name = model.paragraphs
    assert english.language == "en-GB"
    assert words.language is None
    assert [(run.length, run.language) for run in words.runs] == [(15, None), (9, "en-GB"), (10, None)]
    assert [(run.length, run.language) for run in name.runs] == [(11, None), (7, "zxx"), (7, None)]
    assert not [loss for loss in odt_import_losses(data) if loss.kind == "formatting"]  # a language is no look


def test_a_named_style_language_is_stated_on_its_paragraphs_and_the_import_says_so():
    body = (
        '<text:p text:style-name="Standard">Ein deutscher Satz.</text:p>'
        '<text:p text:style-name="Quotations">To be or not to be.</text:p>'
        '<text:p text:style-name="Quotations">All the world is a stage.</text:p>'
    )
    data = an_odt(body, styles=GERMAN)

    assert [paragraph.language for paragraph in odt_to_text(data).paragraphs] == [None, "en-GB", "en-GB"]
    assert Loss("style-language", "Quotations", 2) in odt_import_losses(data)


# -- round trips and kept files ---------------------------------------------------------------------------------------
def test_a_round_trip_keeps_every_stated_language():
    text = _german_text()
    back = odt_to_text(text_to_odt(text))

    for before, after in zip(text.paragraphs, back.paragraphs, strict=True):
        assert after.language == before.language
        assert [(run.length, run.language) for run in after.runs] == [(run.length, run.language) for run in before.runs]
        assert after.style == before.style


def test_a_kept_file_whose_stated_languages_changed_is_written_anew():
    original = text_to_odt(TextModel([Paragraph("b1", "body", "Hello there")], language="de"))
    baseline = odt_to_text(original)
    first = baseline.paragraphs[0]
    current = TextModel([Paragraph(first.id, first.style, first.text, first.runs, language="en-GB")], language="de")

    with pytest.raises(UnsupportedEdit):
        apply_edits_to_odt(original, baseline, current)


def test_a_kept_file_whose_languages_did_not_change_is_patched():
    original = text_to_odt(_german_text())
    baseline = odt_to_text(original)
    changed = [*baseline.paragraphs[:4], Paragraph("b5", "body", "Ein anderer Satz.", (Run(17, None),))]

    assert apply_edits_to_odt(original, baseline, TextModel(changed, language="de"))
