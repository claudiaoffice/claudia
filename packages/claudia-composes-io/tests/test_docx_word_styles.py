"""E9.35, D2243: word styles through docx. A word style is a named character style (``w:rStyle``), Emphasis, Strong and
Link under Word's own names, so it comes back as itself; a file's character styles become word styles, and plain bold,
italic, monospace and raised or lowered words the built-ins."""

from __future__ import annotations

from io import BytesIO

import docx
from claudia_composes_io import apply_edits_to_docx, docx_import_losses, docx_to_text, text_to_docx
from docx.oxml.ns import qn

from claudia_composes import Paragraph, Run, TextModel
from claudia_core import WORD_KIND, StyleDef


def _styled(paragraph: Paragraph) -> list[tuple[str, str | None]]:
    out: list[tuple[str, str | None]] = []
    at = 0
    for run in paragraph.runs:
        words = paragraph.text[at : at + run.length]
        at += run.length
        if out and out[-1][1] == run.word_style:
            out[-1] = (out[-1][0] + words, run.word_style)
        else:
            out.append((words, run.word_style))
    return out


def _text() -> TextModel:
    """A text with Emphasis, Strong, Raised and a word style of its own, Key term (bolder, the accent colour)."""
    model = TextModel(
        [
            Paragraph(
                "b1",
                "body",
                "it is never cool at night",
                (Run(6, None), Run(5, None, None, None, "emphasis"), Run(14, None)),
            ),
            Paragraph(
                "b2",
                "body",
                "the heat island and CO2",
                (
                    Run(4, None),
                    Run(11, None, None, None, "key-term"),
                    Run(7, None),
                    Run(1, None, None, None, "lowered"),
                ),
            ),
            Paragraph("b3", "body", "matters most", (Run(7, None, None, None, "strong"), Run(5, None))),
        ]
    )
    model.styles.add(
        StyleDef("key-term", "Key term", "a term", None, {"font-weight": "bolder", "color": "@accent"}, kind=WORD_KIND)
    )
    return model


def _character_styles(data: bytes) -> dict[str, list[str]]:
    """Each character style of the file by name, with the tags its run properties hold."""
    document = docx.Document(BytesIO(data))
    out = {}
    for style in document.styles.element.findall(qn("w:style")):
        if style.get(qn("w:type")) != "character":
            continue
        name = style.find(qn("w:name")).get(qn("w:val"))
        properties = style.find(qn("w:rPr"))
        out[name] = [child.tag.split("}")[1] for child in properties] if properties is not None else []
    return out


def test_a_word_style_is_written_as_a_named_character_style_and_comes_back_as_itself():
    data = text_to_docx(_text())
    styles = _character_styles(data)
    assert styles["Emphasis"] == ["i"]
    assert styles["Strong"] == ["b"]
    assert styles["Key term"] == ["b", "color"]
    assert "vertAlign" in styles["Lowered"]
    back = docx_to_text(data)
    assert _styled(back.paragraphs[0])[1] == ("never", "emphasis")
    assert _styled(back.paragraphs[1])[1:] == [("heat island", "key-term"), (" and CO", None), ("2", "lowered")]
    assert _styled(back.paragraphs[2])[0] == ("matters", "strong")
    found = back.styles.get("key-term")
    # a colour of its own is not a word style's (D2241): Key term comes back bolder, its colour left behind
    assert (found.kind, found.name, found.css) == (WORD_KIND, "Key term", {"font-weight": "bolder"})


def _plain_docx() -> bytes:
    """A file of a word processor that knows no word styles: bold, italic, Courier and superscript runs."""
    document = docx.Document()
    paragraph = document.add_paragraph("We had ")
    paragraph.add_run("34").bold = True
    paragraph.add_run(" nights, ")
    paragraph.add_run("far").italic = True
    paragraph.add_run(" more; run ")
    code = paragraph.add_run("make")
    code.font.name = "Courier New"
    paragraph.add_run(" for x")
    raised = paragraph.add_run("2").font
    raised.superscript = True
    paragraph.add_run(" in ")
    paragraph.add_run("red").font.color.rgb = docx.shared.RGBColor(255, 0, 0)
    out = BytesIO()
    document.save(out)
    return out.getvalue()


