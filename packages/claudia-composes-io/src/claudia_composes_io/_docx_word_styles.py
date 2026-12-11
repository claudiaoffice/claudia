"""Word styles in a docx (E9.35, D2243): named character styles, out and in.

Writing, each word style the text uses is a character style (``w:type="character"``) under its own name — Emphasis,
Strong and Link under the names Word knows them by (Emphasis, Strong, Hyperlink) — and the words in it name it in
``w:rStyle``, so the file comes back as it went. Bold and italic in a Word character style are *toggles*: they turn
the paragraph's bold or italic over, which is what the opposite slant and one step bolder mean (D2241).

Reading, a character style becomes a word style: Emphasis, Strong and Hyperlink the built-ins, one with the name of a
word style the text has that one, any other a new word style of what it says that a word style may hold. Words with
no character style keep five plain looks as the built-ins, as a paste does: bold Strong, italic Emphasis, a monospace
font Code, superscript and subscript Raised and Lowered. Other direct formatting stays a counted loss (``formatting``)
until provisional word styles (E9.8, D2004)."""

from __future__ import annotations

from collections.abc import Collection, Sequence
from copy import deepcopy
from typing import Any

from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.run import Run as DocxRun

from claudia_core import WORD_KIND, StyleBook, StyleDef

#: The word styles Word has a character style of its own for, by the name Word gives it.
WORD_NAME_OF = {"emphasis": "Emphasis", "strong": "Strong", "link": "Hyperlink"}
_BUILT_IN_OF = {name.casefold(): style for style, name in WORD_NAME_OF.items()}
#: A font a file names for a CSS generic family, and the generic family of a font a file names.
_GENERIC_FONTS = {"monospace": "Courier New", "serif": "Times New Roman", "sans-serif": "Arial"}
_MONOSPACE = ("courier", "consolas", "mono", "menlo", "monaco", "lucida console")
#: The children of ``w:rPr`` in the schema's order (ECMA-376 §17.3.2), as far as a word style writes them.
_ORDER = tuple(
    qn(f"w:{tag}")
    for tag in [
        *("rStyle", "rFonts", "b", "bCs", "i", "iCs", "caps", "smallCaps", "strike", "dstrike", "outline", "shadow"),
        *("emboss", "imprint", "noProof", "snapToGrid", "vanish", "webHidden", "color", "spacing", "w", "kern"),
        *("position", "sz", "szCs", "highlight", "u", "effect", "bdr", "shd", "fitText", "vertAlign", "rtl", "cs"),
        *("em", "lang", "eastAsianLayout", "specVanish", "oMath"),
    ]
)
#: What a run's own look may say and still be no look of its own: what the text holds as its language and word style.
WORD_STYLE_TAGS = frozenset(qn(f"w:{tag}") for tag in ("rStyle", "b", "bCs", "i", "iCs", "vertAlign"))


def _on(element: Any) -> bool:  # noqa: ANN401 - a toggle element of w:rPr
    return element.get(qn("w:val"), "true").lower() not in ("0", "false", "off", "none")


def _put(properties: Any, element: Any) -> None:  # noqa: ANN401 - lxml elements
    """Put ``element`` into ``properties`` in the schema's order, in place of one of its kind."""
    for old in properties.findall(element.tag):
        properties.remove(old)
    rank = _ORDER.index(element.tag)
    after = next((each for each in properties if each.tag in _ORDER and _ORDER.index(each.tag) > rank), None)
    if after is not None:
        after.addprevious(element)
    else:
        properties.append(element)


def _element(tag: str, **attributes: str) -> Any:  # noqa: ANN401
    made = OxmlElement(tag)
    for name, value in attributes.items():
        made.set(qn(f"w:{name}"), value)
    return made


# -- writing ---------------------------------------------------------------------------------------------------------
def _colour(value: str, colours: dict[str, str]) -> str | None:
    """A word style's colour (a palette role, D2241) as the file's ``RRGGBB``."""
    if value.startswith("@"):
        value = colours.get(value[1:].split("/")[0], "")
    return value[1:7].upper() if value.startswith("#") and len(value) >= 7 else None  # noqa: PLR2004 - #rrggbb


def character_properties(css: dict[str, str], colours: dict[str, str]) -> list[Any]:
    """The ``w:rPr`` children that say what a word style says (D2241), in the schema's order."""
    out: list[Any] = []
    weight = css.get("font-weight", "")
    if weight:
        bold = weight in ("bold", "bolder") or (weight.isdigit() and int(weight) >= 600)  # noqa: PLR2004
        out.append(_element("w:b") if bold else _element("w:b", val="0"))
    slant = css.get("font-style", "")
    if slant:
        out.append(_element("w:i") if slant in ("opposite", "italic", "oblique") else _element("w:i", val="0"))
    if family := css.get("font-family", "").split(",")[0].strip().strip("'\""):
        font = _GENERIC_FONTS.get(family, family)
        out.insert(0, _element("w:rFonts", ascii=font, hAnsi=font, cs=font))
    if css.get("font-variant-caps") == "small-caps":
        out.append(_element("w:smallCaps"))
    decoration = css.get("text-decoration", "")
    if "line-through" in decoration:
        out.append(_element("w:strike"))
    if (colour := _colour(css.get("color", ""), colours)) is not None:
        out.append(_element("w:color", val=colour))
    if "underline" in decoration:
        out.append(_element("w:u", val="single"))
    position = css.get("font-variant-position")
    if position in ("super", "sub"):
        out.append(_element("w:vertAlign", val="superscript" if position == "super" else "subscript"))
    return out


