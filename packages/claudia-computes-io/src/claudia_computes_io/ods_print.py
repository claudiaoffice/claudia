"""How a sheet is printed, in an ods file (D1004, CODE-176): the page style its table names (a table style's
``style:master-page-name``, whose page layout says the orientation, the scale, the page order and whether the grid and
the headers are printed) and the ``table:table-header-rows`` and ``table:table-header-columns`` around the lines it
repeats on every page. What of a setup a file holds is said in :mod:`._sheet_print`.

Fit to width is one page across and as many down as it takes (``style:scale-to-X="1" style:scale-to-Y="0"``), fit
to page one page each way; LibreOffice wrote these under its own prefix before ODF 1.3 named them, and both are read.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field

from lxml import etree

from claudia_computes import SheetPrintSetup
from claudia_computes.printing import DEFAULT_SHEET_PRINT, MAX_PERCENT, MIN_PERCENT
from claudia_core import PageSetup
from claudia_odf_io import NS

from ._sheet_print import held_of, read_setup

_LOEXT = "urn:org:documentfoundation:names:experimental:office:xmlns:loext:1.0"
#: ODF's names of the page orders: top to bottom (down, then across) or left to right.
_ORDERS = {"down-then-across": "ttb", "across-then-down": "ltr"}
_PT_PER_MPT = 1000
#: What a page prints besides the grid and the headers, as LibreOffice does unless told otherwise.
_ALWAYS_PRINTED = ("charts", "drawings", "objects", "zero-values")


def _q(prefix: str, local: str) -> str:
    return f"{{{NS[prefix]}}}{local}"


def _el(prefix: str, local: str, attributes: Mapping[str, str] | None = None) -> etree._Element:
    element = etree.Element(_q(prefix, local))
    for name, value in (attributes or {}).items():
        space, _, own = name.partition(":")
        element.set(_q(space, own), value)
    return element


@dataclass
class PrintStyles:
    """The styles a new file needs for the sheets that are set up to print otherwise than nobody set them up: the
    ``style:page-layout`` of each (for the automatic styles of ``styles.xml``), its ``style:master-page`` (for the
    master styles) and the table style that names it (for the automatic styles of ``content.xml``)."""

    page: PageSetup
    layouts: list[etree._Element] = field(default_factory=list)
    masters: list[etree._Element] = field(default_factory=list)
    tables: list[etree._Element] = field(default_factory=list)

    def table(self, table: etree._Element, setup: SheetPrintSetup) -> None:
        """Give the new ``table:table`` ``table`` what a file holds of ``setup``: the page style it names and the lines
        it repeats on every page. A sheet nobody set up is left as it is."""
        setup = held_of(setup)
        if setup == DEFAULT_SHEET_PRINT:
            return
        number = len(self.tables) + 1
        layout, master, style = f"Mpm_print{number}", f"Print{number}", f"ta_print{number}"
        made = _el("style", "page-layout", {"style:name": layout})
        made.append(_el("style", "page-layout-properties", self._properties(setup)))
        self.layouts.append(made)
        self.masters.append(_el("style", "master-page", {"style:name": master, "style:page-layout-name": layout}))
        named = _el("style", "style", {"style:name": style, "style:family": "table", "style:master-page-name": master})
        named.append(_el("style", "table-properties", {"table:display": "true"}))
        self.tables.append(named)
        table.set(_q("table", "style-name"), style)
        if setup.repeat_cols is not None:
            _wrap(table, "table-column", "table-header-columns", setup.repeat_cols)
        if setup.repeat_rows is not None:
            _wrap(table, "table-row", "table-header-rows", setup.repeat_rows)

    def _properties(self, setup: SheetPrintSetup) -> dict[str, str]:
        short, long = self.page.width / _PT_PER_MPT, self.page.height / _PT_PER_MPT
        width, height = (long, short) if setup.orientation == "landscape" else (short, long)
        said = {
            "fo:page-width": f"{width:g}pt",
            "fo:page-height": f"{height:g}pt",
            "style:print-orientation": setup.orientation,
            "style:print-page-order": _ORDERS[setup.order],
            "style:print": " ".join(
                [*(["grid"] if setup.gridlines else []), *(["headers"] if setup.headings else []), *_ALWAYS_PRINTED]
            ),
        }
        if setup.scale == "percent":
            said["style:scale-to"] = f"{setup.percent}%"
        else:
            said["style:scale-to-X"] = "1"
            said["style:scale-to-Y"] = "0" if setup.scale == "fit-width" else "1"
        return said


def _wrap(table: etree._Element, line: str, header: str, lines: tuple[int, int]) -> None:
    """Put the ``line`` elements (``table-row`` or ``table-column``) of ``table`` from ``lines[0]`` to ``lines[1]``
    (counted from 0) into a ``header`` element in their place, cutting a repeated run where they start and end; a line
    the table does not have yet is added empty."""
    repeated = _q("table", f"number-{'rows' if line == 'table-row' else 'columns'}-repeated")
    first, last = lines
    _cut(table, line, repeated, first)
    _cut(table, line, repeated, last + 1)
    wrapper = _el("table", header)
    found = list(_lines(table, line, repeated))
    for at, element in found:
        if first <= at <= last:
            if not len(wrapper):
                element.addprevious(wrapper)
            wrapper.append(element)
    while _count(wrapper, repeated) < last - first + 1:
        wrapper.append(_el("table", line))
        if line == "table-row":
            wrapper[-1].append(_el("table", "table-cell"))
    if wrapper.getparent() is None:  # (the lines are past those the table has: they come after them)
        found[-1][1].addnext(wrapper)


def _lines(table: etree._Element, line: str, repeated: str) -> Iterator[tuple[int, etree._Element]]:
    """Each ``line`` element of ``table`` with the place of its first line."""
    at = 0
    for element in table.iter(_q("table", line)):
        yield at, element
        at += int(element.get(repeated) or 1)


def _count(element: etree._Element, repeated: str) -> int:
    return sum(int(each.get(repeated) or 1) for each in element)


def _cut(table: etree._Element, line: str, repeated: str, at: int) -> None:
    """Make a line start at ``at``: a repeated run across it becomes two."""
    for start, element in list(_lines(table, line, repeated)):
        count = int(element.get(repeated) or 1)
        if start < at < start + count:
            later = etree.fromstring(etree.tostring(element))
            _repeat(element, repeated, at - start)
            _repeat(later, repeated, start + count - at)
            element.addnext(later)
            return


def _repeat(element: etree._Element, repeated: str, count: int) -> None:
    if count > 1:
        element.set(repeated, str(count))
    elif repeated in element.attrib:
        del element.attrib[repeated]


# -- reading -------------------------------------------------------------------------------------------------------
def read_print(table: etree._Element, content: etree._Element, styles: etree._Element | None) -> SheetPrintSetup | None:
    """How the file prints the ``table:table`` ``table`` (of ``content``, with the file's ``styles``), or ``None`` when
    it says nothing beyond the defaults."""
    said: dict[str, object] = {}
    properties = _layout_of(table, content, styles)
    if properties is not None:
        said.update(_layout(properties))
    said.update(_header_lines(table))
    return read_setup(said)


def _layout_of(table: etree._Element, content: etree._Element, styles: etree._Element | None) -> etree._Element | None:
    """The ``style:page-layout-properties`` of the page style ``table`` is printed with, if the file says one."""
    style = _named(content, "office:automatic-styles/style:style", table.get(_q("table", "style-name")))
    master = style.get(_q("style", "master-page-name")) if style is not None else None
    if master is None or styles is None:
        return None
    page = _named(styles, "office:master-styles/style:master-page", master)
    layout = page.get(_q("style", "page-layout-name")) if page is not None else None
    found = _named(styles, "office:automatic-styles/style:page-layout", layout)
    return found.find("style:page-layout-properties", NS) if found is not None else None


def _named(root: etree._Element, path: str, name: str | None) -> etree._Element | None:
    """The element at ``path`` of ``root`` whose ``style:name`` is ``name``."""
    return next((each for each in root.iterfind(path, NS) if each.get(_q("style", "name")) == name), None)


def _layout(properties: etree._Element) -> dict[str, object]:
    said: dict[str, object] = {}
    if properties.get(_q("style", "print-orientation")) == "landscape":
        said["orientation"] = "landscape"
    if properties.get(_q("style", "print-page-order")) == "ltr":
        said["order"] = "across-then-down"
    printed = (properties.get(_q("style", "print")) or "").split()
    said["gridlines"], said["headings"] = "grid" in printed, "headers" in printed
    scale = (properties.get(_q("style", "scale-to")) or "").removesuffix("%")
    if scale.replace(".", "", 1).isdigit():
        said["percent"] = min(MAX_PERCENT, max(MIN_PERCENT, round(float(scale))))
    across = properties.get(_q("style", "scale-to-X")) or properties.get(f"{{{_LOEXT}}}scale-to-X")
    down = properties.get(_q("style", "scale-to-Y")) or properties.get(f"{{{_LOEXT}}}scale-to-Y")
    if across is not None or down is not None:
        said["scale"] = "fit-width" if down in (None, "0") else "fit-page"  # (no number of pages down: any)
        said.pop("percent", None)
    return said


def _header_lines(table: etree._Element) -> dict[str, object]:
    """The rows and columns the ``table:table-header-rows`` and ``-columns`` of ``table`` repeat, counted from 0."""
    said: dict[str, object] = {}
    for line, header, name in (
        ("table-row", "table-header-rows", "repeat_rows"),
        ("table-column", "table-header-columns", "repeat_cols"),
    ):
        repeated = _q("table", f"number-{'rows' if line == 'table-row' else 'columns'}-repeated")
        inside = [
            (at, at + int(element.get(repeated) or 1) - 1)
            for at, element in _lines(table, line, repeated)
            if _parent_tag(element) == _q("table", header)
        ]
        if inside:
            said[name] = (inside[0][0], inside[-1][1])
    return said


def _parent_tag(element: etree._Element) -> str | None:
    parent = element.getparent()
    return None if parent is None else parent.tag