def test_plain_looks_of_a_file_become_the_built_ins_and_only_the_rest_is_a_loss():
    model = docx_to_text(_plain_docx())
    assert [s for s in _styled(model.paragraphs[0]) if s[1]] == [
        ("34", "strong"),
        ("far", "emphasis"),
        ("make", "code"),
        ("2", "raised"),
    ]
    losses = {loss.kind: loss.count for loss in docx_import_losses(_plain_docx())}
    assert losses.get("formatting") == 2  # Courier New (a font of its own) and red: the rest is kept as word styles


def test_a_word_style_put_on_words_of_a_kept_file_is_written_into_it():
    original = text_to_docx(TextModel([Paragraph("b1", "body", "plain words here", (Run(16, None),))]))
    baseline = docx_to_text(original)
    current = docx_to_text(original)
    current.set_word_style(current.paragraphs[0].id, 6, ((5, "strong"),))
    edited = apply_edits_to_docx(original, baseline, current)
    assert "Strong" in _character_styles(edited)
    assert _styled(docx_to_text(edited).paragraphs[0]) == [("plain ", None), ("words", "strong"), (" here", None)]


def test_a_character_style_that_says_nothing_a_word_style_holds_leaves_its_words_plain():
    document = docx.Document()
    style = document.styles.add_style("Red ink", docx.enum.style.WD_STYLE_TYPE.CHARACTER)
    style.font.color.rgb = docx.shared.RGBColor(255, 0, 0)
    document.add_paragraph("a ").add_run("red", style="Red ink")
    out = BytesIO()
    document.save(out)
    model = docx_to_text(out.getvalue())
    assert all(style is None for _, style in _styled(model.paragraphs[0]))
    assert not any(s.kind == WORD_KIND and s.name == "Red ink" for s in model.styles)


def test_a_word_style_taken_off_words_of_a_kept_file_is_gone_from_it():
    original = text_to_docx(
        TextModel(
            [
                Paragraph(
                    "b1", "body", "plain words here", (Run(6, None), Run(5, None, None, None, "strong"), Run(5, None))
                )
            ]
        )
    )
    baseline, current = docx_to_text(original), docx_to_text(original)
    current.set_word_style(current.paragraphs[0].id, 6, ((5, None),))
    edited = apply_edits_to_docx(original, baseline, current)
    assert all(style is None for _, style in _styled(docx_to_text(edited).paragraphs[0]))


def test_a_kept_file_s_own_character_style_stays_as_it_is_when_its_word_style_did_not_change():
    document = docx.Document()
    style = document.styles["Emphasis"]  # (Word's own, in python-docx's template)
    style.font.italic = True
    style.font.color.rgb = docx.shared.RGBColor(0x99, 0, 0)  # the file's own red, which no word style holds
    document.add_paragraph("a ").add_run("red word", style="Emphasis")
    document.add_paragraph("other words")
    out = BytesIO()
    document.save(out)
    original = out.getvalue()
    baseline, current = docx_to_text(original), docx_to_text(original)
    current.paragraphs[1] = Paragraph(current.paragraphs[1].id, "body", "other words, edited", (Run(19, None),))
    assert "color" in _character_styles(apply_edits_to_docx(original, baseline, current))["Emphasis"]


def test_bold_words_in_a_bold_paragraph_style_look_like_it_and_are_no_strong():
    document = docx.Document()
    heading = document.add_paragraph(style="Heading 1")
    heading.style.font.bold = True
    heading.add_run("A bold title").bold = True
    out = BytesIO()
    document.save(out)
    assert all(style is None for _, style in _styled(docx_to_text(out.getvalue()).paragraphs[0]))


def test_a_character_style_that_is_no_word_style_is_a_counted_loss():
    document = docx.Document()
    style = document.styles.add_style("Red ink", docx.enum.style.WD_STYLE_TYPE.CHARACTER)
    style.font.color.rgb = docx.shared.RGBColor(255, 0, 0)
    document.add_paragraph("a ").add_run("red", style="Red ink")
    out = BytesIO()
    document.save(out)
    assert {loss.kind: loss.count for loss in docx_import_losses(out.getvalue())}.get("formatting") == 1
