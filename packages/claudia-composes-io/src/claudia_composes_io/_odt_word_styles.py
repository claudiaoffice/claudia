"""Word styles in an odt (E9.35, D2243): named text styles, out and in.

Writing, each word style the text uses is a text style of ``styles.xml`` under its own name — Emphasis, Strong, Code
and Link under the names LibreOffice gives its own (Emphasis, Strong Emphasis, Source Text, Internet link) — and its
words are a span of it, so the file comes back as it went. OpenDocument has no toggle: the opposite slant and one step
bolder are written as italic and bold, and where a paragraph is italic or bold already, the words are a span of an
automatic style based on the word style that says the slant or weight they come to there (D2243: "written as fixed
values at each use").

Reading, a span's named text style becomes a word style: LibreOffice's Emphasis, Strong Emphasis, Source Text and
Internet link the built-ins, one with the name of a word style the text has that one, any other a new word style of
what it says that a word style may hold. Words in no named style keep five plain looks as the built-ins, as a paste
does: bold Strong, italic Emphasis, a monospace font Code, raised and lowered text Raised and Lowered."""

from __future__ import annotations

from dataclasses import dataclass, field
from html import escape

from lxml import etree

from claudia_composes import TextModel
from claudia_core import WORD_KIND, Paragraph, StyleBook, StyleDef
from claudia_odf_io import NS, decode_style_name, encode_style_name, text_holders

#: The word styles LibreOffice has a text style of its own for, by its display name.
ODF_NAME_OF = {"emphasis": "Emphasis", "strong": "Strong Emphasis", "code": "Source Text", "link": "Internet link"}
_BUILT_IN_OF = {name.casefold(): style for style, name in ODF_NAME_OF.items()}
_GENERIC_FONTS = {"monospace": "Courier New", "serif": "Times New Roman", "sans-serif": "Arial"}
_MONOSPACE = ("courier", "consolas", "mono", "menlo", "monaco", "lucida console", "source code")
_BOLD = 600  # the weight from which a font is bold


def _q(prefix: str, local: str) -> str:
    return f"{{{NS[prefix]}}}{local}"


_STYLE, _NAME, _FAMILY = _q("style", "style"), _q("style", "name"), _q("style", "family")
_DISPLAY, _PARENT = _q("style", "display-name"), _q("style", "parent-style-name")
_STYLE_NAME, _SPAN, _PROPERTIES = _q("text", "style-name"), _q("text", "span"), _q("style", "text-properties")


# -- writing ---------------------------------------------------------------------------------------------------------
def _bold(weight: str) -> bool:
    return weight in ("bold", "bolder") or (weight.isdigit() and int(weight) >= _BOLD)


def _colour(value: str, colours: dict[str, str]) -> str | None:
    if value.startswith("@"):
        value = colours.get(value[1:].split("/")[0], "")
    return value[:7] if value.startswith("#") and len(value) >= 7 else None  # noqa: PLR2004 - #rrggbb


def text_properties(css: dict[str, str], colours: dict[str, str]) -> list[tuple[str, str]]:
    """The attributes of ``style:text-properties`` that say what a word style says, the relative slant and weight as
    they come to in upright, regular words."""
    out: list[tuple[str, str]] = []
    if weight := css.get("font-weight"):
        out.append(("fo:font-weight", "bold" if _bold(weight) else "normal"))
    if slant := css.get("font-style"):
        out.append(("fo:font-style", "italic" if slant in ("opposite", "italic", "oblique") else "normal"))
    if family := css.get("font-family", "").split(",")[0].strip().strip("'\""):
        out.append(("fo:font-family", f"'{_GENERIC_FONTS.get(family, family)}'"))
    if css.get("font-variant-caps") == "small-caps":
        out.append(("fo:font-variant", "small-caps"))
    position = css.get("font-variant-position")
    if position in ("super", "sub"):
        out.append(("style:text-position", f"{position} 58%"))
    decoration = css.get("text-decoration", "")
    if "underline" in decoration:
        out += [("style:text-underline-style", "solid"), ("style:text-underline-width", "auto")]
        out.append(("style:text-underline-color", "font-color"))
    if "line-through" in decoration:
        out.append(("style:text-line-through-style", "solid"))
    if (colour := _colour(css.get("color", ""), colours)) is not None:
        out.append(("fo:color", colour))
    return out


