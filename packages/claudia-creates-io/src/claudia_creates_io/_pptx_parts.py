"""The parts of a kept pptx that an object added or removed reaches beyond its slide (CODE-166): the relationships of
the slide, the parts of new pictures, and the content types that name them.

python-pptx writes a package anew from the parts it loaded; the patch takes only the parts claudia changed from it
(:func:`claudia_opc_io.reconcile`). The content types are the file's own, with what a new part needs added, so that a
part python-pptx did not load keeps its type."""

from __future__ import annotations

from typing import Any

from lxml import etree

from claudia_opc_io import parse_xml

_RNS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
#: The name of a package's content types.
TYPES = "[Content_Types].xml"


def relationships_in(element: etree._Element) -> set[str]:
    """The relationships ``element`` and what it holds point at (a picture's ``r:embed``, a link's ``r:id``...)."""
    return {
        str(value)
        for each in element.iter()
        if isinstance(each.tag, str)
        for name, value in each.attrib.items()
        if str(name).startswith(f"{{{_RNS}}}")
    }


def drop_unused(part: Any, rids: set[str]) -> None:  # noqa: ANN401 (python-pptx's slide part)
    """Take out of the relationships of ``part`` (a slide's) those of ``rids`` its XML no longer points at."""
    used = relationships_in(part._element)  # noqa: SLF001 (python-pptx shows a part's XML only to itself)
    for rid in rids - used:
        if rid in part.rels:
            part.rels.pop(rid)


def package_parts(prs: Any) -> set[str]:  # noqa: ANN401 (python-pptx's presentation)
    """The names of the parts of ``prs``'s package, as zip members."""
    return {str(part.partname).lstrip("/") for part in prs.part.package.iter_parts()}


def rels_part_of(part: str) -> str:
    """The name of the part that holds the relationships of the part ``part`` (``ppt/slides/slide1.xml``)."""
    folder, _, name = part.rpartition("/")
    return f"{folder}/_rels/{name}.rels"


def with_new_types(original: bytes, written: bytes) -> bytes:
    """The content types of ``original`` (a package's ``[Content_Types].xml``) with what ``written`` (python-pptx's)
    says of an extension or a part ``original`` does not name."""
    kept, new = parse_xml(original), parse_xml(written)
    extensions = {each.get("Extension", "").casefold() for each in kept if _local(each) == "Default"}
    parts = {each.get("PartName", "").casefold() for each in kept if _local(each) == "Override"}
    added = False
    for each in list(new):
        if (_local(each) == "Default" and each.get("Extension", "").casefold() not in extensions) or (
            _local(each) == "Override" and each.get("PartName", "").casefold() not in parts
        ):
            kept.append(each)
            added = True
    return etree.tostring(kept, xml_declaration=True, encoding="UTF-8", standalone=True) if added else original


def _local(element: etree._Element) -> str:
    return etree.QName(element).localname if isinstance(element.tag, str) else ""
