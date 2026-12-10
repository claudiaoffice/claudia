"""The fonts a Word file carries (E3.13 slice j): reading them out of a docx, and putting a document's kept fonts in.

Word keeps an embedded font as a part of its own (``word/fonts/font1.odttf``), related from the font table
(``word/fontTable.xml``): the table's ``w:font`` names the family, and its ``w:embedRegular``, ``w:embedBold``,
``w:embedItalic`` and ``w:embedBoldItalic`` point to the parts with a relationship and give each a key
(``w:fontKey``, a GUID). The part is the font file with its first 32 bytes obfuscated with that key (ECMA-376 Part 1,
17.8.1): each is XORed with a byte of the key, the GUID's 16 bytes read from its last hex digits to its first.
Obfuscation is its own inverse.

:class:`EmbeddedFont` is also what the OpenDocument readers of ``claudia-odf-io`` give: a font file as the package
names it, whatever the package.
"""

from __future__ import annotations

import hashlib
import posixpath
import uuid
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field

from lxml import etree

from .package import read_parts, write_parts
from .xml import parse_xml

#: The most embedded fonts read from one file: a file from anybody cannot make the reader hold more.
MAX_EMBEDDED_FONTS = 64

_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_RELS = "http://schemas.openxmlformats.org/package/2006/relationships"
_TYPES = "http://schemas.openxmlformats.org/package/2006/content-types"
_DOCUMENT = f"{_R}/officeDocument"
_FONT_TABLE = f"{_R}/fontTable"
_FONT = f"{_R}/font"
_OBFUSCATED = "application/vnd.openxmlformats-officedocument.obfuscatedFont"
#: The four places a family has for its files: (element, weight, italic).
_SLOTS = (
    ("embedRegular", 400, False),
    ("embedBold", 700, False),
    ("embedItalic", 400, True),
    ("embedBoldItalic", 700, True),
)
#: How an OOXML boolean attribute says true (ECMA-376 Part 1, 22.9.2.7 ST_OnOff).
_TRUE = frozenset({"1", "true", "on"})
_BOLD_FROM = 600  # a file at least this heavy is bold: semi-bold and heavier


def _bold(weight: int) -> bool:
    return weight >= _BOLD_FROM


def style_name(weight: int, italic: bool) -> str:
    """The style of an embedded file that only its weight and slant name: "Regular", "Bold", "Italic" or "Bold
    Italic" (semi-bold and heavier read as bold). Word's four places and ODF's font faces say no more of a file."""
    return " ".join(filter(None, ("Bold" if _bold(weight) else "", "Italic" if italic else ""))) or "Regular"


@dataclass(frozen=True)
class EmbeddedFont:
    """A font file a document file carries: the ``family`` the file names it by, its ``style``, ``weight`` and slant
    as the file says them (not read from the font, which may be damaged), and its bytes. ``subsetted`` is true when the
    file says it holds only the letters the document used (Word's ``w:subsetted``)."""

    family: str
    style: str
    weight: int
    italic: bool
    data: bytes = field(repr=False)
    subsetted: bool = False


def _w(name: str) -> str:
    return f"{{{_W}}}{name}"


def _rels_name(part: str) -> str:
    folder, name = posixpath.split(part)
    return posixpath.join(folder, "_rels", f"{name}.rels")


def _related(parts: Mapping[str, bytes], source: str, kind: str) -> dict[str, str]:
    """The parts ``source`` relates to with relationships of type ``kind``: relationship id to part name."""
    rels = parts.get(_rels_name(source))
    if rels is None:
        return {}
    found = {}
    for rel in parse_xml(rels).iter(f"{{{_RELS}}}Relationship"):
        if rel.get("Type") != kind or rel.get("TargetMode") == "External":
            continue
        target = rel.get("Target", "")
        name = target.lstrip("/") if target.startswith("/") else posixpath.join(posixpath.dirname(source), target)
        found[rel.get("Id", "")] = posixpath.normpath(name)
    return found


def _font_table(parts: Mapping[str, bytes]) -> str | None:
    """The name of the font table part of a Word package, if it has one."""
    for document in _related(parts, "", _DOCUMENT).values():
        for table in _related(parts, document, _FONT_TABLE).values():
            if table in parts:
                return table
    return None


def _key(guid: str) -> bytes | None:
    digits = guid.strip().strip("{}").replace("-", "")
    try:
        key = bytes.fromhex(digits)
    except ValueError:
        return None
    return key[::-1] if len(key) == 16 else None  # noqa: PLR2004 - a GUID has 16 bytes


def _obfuscated(data: bytes, key: bytes) -> bytes:
    """``data`` with its first 32 bytes XORed with ``key`` (both ways: obfuscating and back)."""
    return bytes(byte ^ key[index % len(key)] for index, byte in enumerate(data[:32])) + data[32:]


def docx_fonts(data: bytes) -> tuple[EmbeddedFont, ...]:
    """The fonts a Word file carries, de-obfuscated, at most :data:`MAX_EMBEDDED_FONTS`. A part whose key is missing or
    is no GUID is given as it is stored (it will not read as a font). Raises what :func:`read_parts` raises for a
    package that is too large."""
    return docx_fonts_in(read_parts(data))