def word_style_names(model: TextModel, used: set[str]) -> dict[str, str]:
    """The ``style:name`` of the text style of each word style the text uses."""
    return {
        style.id: encode_style_name(ODF_NAME_OF.get(style.id, style.name))
        for style in model.styles
        if style.kind == WORD_KIND and style.id in used
    }


def named_text_styles(model: TextModel, names: dict[str, str]) -> str:
    """The text styles of ``styles.xml`` for the word styles of ``names``."""
    colours = model.palette.colours()
    out = []
    for style_id, name in names.items():
        style = model.styles.get(style_id)
        said = " ".join(
            f'{key}="{escape(value)}"' for key, value in text_properties(dict(model.styles.computed(style_id)), colours)
        )
        display = escape(ODF_NAME_OF.get(style_id, style.name))
        out.append(
            f'<style:style style:name="{name}" style:display-name="{display}" style:family="text">'
            f"<style:text-properties {said}/></style:style>"
        )
    return "".join(out)


def fixed_at_use(book: StyleBook, word: str, paragraph_style: str) -> tuple[tuple[str, str], ...]:
    """What a span in the word style ``word`` says of its own in a paragraph in ``paragraph_style`` (D2243): the slant
    and weight the relative ones come to where the paragraph is italic or bold already."""
    css, around = book.computed(word), book.computed(paragraph_style)
    out: list[tuple[str, str]] = []
    if css.get("font-style") == "opposite" and around.get("font-style", "normal") in ("italic", "oblique"):
        out.append(("fo:font-style", "normal"))
    if css.get("font-weight") == "bolder" and _bold(around.get("font-weight", "400")):
        out.append(("fo:font-weight", "900"))
    return tuple(out)


@dataclass(frozen=True)
class SpanLook:
    """What a character's span says beside its language: the named text style of its word style, and what it says of
    its own there (:func:`fixed_at_use`)."""

    name: str
    fixed: tuple[tuple[str, str], ...] = ()


def span_looks(model: TextModel, paragraph: Paragraph, names: dict[str, str], body: str) -> list[SpanLook | None]:
    """The span look of each character of ``body``, the words of ``paragraph`` as written (``None``: none). Words that
    are not the paragraph's as it is (a replacement written for a proposal) are left plain."""
    if len(body) != len(paragraph.text):
        return [None] * len(body)
    looks: dict[str, SpanLook] = {}
    out: list[SpanLook | None] = []
    for run in paragraph.runs:
        style = run.word_style
        if style and style in names and style not in looks:
            looks[style] = SpanLook(names[style], fixed_at_use(model.styles, style, paragraph.style))
        out += [looks.get(style) if style else None] * run.length
    return (out + [None] * len(body))[: len(body)]


