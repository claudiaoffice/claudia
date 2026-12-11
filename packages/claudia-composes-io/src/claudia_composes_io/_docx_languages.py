"""The stated languages of a docx's paragraphs and words (E17.7, D1844).

Word says a run's language in ``w:lang`` of its properties, in one of three slots chosen by the script of the words:
``w:val`` for Latin and the like, ``w:eastAsia`` for Chinese, Japanese and Korean, ``w:bidi`` for the complex scripts
(Arabic, Hebrew, the Indic scripts, Thai); ``w:noProof`` says the words are not to be checked. Each can come from the
run itself, its character style, the paragraph's style (each with the styles it is based on) or the document's
defaults, the nearest one winning.

Reading, the language that most of a paragraph's letters have becomes the paragraph's when it is not the document's,
and the words whose language differs from that state their own; "not to be checked" is "no language" (``zxx``). A
language that came from a style is stated on what uses it, which is the one loss (``style-language``, D1844): Word
and LibreOffice show the same words in the same languages either way.

Writing, a stated language goes into ``w:lang`` on the runs of the words, in the slot of their script, and "no
language" is ``w:noProof``; the document's language stays the file's default, so a paragraph that states nothing says
nothing."""

from __future__ import annotations

from collections.abc import Sequence
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any

from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.run import Run as DocxRun

from claudia_core import LanguageError, normalize_language

from ._languages import NO_LANGUAGE, ReadLanguages, script_of

#: The slots of ``w:lang``, by the kind of script they are for.
_SLOTS = ("w:val", "w:eastAsia", "w:bidi")
_SLOT = {"western": "w:val", "asian": "w:eastAsia", "complex": "w:bidi"}


def slot_of(char: str) -> str:
    """The slot of ``w:lang`` that the language of ``char`` goes in."""
    return _SLOT[script_of(char)]


#: What a run's properties say of its language: the three slots and ``w:noProof``.
_LANGUAGE_TAGS = (qn("w:lang"), qn("w:noProof"))
#: The children of ``w:rPr`` that come after ``w:lang`` (ECMA-376 §17.3.2.28's order).
_AFTER_LANG = (qn("w:eastAsianLayout"), qn("w:specVanish"), qn("w:oMath"))
#: The children of ``w:rPr`` that come after ``w:noProof``.
_AFTER_NO_PROOF = tuple(
    qn(f"w:{tag}")
    for tag in [
        *("snapToGrid", "vanish", "webHidden", "color", "spacing", "w", "kern", "position", "sz", "szCs"),
        *("highlight", "u", "effect", "bdr", "shd", "fitText", "vertAlign", "rtl", "cs", "em", "lang"),
        *("eastAsianLayout", "specVanish", "oMath"),
    ]
)


def _tag(value: str | None) -> str | None:
    """A ``w:lang`` value as a stated language: ``zxx`` is no language; ``None`` for none or one that is no tag."""
    if not value:
        return None
    if value.lower() in (NO_LANGUAGE, "none"):
        return NO_LANGUAGE
    try:
        return normalize_language(value)
    except LanguageError:
        return None


# -- reading ---------------------------------------------------------------------------------------------------------
@dataclass
class _Said:
    """What a layer of properties says of the language: each slot, and whether the words are not to be checked."""

    slots: dict[str, str | None] = field(default_factory=dict)
    no_proof: bool | None = None

    def over(self, below: _Said) -> _Said:
        """This layer over ``below``: what this one says wins."""
        return _Said({**below.slots, **self.slots}, below.no_proof if self.no_proof is None else self.no_proof)

    def language(self, slot: str) -> str | None:
        return NO_LANGUAGE if self.no_proof else self.slots.get(slot)


def _said(properties: Any) -> _Said:  # noqa: ANN401 - a w:rPr or None
    said = _Said()
    if properties is None:
        return said
    if (lang := properties.find(qn("w:lang"))) is not None:
        for slot in _SLOTS:
            if qn(slot) in lang.attrib:
                said.slots[slot] = _tag(lang.get(qn(slot)))
    if (no_proof := properties.find(qn("w:noProof"))) is not None:
        said.no_proof = no_proof.get(qn("w:val"), "true").lower() not in ("0", "false", "off")
    return said


