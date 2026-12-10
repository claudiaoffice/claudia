"""The fonts of an OpenDocument file (E3.13): a style's text properties name a font either by a font face of the file
(``style:font-name``, declared in ``office:font-face-decls`` with its family in ``svg:font-family``) or by a CSS-like
family list (``fo:font-family``). Only the Latin font is read: ``style:font-name-asian`` and ``-complex`` are not
modelled.

A font face may also refer to a font file the package carries (``svg:font-face-src``/``svg:font-face-uri``, a part
such as ``Fonts/SourceSerif4-Regular.ttf`` listed in the manifest): :func:`odf_fonts` reads those, and
:func:`with_odf_fonts` adds a document's kept fonts to a file it writes (slice j).
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterable, Mapping

from lxml import etree

from claudia_opc_io import MAX_EMBEDDED_FONTS, EmbeddedFont, parse_xml, read_parts, style_name, write_parts

from .names import NS, qname
from .package import read_manifest, update_manifest
from .splice import XmlPart


def _first(families: str) -> str | None:
    for part in families.split(","):
        name = part.strip().strip("'\"").strip()
        if name:
            return name
    return None


def font_faces(*roots: etree._Element | None) -> dict[str, str]:
    """Every font face declared in ``roots`` (``content.xml``, ``styles.xml``), its name to its family, unquoted. The
    first declaration of a name wins."""
    faces: dict[str, str] = {}
    for root in roots:
        if root is None:
            continue
        for face in root.iter(qname("style:font-face")):
            name = face.get(qname("style:name"))
            family = _first(face.get(qname("svg:font-family")) or "") or name
            if name and family:
                faces.setdefault(name, family)
    return faces


def font_of(properties: etree._Element | None, faces: dict[str, str]) -> str | None:
    """The font a ``style:text-properties`` element names, or ``None`` if it names none: its font face's family (the
    face's name itself if the file does not declare it), else the first family of ``fo:font-family``."""
    if properties is None:
        return None
    face = properties.get(qname("style:font-name"))
    if face:
        return faces.get(face, face)
    return _first(properties.get(qname("fo:font-family")) or "")


# -- the font files a package carries (E3.13 slice j) ------------------------------------------------------------------
#: LibreOffice's extension namespace: it says the weight and slant of an embedded file on its ``svg:font-face-uri``.
_LOEXT = "urn:org:documentfoundation:names:experimental:office:xmlns:loext:1.0"
_MANIFEST = "META-INF/manifest.xml"
_WEIGHTS = {"normal": 400, "bold": 700}
_FONT_MEDIA = {"truetype": "application/x-font-ttf", "opentype": "application/x-font-otf"}


def _weight(value: str | None) -> int:
    text = (value or "normal").strip()
    return int(text) if text.isdigit() else _WEIGHTS.get(text, 400)


def _embedded(parts: Mapping[str, bytes]) -> list[EmbeddedFont]:
    if _MANIFEST not in parts:
        return []
    listed = read_manifest(parts[_MANIFEST])
    found: dict[str, EmbeddedFont] = {}
    for name in ("styles.xml", "content.xml"):
        if name not in parts:
            continue
        for face in parse_xml(parts[name]).iter(qname("style:font-face")):
            family = _first(face.get(qname("svg:font-family")) or "") or face.get(qname("style:name"))
            for uri in face.iter(qname("svg:font-face-uri")):
                path = (uri.get(qname("xlink:href")) or "").removeprefix("./")
                if not family or path in found or path not in listed or path not in parts:
                    continue
                if len(found) >= MAX_EMBEDDED_FONTS:
                    return list(found.values())
                weight = _weight(uri.get(f"{{{_LOEXT}}}font-weight") or face.get(qname("svg:font-weight")))
                italic = (uri.get(f"{{{_LOEXT}}}font-style") or face.get(qname("svg:font-style")) or "") in {
                    "italic",
                    "oblique",
                }
                found[path] = EmbeddedFont(family, style_name(weight, italic), weight, italic, parts[path])
    return list(found.values())


