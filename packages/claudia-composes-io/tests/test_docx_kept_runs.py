"""CODE-145, D2023: the words of an edited paragraph of a kept docx keep the run properties the file gave them
(a language of their own, "do not check", bold ...); words typed in take those of the words before them."""

from __future__ import annotations

from io import BytesIO

import docx
from claudia_composes_io import apply_edits_to_docx, docx_to_text
from docx.oxml.ns import qn

from claudia_composes import Paragraph, TextModel


def _kept_file() -> bytes:
    """A German paragraph with an English quotation, a name Word is told not to check, and a bold word."""
    document = docx.Document()
    paragraph = document.add_paragraph()
    paragraph.add_run("Er sagte ")
    english = paragraph.add_run("to be or not to be")
    english._r.get_or_add_rPr().append(_lang("en-GB"))
    paragraph.add_run(" zu ")
    name = paragraph.add_run("Müller")
    name._r.get_or_add_rPr().append(docx.oxml.OxmlElement("w:noProof"))
    paragraph.add_run(" und ging ")
    paragraph.add_run("schnell").bold = True
    paragraph.add_run(".")
    out = BytesIO()
    document.save(out)
    return out.getvalue()


def _lang(value: str):
    element = docx.oxml.OxmlElement("w:lang")
    element.set(qn("w:val"), value)
    return element


def _edited(original: bytes, text: str) -> docx.document.Document:
    baseline = docx_to_text(original)
    first = baseline.paragraphs[0]
    current = TextModel([Paragraph(first.id, first.style, text)])
    return docx.Document(BytesIO(apply_edits_to_docx(original, baseline, current)))


def _looks(document: docx.document.Document) -> dict[str, str]:
    """Each run's words and the properties it states, as XML tag names and values."""
    looks: dict[str, str] = {}
    for run in document.paragraphs[0].runs:
        properties = run._r.rPr
        said = (
            []
            if properties is None
            else [
                child.tag.split("}")[1] + (f"={child.get(qn('w:val'))}" if child.get(qn("w:val")) else "")
                for child in properties
            ]
        )
        looks[run.text] = " ".join(said)
    return looks


def test_editing_one_word_keeps_the_language_and_no_check_marks_of_the_others():
    document = _edited(_kept_file(), "Er rief to be or not to be zu Müller und ging schnell.")

    looks = _looks(document)
    assert document.paragraphs[0].text == "Er rief to be or not to be zu Müller und ging schnell."
    assert looks["to be or not to be"] == "lang=en-GB"
    assert looks["Müller"] == "noProof"
    assert looks["schnell"] == "b"


def test_words_typed_inside_a_run_take_its_look():
    document = _edited(_kept_file(), "Er sagte to be, or not to be zu Müller und ging schnell.")

    assert _looks(document)["to be, or not to be"] == "lang=en-GB"


def test_words_typed_after_a_run_take_the_look_of_the_words_before_them():
    document = _edited(_kept_file(), "Er sagte to be or not to be zu Müller und ging schnell weg.")

    assert _looks(document)["schnell weg"] == "b"


def test_words_typed_at_the_start_take_the_look_of_the_first_words():
    document = _edited(_kept_file(), "Da sagte er to be or not to be zu Müller und ging schnell.")

    looks = _looks(document)
    assert looks["Da sagte er "] == ""
    assert looks["to be or not to be"] == "lang=en-GB"


def test_a_word_typed_over_another_takes_its_look_whole():
    """A retyped word is one word, not letters that happen to match letters of the old one (as Word does it)."""
    document = _edited(_kept_file(), "Er sagte to be or not to be zu Müller und ging langsam.")

    assert _looks(document)["langsam"] == "b"


def test_a_word_changed_in_part_keeps_its_look():
    document = _edited(_kept_file(), "Er sagte to be or not to be zu Müllers und ging schnell.")

    assert _looks(document)["Müllers"] == "noProof"