# -- reading ---------------------------------------------------------------------------------------------------------
@dataclass
class OdtWordStyleReader:
    """Reads the word styles of the words of one file into ``book``: a named text style the first time it is met
    becomes a word style (or is the built-in it is), then it is that one."""

    content: etree._Element
    styles: etree._Element | None
    book: StyleBook
    _found: dict[str, tuple[etree._Element, bool]] = field(default_factory=dict)
    _ids: dict[str, str | None] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for root, common in ((self.content, False), (self.styles, True)):
            if root is None:
                continue
            for holder, named in (("office:automatic-styles", False), ("office:styles", common)):
                for style in root.iterfind(f"{holder}/style:style", NS):
                    if style.get(_FAMILY) == "text":
                        self._found.setdefault(style.get(_NAME) or "", (style, named))

    def read(self, paragraph: etree._Element) -> tuple[str | None, ...]:
        """The word style of each character of ``paragraph``'s text (as :func:`claudia_odf_io.read_text` has it)."""
        out: list[str | None] = []
        known: dict[int, str | None] = {}
        for holder in text_holders(paragraph):
            if id(holder) not in known:
                known[id(holder)] = self._of_holder(holder, paragraph)
            out.append(known[id(holder)])
        return tuple(out)

    def holds(self, name: str) -> bool:
        """Whether a span of the text style ``name`` says nothing a word style does not hold (no formatting lost): a
        named text style that is a word style, or an automatic one of the five plain looks or based on such a one."""
        return self._of_style(name) is not None

    def _of_holder(self, holder: etree._Element, paragraph: etree._Element) -> str | None:
        element: etree._Element | None = holder
        while element is not None and element is not paragraph:
            if element.tag == _SPAN and (found := self._of_style(element.get(_STYLE_NAME))) is not None:
                return found
            element = element.getparent()
        return None

    def _of_style(self, name: str | None) -> str | None:
        if not name or name not in self._found:
            return None
        if name not in self._ids:
            style, named = self._found[name]
            parent = style.get(_PARENT)
            if named:
                self._ids[name] = self._made(style, name)
            elif parent and parent in self._found and self._found[parent][1]:
                self._ids[name] = self._made(self._found[parent][0], parent)
            else:
                self._ids[name] = _plain_look(style.find(_PROPERTIES))
        return self._ids[name]

    def _made(self, style: etree._Element, name: str) -> str | None:
        """The word style a named text style is: a built-in, one of the same name, or a new one of what it says."""
        display = style.get(_DISPLAY) or decode_style_name(name)
        if (built_in := _BUILT_IN_OF.get(display.casefold())) in self.book:
            return built_in
        same = next((s for s in self.book if s.kind == WORD_KIND and s.name.casefold() == display.casefold()), None)
        if same is not None:
            return same.id
        css = _css_of(style.find(_PROPERTIES))
        if not css:
            return None
        made = StyleDef(self.book.unique_id(display), display, "", None, css, kind=WORD_KIND)
        try:
            self.book.add(made)
        except ValueError:
            return None
        return made.id


def _plain_look(properties: etree._Element | None) -> str | None:
    """The built-in word style an automatic style's look is, as a paste maps it (D2243); ``None`` for none."""
    if properties is None:
        return None
    family = (properties.get(_q("fo", "font-family")) or properties.get(_q("style", "font-name")) or "").lower()
    if any(m in family for m in _MONOSPACE):
        return "code"
    if (position := _position(properties)) is not None:
        return "raised" if position == "super" else "lowered"
    if _bold(properties.get(_q("fo", "font-weight")) or ""):
        return "strong"
    if (properties.get(_q("fo", "font-style")) or "") in ("italic", "oblique"):
        return "emphasis"
    return None


def _position(properties: etree._Element) -> str | None:
    """``super`` or ``sub`` for raised or lowered text (``style:text-position``: a keyword or a percentage, below
    the line when negative); ``None`` for text on the line."""
    found = (properties.get(_q("style", "text-position")) or "").split()
    if not found or found[0] in ("0%", "0"):
        return None
    if found[0] in ("super", "sub"):
        return found[0]
    return "sub" if found[0].startswith("-") else "super"


def _css_of(properties: etree._Element | None) -> dict[str, str]:
    """What a named text style says, as far as a word style may say it (D2241): bold and italic are the relative
    weight and slant a word style says; a colour of its own is not a word style's and stays behind."""
    css: dict[str, str] = {}
    if properties is None:
        return css
    if weight := properties.get(_q("fo", "font-weight")):
        css["font-weight"] = "bolder" if _bold(weight) else "normal"
    if slant := properties.get(_q("fo", "font-style")):
        css["font-style"] = "opposite" if slant in ("italic", "oblique") else "normal"
    family = properties.get(_q("fo", "font-family")) or properties.get(_q("style", "font-name"))
    if family:
        family = family.strip("'\"")
        css["font-family"] = "monospace" if any(m in family.lower() for m in _MONOSPACE) else family
    if properties.get(_q("fo", "font-variant")) == "small-caps":
        css["font-variant-caps"] = "small-caps"
    if (position := _position(properties)) is not None:
        css["font-variant-position"] = position
    lines = []
    if properties.get(_q("style", "text-underline-style"), "none") != "none":
        lines.append("underline")
    if properties.get(_q("style", "text-line-through-style"), "none") != "none":
        lines.append("line-through")
    if lines:
        css["text-decoration"] = " ".join(lines)
    return css


__all__ = [
    "ODF_NAME_OF",
    "OdtWordStyleReader",
    "SpanLook",
    "fixed_at_use",
    "named_text_styles",
    "span_looks",
    "text_properties",
    "word_style_names",
]