def write_word_styles(
    document: Any,  # noqa: ANN401
    book: StyleBook,
    colours: dict[str, str],
    used: set[str],
    kept: Collection[str] = (),
) -> dict[str, str]:
    """Write the word styles of ``book`` the text uses (``used``) as character styles of ``document``; the Word style id
    of each, by word style id. A word style in ``kept`` that the file has a character style of already is left as the
    file has it (a kept file whose word style nobody changed, D2023)."""
    styles = document.styles
    ids: dict[str, str] = {}
    for style in book:
        if style.kind != WORD_KIND or style.id not in used:
            continue
        name = WORD_NAME_OF.get(style.id, style.name)
        found = next((s for s in styles if s.type == WD_STYLE_TYPE.CHARACTER and s.name == name), None)
        if found is not None and style.id in kept:
            ids[style.id] = found.style_id
            continue
        word = found if found is not None else styles.add_style(name, WD_STYLE_TYPE.CHARACTER)
        properties = word.element.find(qn("w:rPr"))
        if properties is not None:
            word.element.remove(properties)
        properties = OxmlElement("w:rPr")
        for part in character_properties(dict(book.computed(style.id)), colours):
            _put(properties, part)
        word.element.append(properties)
        ids[style.id] = word.style_id
    return ids


def styled_looks(text: str, word_styles: Sequence[str | None], looks: Sequence[Any] | None) -> list[Any] | None:  # noqa: ANN401
    """The ``w:rPr`` of each character of ``text`` with its word style's ``w:rStyle`` in it (``word_styles``: the Word
    style id of each character's, ``None`` for none); ``looks`` unchanged when no character has one."""
    if not any(word_styles) and (looks is None or not any(_has_style(look) for look in looks)):
        return list(looks) if looks is not None else None
    made: dict[tuple[int, str | None], Any] = {}
    out: list[Any] = []
    for index in range(len(text)):
        look = looks[index] if looks is not None else None
        style = word_styles[index] if index < len(word_styles) else None
        key = (id(look), style)
        if key not in made:
            properties = deepcopy(look) if look is not None else OxmlElement("w:rPr")
            for old in properties.findall(qn("w:rStyle")):  # a word style taken off is gone from the file too
                properties.remove(old)
            if style is not None:
                _put(properties, _element("w:rStyle", val=style))
            made[key] = properties if len(properties) else None
        out.append(made[key])
    return out


def _has_style(look: Any) -> bool:  # noqa: ANN401 - a w:rPr or None
    return look is not None and look.find(qn("w:rStyle")) is not None


