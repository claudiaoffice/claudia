"""The stated languages of an odt's paragraphs and words (E17.7, D1844).

OpenDocument says a language in the text properties of a style: ``fo:language``, ``fo:script`` and ``fo:country`` for
Western words, ``style:language-asian`` (and its script and country) for Chinese, Japanese and Korean,
``style:language-complex`` for the complex scripts; ``zxx`` is "no language". A span's text style, the paragraph's
style (each with the styles it is based on) and the default paragraph style each can say it, the nearest one winning.

Reading is as for docx (:mod:`._languages`): the language most of a paragraph's letters have becomes the paragraph's
when it is not the document's, the words that differ state their own, and a language that came from a named style (not
an automatic one, which is how the file holds direct formatting) is the one loss, ``style-language``.

Writing a new file, a paragraph that states a language gets an automatic paragraph style based on its own that says
it, and words that state one of their own are a span with an automatic text style that says it, each in the
attributes of the script of the words."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

from lxml import etree

from claudia_odf_io import NS, decode_style_name, language_from_parts, parts_of_language, set_text, text_holders

from ._languages import NO_LANGUAGE, ReadLanguages, script_of
from ._odt_word_styles import SpanLook

#: The attributes of ``style:text-properties`` that say a language, by the kind of script: language, script, country.
_ATTRIBUTES = {
    "western": (("fo", "language"), ("fo", "script"), ("fo", "country")),
    "asian": (("style", "language-asian"), ("style", "script-asian"), ("style", "country-asian")),
    "complex": (("style", "language-complex"), ("style", "script-complex"), ("style", "country-complex")),
}


def _q(prefix: str, local: str) -> str:
    return f"{{{NS[prefix]}}}{local}"


_STYLE, _NAME, _FAMILY = _q("style", "style"), _q("style", "name"), _q("style", "family")
_PARENT, _STYLE_NAME, _SPAN = _q("style", "parent-style-name"), _q("text", "style-name"), _q("text", "span")
_PROPERTIES = _q("style", "text-properties")


# -- reading ---------------------------------------------------------------------------------------------------------
def _said(properties: etree._Element | None) -> dict[str, str]:
    """What text properties say of the language, by the kind of script: a tag, or ``zxx`` for no language."""
    found: dict[str, str] = {}
    if properties is None:
        return found
    for kind, ((lp, ll), (sp, sl), (cp, cl)) in _ATTRIBUTES.items():
        language = properties.get(_q(lp, ll))
        if language is None:
            continue
        if language.lower() in ("zxx", "none"):
            found[kind] = NO_LANGUAGE
        elif tag := language_from_parts(language, properties.get(_q(sp, sl)), properties.get(_q(cp, cl))):
            found[kind] = tag
    return found


@dataclass(frozen=True)
class _Layer:
    """What one style says of the language, and the name it is reported by if it is a style of its own (not
    automatic: direct formatting)."""

    said: dict[str, str]
    named: str | None


@dataclass
class OdtLanguageReader:
    """Reads the languages of the paragraphs of one file; each style is looked at once."""

    content: etree._Element
    styles: etree._Element | None
    _found: dict[tuple[str, str], tuple[etree._Element, bool]] = field(default_factory=dict)
    _chains: dict[tuple[str, str | None], tuple[_Layer, ...]] = field(default_factory=dict)
    _default: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for root, common in ((self.content, False), (self.styles, True)):
            if root is None:
                continue
            for holder, named in (("office:automatic-styles", False), ("office:styles", common)):
                for style in root.iterfind(f"{holder}/style:style", NS):
                    key = (style.get(_FAMILY) or "", style.get(_NAME) or "")
                    self._found.setdefault(key, (style, named))
        if self.styles is not None:
            for default in self.styles.iterfind("office:styles/style:default-style", NS):
                if default.get(_FAMILY) == "paragraph":
                    self._default = _said(default.find(_PROPERTIES))

    def _chain(self, family: str, name: str | None) -> tuple[_Layer, ...]:
        """What the style ``name`` of ``family`` and those it is based on say, the nearest first."""
        key = (family, name)
        if key not in self._chains:
            layers, seen = [], set()
            while name and name not in seen and (family, name) in self._found:
                seen.add(name)
                style, named = self._found[(family, name)]
                said = _said(style.find(_PROPERTIES))
                if said:
                    layers.append(_Layer(said, decode_style_name(name) if named else None))
                name = style.get(_PARENT)
            self._chains[key] = tuple(layers)
        return self._chains[key]

    def language_only(self, name: str) -> bool:
        """Whether the automatic text style ``name`` says nothing but a language."""
        found = self._found.get(("text", name))
        if found is None or found[1] or found[0].get(_PARENT):
            return False
        style = found[0]
        properties = style.find(_PROPERTIES)
        if properties is None or len(style) != 1 or len(properties):
            return False
        allowed = {_q(prefix, local) for each in _ATTRIBUTES.values() for prefix, local in each}
        return set(properties.attrib) <= allowed

    def read(self, paragraph: etree._Element, text: str) -> ReadLanguages:
        """The language of each character of ``paragraph``'s text (as :func:`claudia_odf_io.read_text` has it), whose
        words ``text`` say which script each is in."""
        own = self._chain("paragraph", paragraph.get(_STYLE_NAME))
        holders = text_holders(paragraph)
        layers_of: dict[int, tuple[_Layer, ...]] = {}
        chars: list[str | None] = []
        used: set[str] = set()
        for index, holder in enumerate(holders):
            if id(holder) not in layers_of:
                spans: list[_Layer] = []
                element: etree._Element | None = holder
                while element is not None and element is not paragraph:
                    if element.tag == _SPAN:
                        spans += self._chain("text", element.get(_STYLE_NAME))
                    element = element.getparent()
                layers_of[id(holder)] = (*spans, *own, _Layer(self._default, None))
            kind = script_of(text[index] if index < len(text) else " ")
            layer = next((each for each in layers_of[id(holder)] if kind in each.said), None)
            chars.append(layer.said[kind] if layer is not None else None)
            if layer is not None and layer.named is not None:
                used.add(layer.named)
        return ReadLanguages(tuple(chars), frozenset(used))


def language_only(reader: OdtLanguageReader, name: str) -> bool:
    """Whether the automatic text style ``name`` says nothing but a language: a span of it holds nothing the text does
    not (E17.7)."""
    return reader.language_only(name)


# -- writing ---------------------------------------------------------------------------------------------------------
@dataclass
class LanguageStyles:
    """The automatic styles a new file needs to say the languages its paragraphs and words state."""

    new: list[bytes] = field(default_factory=list)
    _names: dict[tuple[str, str | None, str | None, str, tuple[tuple[str, str], ...]], str] = field(
        default_factory=dict
    )

    def name(
        self, family: str, parent: str | None, language: str | None, kind: str, fixed: tuple[tuple[str, str], ...] = ()
    ) -> str:
        """The automatic style of ``family`` (based on ``parent``) that says ``language`` for words of ``kind`` (none:
        no language of their own), and ``fixed``, what words of a word style say of their own where they are (E9.35)."""
        key = (family, parent, language, kind, fixed)
        if key not in self._names:
            what = "Lang" if not fixed else "Word"
            name = f"{'P' if family == 'paragraph' else 'T'}{what}{len(self._names) + 1}"
            self._names[key] = name
            based = f' style:parent-style-name="{parent}"' if parent else ""
            parts = [_attributes(language, kind)] if language else []
            said = " ".join([*parts, *(f'{k}="{v}"' for k, v in fixed)])
            self.new.append(
                f'<style:style xmlns:style="{NS["style"]}" xmlns:fo="{NS["fo"]}" style:name="{name}"'
                f' style:family="{family}"{based}><style:text-properties {said}/>'
                "</style:style>".encode()
            )
        return self._names[key]


def _attributes(language: str, kind: str) -> str:
    """The attributes that say ``language`` for words of ``kind``; no language is said for every kind."""
    if language == NO_LANGUAGE:
        return " ".join(f'{p}:{lang}="zxx" {cp}:{cl}="none"' for (p, lang), _, (cp, cl) in _ATTRIBUTES.values())
    name, script, country = parts_of_language(language)
    (lp, ll), (sp, sl), (cp, cl) = _ATTRIBUTES[kind]
    said = f'{lp}:{ll}="{name}"'
    said += f' {sp}:{sl}="{script}"' if script else ""
    return said + (f' {cp}:{cl}="{country}"' if country else "")


def kind_of(text: str) -> str:
    """The kind of script of the first letter of ``text`` (Western when it has none)."""
    return next((script_of(char) for char in text if char.isalpha()), "western")


def write_stated(
    paragraph: etree._Element,
    body: str,
    words: Sequence[str | None],
    own: str | None,
    styles: LanguageStyles,
    looks: Sequence[SpanLook | None] = (),
) -> None:
    """Give ``paragraph`` (a new one, with no text yet) the words ``body``, those of a language of their own (``words``,
    one per character; ``None`` where they state none) and those in a word style (``looks``, E9.35) in spans that say
    it, and say its own language ``own`` in an automatic style based on its style."""
    if own is not None:
        paragraph.set(_STYLE_NAME, styles.name("paragraph", paragraph.get(_STYLE_NAME), own, kind_of(body)))
    stretches: list[tuple[int, int, tuple[str | None, SpanLook | None]]] = []
    for index in range(len(body)):
        language = words[index] if index < len(words) and words[index] != own else None
        key = (language, looks[index] if index < len(looks) else None)
        if stretches and stretches[-1][2] == key:
            stretches[-1] = (stretches[-1][0], index + 1, key)
        else:
            stretches.append((index, index + 1, key))
    if not any(language or look for _, _, (language, look) in stretches):
        set_text(paragraph, body)
        return
    for start, end, (language, look) in stretches:
        span = etree.SubElement(paragraph, _SPAN, nsmap={"text": NS["text"]})
        if language is not None or (look is not None and look.fixed):
            parent, fixed = (look.name, look.fixed) if look is not None else (None, ())
            span.set(_STYLE_NAME, styles.name("text", parent, language, kind_of(body[start:end]), fixed))
        elif look is not None:
            span.set(_STYLE_NAME, look.name)
        set_text(span, body[start:end])