def docx_fonts_in(parts: Mapping[str, bytes]) -> tuple[EmbeddedFont, ...]:
    """The fonts a Word package carries, as :func:`docx_fonts` gives them, from its ``parts`` by their names in the
    zip (relationship parts included): for a reader that has the package open already (PERF-24). Only the parts the
    font table leads to are looked up."""
    table = _font_table(parts)
    if table is None:
        return ()
    targets = _related(parts, table, _FONT)
    found: list[EmbeddedFont] = []
    for font in parse_xml(parts[table]).iter(_w("font")):
        family = (font.get(_w("name")) or "").strip()
        for element, weight, italic in _SLOTS:
            embed = font.find(_w(element))
            if embed is None or not family or len(found) >= MAX_EMBEDDED_FONTS:
                continue
            name = targets.get(embed.get(f"{{{_R}}}id", ""))
            if name is None or name not in parts:
                continue
            key = _key(embed.get(_w("fontKey"), ""))
            stored = parts[name]
            data = stored if key is None else _obfuscated(stored, key)
            subsetted = embed.get(_w("subsetted"), "").strip().lower() in _TRUE
            found.append(EmbeddedFont(family, style_name(weight, italic), weight, italic, data, subsetted))
    return tuple(found)


def _slots_for(files: Sequence[EmbeddedFont]) -> list[tuple[str, EmbeddedFont]]:
    """Which file of a family goes in which of Word's four places: for each, the file of its slant on its side of
    semi-bold nearest to its weight; a place no file fits stays empty."""
    chosen = []
    for element, weight, italic in _SLOTS:
        fitting = [f for f in files if f.italic == italic and _bold(f.weight) == _bold(weight)]
        if fitting:
            chosen.append((element, min(fitting, key=lambda f: abs(f.weight - weight))))
    return chosen


def _fresh(pattern: str, taken: set) -> str:
    """The first of ``pattern`` numbered 1, 2, ... that is not ``taken``; it is taken from now on."""
    number = 1
    while pattern.format(number) in taken:
        number += 1
    taken.add(pattern.format(number))
    return pattern.format(number)


def _xml(root: etree._Element) -> bytes:
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


def with_docx_fonts(data: bytes, fonts: Iterable[EmbeddedFont]) -> bytes:
    """The Word file ``data`` carrying ``fonts`` too, each family under the name given, obfuscated with a key made
    from the file's hash (the same fonts always give the same bytes). A family the file carries already is left as it
    is; a file with no font table is returned unchanged (Claudia's writers always write one)."""
    parts = read_parts(data)
    table_name = _font_table(parts)
    if table_name is None:
        return data
    table = parse_xml(parts[table_name])
    carried = {font.family.casefold() for font in docx_fonts_in(parts)}
    by_family: dict[str, list[EmbeddedFont]] = {}
    for font in fonts:
        if font.family.casefold() not in carried:
            by_family.setdefault(font.family, []).append(font)
    if not by_family:
        return data
    rels_name = _rels_name(table_name)
    rels = parse_xml(parts.get(rels_name, f'<Relationships xmlns="{_RELS}"/>'.encode()))
    ids = {rel.get("Id") for rel in rels}
    names = set(parts)
    elements = {(font.get(_w("name")) or "").casefold(): font for font in table.iter(_w("font"))}
    for family, files in by_family.items():
        element = elements.get(family.casefold())
        if element is None:
            element = etree.SubElement(table, _w("font"))
            element.set(_w("name"), family)
        for stale in [child for child in element if child.tag in {_w(slot) for slot, *_ in _SLOTS}]:
            element.remove(stale)  # references to parts the file does not have
        for slot, font in _slots_for(files):
            guid = uuid.UUID(bytes=hashlib.sha256(font.data).digest()[:16])
            part, rel_id = _fresh("word/fonts/font{}.odttf", names), _fresh("rIdFont{}", ids)
            parts[part] = _obfuscated(font.data, guid.bytes[::-1])  # the key as _key reads it from the GUID
            relationship = etree.SubElement(rels, f"{{{_RELS}}}Relationship")
            relationship.attrib.update(
                {"Id": rel_id, "Type": _FONT, "Target": posixpath.relpath(part, posixpath.dirname(table_name))}
            )
            embed = etree.SubElement(element, _w(slot))
            embed.set(f"{{{_R}}}id", rel_id)
            embed.set(_w("fontKey"), "{" + str(guid).upper() + "}")
    parts[table_name] = _xml(table)
    parts[rels_name] = _xml(rels)
    types = parse_xml(parts["[Content_Types].xml"])
    if not any(d.get("Extension", "").casefold() == "odttf" for d in types.iter(f"{{{_TYPES}}}Default")):
        default = etree.Element(f"{{{_TYPES}}}Default", {"Extension": "odttf", "ContentType": _OBFUSCATED})
        types.insert(0, default)
        parts["[Content_Types].xml"] = _xml(types)
    return write_parts(parts)