class LanguageReader:
    """Reads the languages of the paragraphs of one document; each style is looked at once."""

    def __init__(self, document: Any) -> None:  # noqa: ANN401 - a python-docx document
        styles = document.styles.element
        self._styles = {each.get(qn("w:styleId")): each for each in styles.findall(qn("w:style"))}
        defaults = styles.find(qn("w:docDefaults") + "/" + qn("w:rPrDefault") + "/" + qn("w:rPr"))
        self._defaults = _said(defaults)
        self._chains: dict[str | None, tuple[_Said, frozenset[str]]] = {}
        self._default_paragraph_style = next(
            (
                style_id
                for style_id, each in self._styles.items()
                if each.get(qn("w:type")) == "paragraph" and each.get(qn("w:default")) in ("1", "true")
            ),
            None,
        )

    def _chain(self, style_id: str | None) -> tuple[_Said, frozenset[str]]:
        """What ``style_id`` and the styles it is based on say, and the names of those that say anything."""
        key = style_id
        if key in self._chains:
            return self._chains[key]
        said, named, seen = _Said(), set(), set()
        while style_id is not None and style_id in self._styles and style_id not in seen:
            seen.add(style_id)
            style = self._styles[style_id]
            own = _said(style.find(qn("w:rPr")))
            if own.slots or own.no_proof is not None:
                name = style.find(qn("w:name"))
                named.add(name.get(qn("w:val")) if name is not None else style_id)
            said = said.over(own)  # walked from the style down to its bases: the nearer one wins
            based = style.find(qn("w:basedOn"))
            style_id = based.get(qn("w:val")) if based is not None else None
        self._chains[key] = found = (said, frozenset(named))
        return found

    def read(self, paragraph: Any) -> ReadLanguages:  # noqa: ANN401 - a python-docx paragraph
        """The language of each character of ``paragraph``'s words (as python-docx's ``paragraph.text`` has them)."""
        element = paragraph._p  # python-docx's own documented way to reach markup it does not model (its FAQ)
        style_id = element.style or self._default_paragraph_style
        paragraph_said, paragraph_styles = self._chain(style_id)
        base = paragraph_said.over(self._defaults)
        chars: list[str | None] = []
        used: set[str] = set()
        for run in element.xpath("./w:r | ./w:hyperlink/w:r"):
            text = DocxRun(run, paragraph).text
            if not text:
                continue
            properties = run.find(qn("w:rPr"))
            character = properties.find(qn("w:rStyle")) if properties is not None else None
            character_said, character_styles = self._chain(
                character.get(qn("w:val")) if character is not None else None
            )
            own = _said(properties)
            said = own.over(character_said).over(base)
            from_style = not own.slots and own.no_proof is None
            if from_style and (character_said.slots or character_said.no_proof is not None):
                used |= character_styles
            elif from_style and (paragraph_said.slots or paragraph_said.no_proof is not None):
                used |= paragraph_styles
            chars += [said.language(slot_of(char)) for char in text]
        return ReadLanguages(tuple(chars), frozenset(used))


# -- writing ---------------------------------------------------------------------------------------------------------
def stated_looks(text: str, languages: Sequence[str | None], looks: Sequence[Any] | None = None) -> list[Any]:
    """The ``w:rPr`` of each character of ``text``: its look (``looks``, ``None`` for none) with the language of
    ``languages`` in it, in the slot of its script, or ``w:noProof`` for no language; where nothing is stated, the
    look says no language at all. Neighbours that look alike share one element, so that they are written as one run."""
    made: dict[tuple[int, str | None, str], Any] = {}
    out: list[Any] = []
    slot = "w:val"
    for index, char in enumerate(text):
        if char.isalpha():
            slot = slot_of(char)
        look = looks[index] if looks is not None else None
        language = languages[index] if index < len(languages) else None
        key = (id(look), language, slot if language not in (None, NO_LANGUAGE) else "")
        if key not in made:
            made[key] = _with_language(look, language, key[2])
        out.append(made[key])
    return out


def _with_language(look: Any, language: str | None, slot: str) -> Any:  # noqa: ANN401 - a w:rPr or None
    if look is None and language is None:
        return None
    properties = deepcopy(look) if look is not None else OxmlElement("w:rPr")
    for child in [each for each in properties if each.tag in _LANGUAGE_TAGS]:
        properties.remove(child)
    if language == NO_LANGUAGE:
        _put_before(properties, OxmlElement("w:noProof"), _AFTER_NO_PROOF)
    elif language is not None:
        lang = OxmlElement("w:lang")
        lang.set(qn(slot), language)
        _put_before(properties, lang, _AFTER_LANG)
    return properties if len(properties) else None


def _put_before(properties: Any, element: Any, later: tuple[str, ...]) -> None:  # noqa: ANN401 - lxml elements
    """Put ``element`` into ``properties`` before the first child that comes after it in the schema's order."""
    after = next((each for each in properties if each.tag in later), None)
    if after is not None:
        after.addprevious(element)
    else:
        properties.append(element)


def language_only(properties: Any) -> bool:  # noqa: ANN401 - a w:rPr
    """Whether ``properties`` say nothing but the words' language: nothing the model does not hold."""
    return all(language_only_tag(child) for child in properties)


def language_only_tag(child: Any) -> bool:  # noqa: ANN401 - a child of w:rPr
    """Whether a part of a run's properties says the words' language."""
    return child.tag in _LANGUAGE_TAGS
