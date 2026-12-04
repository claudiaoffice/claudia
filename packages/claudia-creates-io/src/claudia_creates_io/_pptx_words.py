"""The words of a kept pptx's text box written again in its own runs (CODE-134, D2023).

A run's properties (``a:rPr``) and a paragraph's (``a:pPr``) say how the words of a file look: a size, a weight, a
colour, an indent. The model holds the look of the whole box as a style, so writing the words again with that style
gave every run the style's look, though the person had only typed. When the look of the box did not change, each
character keeps the run it had, carried over word by word (:func:`claudia_office_io.carried_over`); words typed into a
box that has none take the look its first paragraph's end mark has; and each paragraph keeps the paragraph properties
of the paragraph it began in."""

from __future__ import annotations

from collections.abc import Sequence
from copy import deepcopy
from typing import Any

from claudia_office_io import UNKNOWN, carried_over
from lxml import etree
from pptx.oxml.ns import qn


def write_words(text_frame: Any, before: str, after: str) -> bool:  # noqa: ANN401
    """Write ``after`` into ``text_frame``, whose words are ``before``, keeping the runs and paragraphs of the file;
    whether it could (``False``, and nothing changed, when the frame's words are not ``before``)."""
    body = text_frame._txBody  # noqa: SLF001 (python-pptx keeps no run's properties when it sets the words)
    paragraphs = body.findall(qn("a:p"))
    read, looks, homes = _read(paragraphs)
    if read != before:
        return False
    templates = [(p.find(qn("a:pPr")), p.find(qn("a:endParaRPr"))) for p in paragraphs]
    looks = carried_over(before, after, looks, _run_look(templates[0][1]) if templates else None)
    homes = carried_over(before, after, homes, 0)
    for paragraph in paragraphs:
        body.remove(paragraph)
    _write(body, after, looks, homes, templates)
    return True


def _read(paragraphs: Sequence[Any]) -> tuple[str, list[Any], list[Any]]:
    """The words of ``paragraphs`` as python-pptx reads them (``\\n`` between paragraphs, ``\\v`` for a line break),
    and for each character its run properties and the paragraph it is in."""
    text, looks, homes = "", list[Any](), list[Any]()
    for index, paragraph in enumerate(paragraphs):
        if index:
            text, looks, homes = text + "\n", [*looks, UNKNOWN], [*homes, index]
        for child in paragraph:
            words = _words_of(child)
            text += words
            looks += [child.find(qn("a:rPr"))] * len(words)
            homes += [index] * len(words)
    return text, looks, homes


def _words_of(child: Any) -> str:  # noqa: ANN401
    if child.tag in (qn("a:r"), qn("a:fld")):
        found = child.find(qn("a:t"))
        return (found.text or "") if found is not None else ""
    return "\v" if child.tag == qn("a:br") else ""


def _write(body: Any, words: str, looks: list[Any], homes: list[int], templates: list[tuple[Any, Any]]) -> None:  # noqa: ANN401
    """Append the paragraphs of ``words`` to ``body``, each character with its run properties (``looks``), each
    paragraph with the properties of the paragraph it began in (``homes``)."""
    start = 0
    for line in words.split("\n"):
        home = homes[start] if start < len(words) else (homes[-1] if homes else 0)
        properties, end = templates[home] if home < len(templates) else (None, None)
        paragraph = etree.SubElement(body, qn("a:p"))
        if properties is not None:
            paragraph.append(deepcopy(properties))
        _runs(paragraph, line, looks[start : start + len(line)])
        if end is not None:
            paragraph.append(deepcopy(end))
        start += len(line) + 1


def _runs(paragraph: Any, line: str, looks: Sequence[Any]) -> None:  # noqa: ANN401
    """The runs of ``line``, a new one where the look changes; a line break is an ``a:br`` with the look it had."""
    start = 0
    for end in range(1, len(line) + 1):
        if end < len(line) and looks[end] is looks[start] and "\v" not in line[start : end + 1]:
            continue
        element = etree.SubElement(paragraph, qn("a:br" if line[start:end] == "\v" else "a:r"))
        if looks[start] is not None:
            element.append(deepcopy(looks[start]))
        if line[start:end] != "\v":
            etree.SubElement(element, qn("a:t")).text = line[start:end]
        start = end


def _run_look(end: Any) -> Any:  # noqa: ANN401
    """The run properties a paragraph's end mark (``a:endParaRPr``) gives words typed into it, or ``None``."""
    if end is None:
        return None
    look = deepcopy(end)
    look.tag = qn("a:rPr")
    return look