def odf_fonts(data: bytes) -> tuple[EmbeddedFont, ...]:
    """The fonts an OpenDocument file carries (odt, ods, odp), at most :data:`~claudia_opc_io.MAX_EMBEDDED_FONTS`: the
    parts a font face of ``styles.xml`` or ``content.xml`` names in its ``svg:font-face-uri`` and the manifest lists.
    The family is the face's; weight and slant are LibreOffice's ``loext:`` attributes of the reference or the face's
    own, normal when neither says. Raises what :func:`~claudia_opc_io.read_parts` raises for a package that is too
    large."""
    return odf_fonts_in(read_parts(data))


def odf_fonts_in(parts: Mapping[str, bytes]) -> tuple[EmbeddedFont, ...]:
    """The fonts an OpenDocument package carries, as :func:`odf_fonts` gives them, from its ``parts`` by their names
    in the zip: for a reader that has the package unpacked already (PERF-24)."""
    return tuple(_embedded(parts))


def with_odf_fonts(data: bytes, fonts: Iterable[EmbeddedFont]) -> bytes:
    """The OpenDocument file ``data`` carrying ``fonts`` too: each file as a part ``Fonts/<sha256>.ttf`` (or ``.otf``)
    listed in the manifest, and a font face of its family in ``styles.xml`` that refers to it. A family the file
    carries already is left as it is, and a package without ``styles.xml`` is returned unchanged (Claudia's writers
    always write one). The same fonts always give the same bytes."""
    parts = read_parts(data)
    if "styles.xml" not in parts:
        return data
    carried = {font.family.casefold() for font in _embedded(parts)}
    by_family: dict[str, list[EmbeddedFont]] = {}
    for font in fonts:
        if font.family.casefold() not in carried:
            by_family.setdefault(font.family, []).append(font)
    if not by_family:
        return data
    styles = XmlPart(parts["styles.xml"])
    taken = {face.get(qname("style:name")) for face in styles.root.iter(qname("style:font-face"))}
    nsmap = {prefix: NS[prefix] for prefix in ("style", "svg", "xlink")}
    faces, listed = [], {}
    for family, files in by_family.items():
        name, number = family, 1
        while name in taken:
            number += 1
            name = f"{family} {number}"
        taken.add(name)
        face = etree.Element(
            qname("style:font-face"), {qname("style:name"): name, qname("svg:font-family"): f"'{family}'"}, nsmap=nsmap
        )
        source = etree.SubElement(face, qname("svg:font-face-src"))
        for font in files:
            kind = "opentype" if font.data[:4] == b"OTTO" else "truetype"
            path = f"Fonts/{hashlib.sha256(font.data).hexdigest()}.{'otf' if kind == 'opentype' else 'ttf'}"
            parts[path], listed[path] = font.data, _FONT_MEDIA[kind]
            uri = etree.SubElement(
                source, qname("svg:font-face-uri"), {qname("xlink:href"): path, qname("xlink:type"): "simple"}
            )
            etree.SubElement(uri, qname("svg:font-face-format"), {qname("svg:string"): kind})
        faces.append(face)
    declarations = styles.root.find(qname("office:font-face-decls"))
    if declarations is not None:
        styles.insert_into(declarations, *faces)
    else:  # the declarations come first in office:document-styles
        declarations = etree.Element(qname("office:font-face-decls"), nsmap={"office": NS["office"]})
        declarations.extend(faces)
        styles.insert_into(styles.root, declarations, at_start=True)
    parts["styles.xml"] = styles.result()
    update_manifest(parts, add=listed)
    return write_parts(parts)


class OdfFonts:
    """The fonts of an OpenDocument format of ``claudia_office_io.FormatTemplate``: the file carries the fonts it is
    given and says which it carries, the same for odt, ods and odp (E3.17). Put before the template among the bases."""

    def _embed(self, data: bytes, fonts: tuple[EmbeddedFont, ...]) -> bytes:
        return with_odf_fonts(data, fonts)

    def fonts_in(self, data: bytes) -> tuple[EmbeddedFont, ...]:
        """The fonts the OpenDocument file ``data`` carries, as it names them (E3.13 slice j)."""
        return odf_fonts(data)
