"""E17.7, D1844: the languages a text states for its paragraphs and words, through docx. Word says a run's language in
``w:lang`` (in the slot of its script) and "not to be checked" in ``w:noProof``; a style's language comes in stated on
the paragraphs that use it, and the import says so."""

from __future__ import annotations

from io import BytesIO

import docx
from claudia_composes_io import apply_edits_to_docx, docx_import_losses, docx_to_text, text_to_docx
from claudia_composes_io.docx import read_docx
from claudia_office_io import Loss
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import RGBColor

from claudia_composes import Paragraph, Run, TextModel


def _german_text() -> TextModel:
    """A German text: an English paragraph, "take care" stated English, "Claudia Office" stated as no language and a
    Japanese paragraph."""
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


def _runs(data: bytes) -> list[list[tuple[str, str]]]:
    """Each paragraph's runs: their words and what their properties say of the language."""
    document = docx.Document(BytesIO(data))
    out = []
    for paragraph in document.paragraphs:
        runs = []
        for run in paragraph.runs:
            properties = run._r.rPr
            said = []
            if properties is not None:
                if (lang := properties.find(qn("w:lang"))) is not None:
                    said += [f"{key.split('}')[1]}={value}" for key, value in lang.attrib.items()]
                if properties.find(qn("w:noProof")) is not None:
                    said.append("noProof")
            runs.append((run.text, " ".join(said)))
        out.append(runs)
    return out


def _a_docx(build) -> bytes:  # noqa: ANN001 - a function that fills a python-docx document
    document = docx.Document()
    build(document)
    out = BytesIO()
    document.save(out)
    return out.getvalue()


def _lang(**slots: str):
    element = OxmlElement("w:lang")
    for slot, value in slots.items():
        element.set(qn(f"w:{slot}"), value)
    return element


def _german_defaults(document) -> None:  # noqa: ANN001
    path = "/".join(qn(tag) for tag in ("w:docDefaults", "w:rPrDefault", "w:rPr", "w:lang"))
    lang = document.styles.element.find(path)
    lang.set(qn("w:val"), "de-DE")


# -- export ----------------------------------------------------------------------------------------------------------
def test_stated_languages_are_written_on_the_runs_and_the_rest_says_none():
    runs = _runs(text_to_docx(_german_text()))

    assert runs[0] == [("Thank you for the lovely afternoon", "val=en-GB")]
    assert runs[1] == [("Sie sagte nur: ", ""), ("take care", "val=en-GB")]
    assert runs[4] == [("Ein deutscher Satz.", "")]  # the document's language is the file's default


def test_words_of_no_language_are_written_not_to_be_checked():
    assert _runs(text_to_docx(_german_text()))[2] == [
        ("Gebaut mit ", ""),
        ("Claudia Office", "noProof"),
        (" heute", ""),
    ]


def test_the_slot_of_the_language_is_chosen_by_the_script_of_the_words():
    assert _runs(text_to_docx(_german_text()))[3] == [("ありがとう", "eastAsia=ja")]


def test_an_export_reports_no_language_it_left_out():
    from claudia_composes_io import docx_export_losses

    assert not [loss for loss in docx_export_losses(_german_text()) if loss.kind == "not-written"]


# -- import ----------------------------------------------------------------------------------------------------------
def test_languages_of_runs_and_paragraphs_come_in_as_stated_languages():
    def build(document) -> None:  # noqa: ANN001
        _german_defaults(document)
        english = document.add_paragraph()
        english.add_run("Thank you for the ")._r.get_or_add_rPr().append(_lang(val="en-GB"))
        english.add_run("lovely afternoon")._r.get_or_add_rPr().append(_lang(val="en-GB"))
        words = document.add_paragraph("Sie sagte nur: ")
        words.add_run("take care")._r.get_or_add_rPr().append(_lang(val="en-GB"))
        words.add_run(" und ging.")
        name = document.add_paragraph("Gebaut mit ")
        name.add_run("Claudia")._r.get_or_add_rPr().get_or_add_noProof()
        name.add_run(" heute.")

    model = docx_to_text(_a_docx(build))

    assert model.language == "de-DE"
    english, words, name = model.paragraphs
    assert english.language == "en-GB"
    assert {run.language for run in english.runs} == {None}
    assert words.language is None
    assert [(run.length, run.language) for run in words.runs] == [(15, None), (9, "en-GB"), (10, None)]
    assert [(run.length, run.language) for run in name.runs] == [(11, None), (7, "zxx"), (7, None)]