# -- reading ---------------------------------------------------------------------------------------------------------
class WordStyleReader:
    """Reads the word styles of the words of one document into ``book``: a character style the first time it is met
    becomes a word style (or is the built-in it is), then it is that one."""

    def __init__(self, document: Any, book: StyleBook) -> None:  # noqa: ANN401 - a python-docx document
        self.book = book
        found = document.styles.element.findall(qn("w:style"))
        self._styles = {each.get(qn("w:styleId")): each for each in found if each.get(qn("w:type")) == "character"}
        self._paragraph_styles = {
            each.get(qn("w:styleId")): each for each in found if each.get(qn("w:type")) == "paragraph"
        }
        self._default = next(
            (k for k, each in self._paragraph_styles.items() if each.get(qn("w:default")) in ("1", "true")), None
        )
        self._ids: dict[str, str | None] = {}
        self._around: dict[str | None, tuple[bool, bool]] = {}

    def read(self, paragraph: Any) -> tuple[str | None, ...]:  # noqa: ANN401 - a python-docx paragraph
        """The word style of each character of ``paragraph``'s words (as python-docx's ``paragraph.text`` has them).
        Bold and italic words in a paragraph style that is bold or italic already are no Strong or Emphasis: they
        look like the paragraph (a heading's words that Word marks bold one by one)."""
        around = self._bold_italic(paragraph._p.style or self._default)
        chars: list[str | None] = []
        for run in paragraph._p.xpath("./w:r | ./w:hyperlink/w:r"):
            text = DocxRun(run, paragraph).text
            if text:
                chars += [self.of_run(run.find(qn("w:rPr")), around)] * len(text)
        return tuple(chars)

    def _bold_italic(self, style_id: str | None) -> tuple[bool, bool]:
        """Whether a paragraph style (with the styles it is based on) is bold, and whether it is italic; each style
        looked at once."""
        if style_id not in self._around:
            bold = italic = None
            seen: set[str] = set()
            current = style_id
            while current is not None and current in self._paragraph_styles and current not in seen:
                if bold is not None and italic is not None:
                    break
                seen.add(current)
                element = self._paragraph_styles[current]
                properties = element.find(qn("w:rPr"))
                if properties is not None:
                    if bold is None and (b := properties.find(qn("w:b"))) is not None:
                        bold = _on(b)
                    if italic is None and (i := properties.find(qn("w:i"))) is not None:
                        italic = _on(i)
                based = element.find(qn("w:basedOn"))
                current = based.get(qn("w:val")) if based is not None else None
            self._around[style_id] = (bool(bold), bool(italic))
        return self._around[style_id]

    def of_run(self, properties: Any, around: tuple[bool, bool] = (False, False)) -> str | None:  # noqa: ANN401 - w:rPr
        """The word style of a run's words (its ``w:rPr``), in a paragraph as bold and italic as ``around`` says."""
        if properties is None:
            return None
        if (named := properties.find(qn("w:rStyle"))) is not None and (style := self._of_style(named.get(qn("w:val")))):
            return style
        return _plain_look(properties, around)

    def _of_style(self, style_id: str | None) -> str | None:
        if style_id is None or style_id not in self._styles:
            return None
        if style_id not in self._ids:
            self._ids[style_id] = self._made(self._styles[style_id])
        return self._ids[style_id]

    def _made(self, element: Any) -> str | None:  # noqa: ANN401 - a w:style
        """The word style a character style is: a built-in, one of the same name, or a new one of what it says."""
        name_element = element.find(qn("w:name"))
        name = (name_element.get(qn("w:val")) if name_element is not None else "") or element.get(qn("w:styleId"))
        if (built_in := _BUILT_IN_OF.get(name.casefold())) in self.book:
            return built_in
        same = next((s for s in self.book if s.kind == WORD_KIND and s.name.casefold() == name.casefold()), None)
        if same is not None:
            return same.id
        css = _css_of(element.find(qn("w:rPr")))
        if not css:
            return None  # a character style that says nothing a word style holds: its words keep their plain look
        made = StyleDef(self.book.unique_id(name), name, "", None, css, kind=WORD_KIND)
        try:
            self.book.add(made)
        except ValueError:
            return None
        return made.id


def _plain_look(properties: Any, around: tuple[bool, bool] = (False, False)) -> str | None:  # noqa: ANN401 - a w:rPr
    """The built-in word style the words' own look is, as a paste maps it (D2243), in a paragraph bold and italic as
    ``around`` says; ``None`` for none."""
    fonts = properties.find(qn("w:rFonts"))
    if fonts is not None and any(m in (fonts.get(qn("w:ascii")) or "").lower() for m in _MONOSPACE):
        return "code"
    if (align := properties.find(qn("w:vertAlign"))) is not None:
        found = {"superscript": "raised", "subscript": "lowered"}.get(align.get(qn("w:val"), ""))
        if found:
            return found
    if (bold := properties.find(qn("w:b"))) is not None and _on(bold) and not around[0]:
        return "strong"
    if (italic := properties.find(qn("w:i"))) is not None and _on(italic) and not around[1]:
        return "emphasis"
    return None


def _css_of(properties: Any) -> dict[str, str]:  # noqa: ANN401 - a w:rPr or None
    """What a character style says, as far as a word style may say it (D2241): bold and italic are Word's toggles,
    one step bolder and the opposite slant; a colour of its own is not a word style's and stays behind."""
    css: dict[str, str] = {}
    if properties is None:
        return css
    if (bold := properties.find(qn("w:b"))) is not None:
        css["font-weight"] = "bolder" if _on(bold) else "normal"
    if (italic := properties.find(qn("w:i"))) is not None:
        css["font-style"] = "opposite" if _on(italic) else "normal"
    if (fonts := properties.find(qn("w:rFonts"))) is not None and (family := fonts.get(qn("w:ascii"))):
        css["font-family"] = "monospace" if any(m in family.lower() for m in _MONOSPACE) else family
    if (caps := properties.find(qn("w:smallCaps"))) is not None and _on(caps):
        css["font-variant-caps"] = "small-caps"
    lines = []
    if (underline := properties.find(qn("w:u"))) is not None and underline.get(qn("w:val"), "single") != "none":
        lines.append("underline")
    if (strike := properties.find(qn("w:strike"))) is not None and _on(strike):
        lines.append("line-through")
    if lines:
        css["text-decoration"] = " ".join(lines)
    if (align := properties.find(qn("w:vertAlign"))) is not None:
        position = {"superscript": "super", "subscript": "sub"}.get(align.get(qn("w:val"), ""))
        if position:
            css["font-variant-position"] = position
    return css


__all__ = ["WORD_NAME_OF", "WORD_STYLE_TAGS", "WordStyleReader", "styled_looks", "write_word_styles"]
