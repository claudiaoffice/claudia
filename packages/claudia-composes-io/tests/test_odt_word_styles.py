"""E9.35, D2243: word styles through odt. A word style is a named text style, LibreOffice's own names for Emphasis,
Strong, Code and Link, and its words a span of it; OpenDocument has no toggle, so the opposite slant in an italic
paragraph is an automatic style based on it that says upright. A file's named text styles become word styles, and
plain bold, italic, monospace and raised or lowered words the built-ins."""

from __future__ import annotations

from claudia_composes_io import odt_import_losses, odt_to_text, text_to_odt
from lxml import etree
from test_odt import STYLES, an_odt

from claudia_composes import Paragraph, Run, TextModel
from claudia_core import WORD_KIND, StyleDef
from claudia_odf_io import NS, problems, read_text
from claudia_opc_io import read_parts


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
    model = TextModel(
        [
            Paragraph(
                "b1", "body", "it is never cool", (Run(6, None), Run(5, None, None, None, "emphasis"), Run(5, None))
            ),
            Paragraph(
                "b2", "aside", "it is never cool", (Run(6, None), Run(5, None, None, None, "emphasis"), Run(5, None))
            ),
            Paragraph(
                "b3",
                "body",
                "a key term and CO2",
                (Run(2, None), Run(8, None, None, None, "key-term"), Run(7, None), Run(1, None, None, None, "lowered")),
            ),
        ]
    )
    model.styles.add(StyleDef("aside", "Aside", "", "body", {"font-style": "italic"}))
    model.styles.add(StyleDef("key-term", "Key term", "a term", None, {"font-weight": "bolder"}, kind=WORD_KIND))
    return model


def _named_text_styles(data: bytes) -> dict[str, dict[str, str]]:
    root = etree.fromstring(read_parts(data)["styles.xml"])
    out = {}
    for style in root.iterfind("office:styles/style:style", NS):
        if style.get(f"{{{NS['style']}}}family") != "text":
            continue
        properties = style.find("style:text-properties", NS)
        out[style.get(f"{{{NS['style']}}}display-name")] = {k.split("}")[1]: v for k, v in properties.attrib.items()}
    return out


def _spans(data: bytes) -> list[list[tuple[str, str | None]]]:
    root = etree.fromstring(read_parts(data)["content.xml"])
    return [
        [(read_text(span), span.get(f"{{{NS['text']}}}style-name")) for span in p.iterfind("text:span", NS)]
        for p in root.iterfind("office:body/office:text/text:p", NS)
    ]


def test_a_word_style_is_written_as_a_named_text_style_and_comes_back_as_itself():
    data = text_to_odt(_text())
    assert problems(data) == []
    named = _named_text_styles(data)
    assert named["Emphasis"] == {"font-style": "italic"}
    assert named["Key term"] == {"font-weight": "bold"}
    assert named["Lowered"]["text-position"] == "sub 58%"
    spans = _spans(data)
    assert spans[0][1] == ("never", "Emphasis")
    # in an italic paragraph the opposite slant is upright: a span of a style based on Emphasis that says so
    assert spans[1][1][0] == "never" and spans[1][1][1] != "Emphasis"
    back = odt_to_text(data)
    assert _styled(back.paragraphs[0])[1] == ("never", "emphasis")
    assert _styled(back.paragraphs[1])[1] == ("never", "emphasis")
    assert _styled(back.paragraphs[2])[1:] == [("key term", "key-term"), (" and CO", None), ("2", "lowered")]
    assert back.styles.get("key-term").css == {"font-weight": "bolder"}


def test_plain_looks_and_libreoffice_s_own_text_styles_become_the_built_ins():
    automatic = (
        '<style:style style:name="T1" style:family="text"><style:text-properties fo:font-weight="bold"/></style:style>'
        '<style:style style:name="T2" style:family="text"><style:text-properties style:text-position="33% 58%"/>'
        "</style:style>"
        '<style:style style:name="T3" style:family="text"><style:text-properties fo:color="#ff0000"/></style:style>'
    )
    styles = STYLES.replace(
        "</office:styles>",
        '<style:style style:name="Source_20_Text" style:display-name="Source Text" style:family="text">'
        '<style:text-properties style:font-name="Liberation Mono"/></style:style></office:styles>',
    )
    body = (
        '<text:p text:style-name="Standard">We had <text:span text:style-name="T1">34</text:span> nights, x'
        '<text:span text:style-name="T2">2</text:span>, run '
        '<text:span text:style-name="Source_20_Text">make</text:span>'
        ' in <text:span text:style-name="T3">red</text:span></text:p>'
    )
    data = an_odt(body, automatic=automatic, styles=styles)
    model = odt_to_text(data)
    assert [s for s in _styled(model.paragraphs[0]) if s[1]] == [("34", "strong"), ("2", "raised"), ("make", "code")]
    losses = {loss.kind: loss.count for loss in odt_import_losses(data)}
    assert losses.get("formatting") == 1  # the red span: the others are word styles now


def test_words_in_a_word_style_keep_it_beside_an_open_proposal_that_replaces_others():
    from claudia_composes import Proposal, TextRange

    model = TextModel(
        [
            Paragraph(
                "b1", "body", "it is never cool", (Run(6, None), Run(5, None, None, None, "emphasis"), Run(5, None))
            )
        ]
    )
    model.proposals["p1"] = Proposal("p1", "ann", TextRange("b1", 0, 2), "it", "That", "")
    spans = _spans(text_to_odt(model))
    assert ("never", "Emphasis") in spans[0]