def test_a_run_that_only_says_its_language_is_no_formatting_lost():
    def build(document) -> None:  # noqa: ANN001
        _german_defaults(document)
        words = document.add_paragraph("Sie sagte: ")
        words.add_run("take care")._r.get_or_add_rPr().append(_lang(val="en-GB"))
        words.add_run(" rot").font.color.rgb = RGBColor(255, 0, 0)  # (bold is a word style now, E9.35)

    assert [loss for loss in docx_import_losses(_a_docx(build)) if loss.kind == "formatting"] == [
        Loss("formatting", "", 1)
    ]


def test_a_style_language_is_stated_on_its_paragraphs_and_the_import_says_so():
    def build(document) -> None:  # noqa: ANN001
        _german_defaults(document)
        quote = document.styles["Quote"]
        quote.element.get_or_add_rPr().append(_lang(val="en-GB"))
        document.add_paragraph("Ein deutscher Satz.")
        document.add_paragraph("To be or not to be.", style="Quote")
        document.add_paragraph("All the world's a stage.", style="Quote")

    reading = read_docx(_a_docx(build))
    model, losses = reading.model, reading.losses

    assert [paragraph.language for paragraph in model.paragraphs] == [None, "en-GB", "en-GB"]
    assert Loss("style-language", "Quote", 2) in losses


def test_a_language_in_the_east_asian_slot_is_read_for_east_asian_words():
    def build(document) -> None:  # noqa: ANN001
        _german_defaults(document)
        document.add_paragraph().add_run("ありがとう")._r.get_or_add_rPr().append(_lang(val="de-DE", eastAsia="ja-JP"))

    assert docx_to_text(_a_docx(build)).paragraphs[0].language == "ja-JP"


# -- round trips and kept files ---------------------------------------------------------------------------------------
def test_a_round_trip_keeps_every_stated_language():
    text = _german_text()
    back = docx_to_text(text_to_docx(text))

    for before, after in zip(text.paragraphs, back.paragraphs, strict=True):
        assert after.language == before.language
        assert [(run.length, run.language) for run in after.runs] == [(run.length, run.language) for run in before.runs]


def test_stating_a_language_in_a_kept_file_writes_it_on_the_runs():
    original = text_to_docx(TextModel([Paragraph("b1", "body", "Hello there and good bye")], language="de"))
    baseline = docx_to_text(original)
    first = baseline.paragraphs[0]
    current = TextModel(
        [Paragraph(first.id, first.style, first.text, (Run(12, None), Run(12, None, None, "zxx")), language="en-GB")],
        language="de",
    )

    runs = _runs(apply_edits_to_docx(original, baseline, current))[0]

    assert runs == [("Hello there ", "val=en-GB"), ("and good bye", "noProof")]


def test_an_untouched_paragraph_of_a_kept_file_keeps_its_language_as_the_file_says_it():
    def build(document) -> None:  # noqa: ANN001
        _german_defaults(document)
        document.add_paragraph().add_run("Thank you")._r.get_or_add_rPr().append(_lang(val="en-US"))
        document.add_paragraph("Ein Satz.")

    original = _a_docx(build)
    baseline = docx_to_text(original)
    current = TextModel([*baseline.paragraphs[:1], Paragraph("b2", "body", "Ein anderer Satz.")], language="de-DE")

    assert _runs(apply_edits_to_docx(original, baseline, current))[0] == [("Thank you", "val=en-US")]
