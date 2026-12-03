"""Editing one XML part by splicing bytes into the original (D401).

An OpenDocument file keeps every paragraph, every sheet and every slide of a document in one ``content.xml``, so
the whole-part restore that keeps an untouched xlsx sheet or pptx slide byte for byte (D219, D220) has nothing to
work with. Parsing the part and writing the tree back is no answer either: a tree library's serialisation changes
bytes nobody edited (``&apos;`` becomes ``'``, the quotes of the XML declaration change), and a person who opens
the file again in the program it came from should find nothing changed that they did not change.

So an :class:`XmlPart` parses the part only to *find* things. Every element has a byte span in the original, edits
are recorded against elements (replace, remove, insert next to, insert into), and :meth:`XmlPart.result` splices
the new markup into the original bytes. Without edits the result is the original, identical; with edits, all
bytes outside the edited elements are.

The spans come from expat, which reports the byte offset of every start and end tag; they pair up with lxml's
elements by document order. The parsed tree is for reading: edit by recording, never by changing it, or the spans
no longer describe it. To change an element, build a changed copy and :meth:`~XmlPart.replace` the original.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass
from xml.parsers import expat

from lxml import etree

from .names import NS

_NAME = re.compile(rb"<([^\s/>]+)")
_ATTRIBUTE = re.compile(rb"""\s+([^\s=/>]+)\s*=\s*("[^"]*"|'[^']*')""")


class OdfError(Exception):
    """A file that is not the OpenDocument this layer can work with, or an edit that cannot be made. The message is
    a sentence for the person who has to decide what to do with the file."""


@dataclass(frozen=True)
class Span:
    """Where an element is in the bytes of its part: ``start``..``end`` is all of it, the start tag ends at
    ``open_end``, the end tag starts at ``close`` (``-1`` for an element written as one empty tag, ``<a/>``)."""

    start: int
    end: int
    open_end: int
    close: int


def _tag_end(raw: bytes, start: int) -> int:
    """The offset just after the ``>`` that closes the tag starting at ``start``; a ``>`` inside a quoted
    attribute value does not count."""
    quote = 0
    for position in range(start, len(raw)):
        byte = raw[position]
        if quote:
            if byte == quote:
                quote = 0
        elif byte in b"\"'":
            quote = byte
        elif byte == 0x3E:  # ">"
            return position + 1
    raise OdfError("the file ends inside a tag")  # pragma: no cover - expat has parsed it, so it cannot


def _spans(raw: bytes) -> list[Span]:
    """The span of every element of ``raw``, in document order."""
    found: list[list[int]] = []
    open_ones: list[int] = []
    parser = expat.ParserCreate()

    def start(_name: str, _attributes: Mapping[str, str]) -> None:
        at = parser.CurrentByteIndex
        found.append([at, -1, _tag_end(raw, at), -1])
        open_ones.append(len(found) - 1)

    def end(_name: str) -> None:
        item = found[open_ones.pop()]
        if raw[item[2] - 2 : item[2]] == b"/>":  # an empty element is one tag, and has no end tag to find
            item[1] = item[2]
        else:
            at = parser.CurrentByteIndex
            item[3] = at
            item[1] = raw.index(b">", at) + 1

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.Parse(raw, True)
    return [Span(*item) for item in found]


class XmlPart:
    """One XML part of a package, to be edited by splicing. See the module description."""

    def __init__(self, data: bytes):
        self.raw = data
        try:
            self.root: etree._Element = etree.fromstring(
                data, etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, huge_tree=False)
            )
        except etree.XMLSyntaxError as problem:
            raise OdfError(f"this part of the file is not well-formed XML: {problem}") from problem
        info = self.root.getroottree().docinfo
        if (info.encoding or "UTF-8").upper().replace("-", "") != "UTF8":
            raise OdfError(f"this part of the file is not in UTF-8 but in {info.encoding}")
        if info.internalDTD is not None or info.externalDTD is not None:
            raise OdfError("this part of the file has a document type declaration, which OpenDocument does not use")
        self._elements: list[etree._Element] = list(self.root.iter(etree.Element))
        self._spans = _spans(data)
        if len(self._spans) != len(self._elements):  # pragma: no cover - the two parsers disagree: a bug here
            raise OdfError("the part could not be mapped to bytes")
        self._index = {element: number for number, element in enumerate(self._elements)}
        self._edits: list[tuple[int, int, int, Callable[[], bytes] | bytes]] = []  # start, end, order made, new bytes
        self._declared: dict[str, str] = {p: uri for p, uri in self.root.nsmap.items() if p is not None}

    # -- reading -----------------------------------------------------------------
    def elements(self) -> list[etree._Element]:
        """Every element of the part, in document order."""
        return list(self._elements)

    def span(self, element: etree._Element) -> tuple[int, int]:
        """Where ``element`` is in the original bytes: ``(start, end)``, end excluded."""
        found = self._span(element)
        return found.start, found.end

    def tags(self, element: etree._Element) -> tuple[bytes, bytes]:
        """The start tag and the end tag of ``element`` as the original writes them, to wrap other markup in (an
        element written as one empty tag has none: ``OdfError``)."""
        found = self._span(element)
        if found.close < 0:
            raise OdfError("an element written as one empty tag holds nothing to wrap")
        return self.raw[found.start : found.open_end], self.raw[found.close : found.end]

    def _span(self, element: etree._Element) -> Span:
        try:
            return self._spans[self._index[element]]
        except KeyError:
            raise OdfError("that is not an element of this part") from None

    # -- new markup ----------------------------------------------------------------
    def make(self, tag: str, attrib: Mapping[str, str] | None = None, text: str | None = None) -> etree._Element:
        """A new element ``tag`` (``"text:p"``) with attributes (names with prefixes too) and text, for use in an
        edit. A prefix the part declares is the part's; any other must be one this layer knows (``NS``), and is
        declared on the new element."""
        attrib = attrib or {}
        prefixes = {tag.partition(":")[0]} | {name.partition(":")[0] for name in attrib if ":" in name}
        nsmap = {prefix: self._declared.get(prefix) or NS[prefix] for prefix in sorted(prefixes)}
        element = etree.Element(qname_in(tag, nsmap), nsmap=nsmap)
        for name, value in attrib.items():
            element.set(qname_in(name, nsmap) if ":" in name else name, value)
        element.text = text
        return element

    def markup(self, new: etree._Element | bytes) -> bytes:
        """``new`` as the bytes an edit puts into this part: an element without the namespaces the part declares at its
        root (they need not be said again); bytes as they are."""
        if isinstance(new, bytes):
            return new
        data = etree.tostring(new, encoding="utf-8", with_tail=False)
        head_end = _tag_end(data, 0)
        head = data[:head_end]
        for prefix, uri in self._declared.items():  # what the part declares at its root need not be said again
            head = head.replace(f' xmlns:{prefix}="{uri}"'.encode(), b"")
        return head + data[head_end:]

    # -- editing ---------------------------------------------------------------------
    def _edit(self, start: int, end: int, new: Callable[[], bytes] | bytes) -> None:
        """Record an edit; markup given as an element is turned into bytes only in :meth:`result`, so what is done
        to the element until then (a later edit giving it an ``xml:id``) is in it."""
        self._edits.append((start, end, len(self._edits), new))

    def replace(self, element: etree._Element, new: etree._Element | bytes, *more: etree._Element | bytes) -> None:
        """Put ``new`` (an element made with :meth:`make` or copied and changed, or markup as bytes) in place of
        ``element``; with ``more``, those after it, as siblings in the order given (a run of repeated cells split
        in three is one replacement)."""
        span = self._span(element)
        self._edit(span.start, span.end, lambda: b"".join(self.markup(item) for item in (new, *more)))

    def remove(self, element: etree._Element) -> None:
        """Take ``element`` out, with what is inside it."""
        span = self._span(element)
        self._edit(span.start, span.end, b"")

    def insert_before(self, element: etree._Element, new: etree._Element | bytes) -> None:
        """Put ``new`` right before ``element``, as its sibling."""
        start = self._span(element).start
        self._edit(start, start, lambda: self.markup(new))

    def insert_after(self, element: etree._Element, new: etree._Element | bytes) -> None:
        """Put ``new`` right after ``element``, as its sibling. Several inserts at one place come out in the order
        they were made."""
        end = self._span(element).end
        self._edit(end, end, lambda: self.markup(new))

    def insert_into(self, parent: etree._Element, *new: etree._Element | bytes, at_start: bool = False) -> None:
        """Put ``new`` in ``parent`` as its last children (its first, with ``at_start``), in the order given. A
        parent written as one empty tag is opened for them -- so give everything that goes into one in one call: two
        calls would both rewrite that one tag."""
        span = self._span(parent)

        def data() -> bytes:
            return b"".join(self.markup(item) for item in new)

        if span.close < 0:
            tag = self.raw[span.start : span.end].rstrip(b">").rstrip(b"/").rstrip()
            name = _NAME.match(tag)
            assert name is not None  # expat has parsed this tag
            self._edit(span.start, span.end, lambda: tag + b">" + data() + b"</" + name.group(1) + b">")
        elif at_start:
            self._edit(span.open_end, span.open_end, data)
        else:
            self._edit(span.close, span.close, data)

    def set_attributes(self, element: etree._Element, values: Mapping[str, str], *, remove: Iterable[str] = ()) -> None:
        """Change (or add) attributes of ``element``, named with the prefixes this layer knows (``"svg:x"``), and
        touch nothing else: not the other attributes of the tag, not their order, spacing or quoting, not what is
        inside the element. The prefix written is the one the file binds to that namespace; the edit can be made
        together with edits inside the element. Moving a shape is this, and a person who opens the file in the
        program it came from finds nothing else changed. ``remove`` names attributes to take off (with the space
        before each); one the tag does not have is nothing to take off. Do not name one attribute in both."""
        span = self._span(element)
        tag = self.raw[span.start : span.open_end]
        empty = tag.endswith(b"/>")
        body = tag[:-2] if empty else tag[:-1]
        name_end = _NAME.match(body)
        assert name_end is not None  # expat has parsed this tag
        found = {match.group(1): match for match in _ATTRIBUTE.finditer(body, name_end.end())}
        pending: list[bytes] = []
        replacements: list[tuple[int, int, bytes]] = []
        for name, value in values.items():
            qualified = self._written_name(element, name)
            existing = found.get(qualified)
            if existing is None:
                pending.append(b" " + qualified + b'="' + _attribute_text(value, b'"') + b'"')
                continue
            quote = existing.group(2)[:1]
            start, end = existing.span(2)
            replacements.append((start, end, quote + _attribute_text(value, quote) + quote))
        for name in remove:
            try:
                qualified = self._written_name(element, name)
            except OdfError:
                continue  # the file does not declare the namespace, so the tag cannot have the attribute
            if (existing := found.get(qualified)) is not None:
                replacements.append((existing.start(), existing.end(), b""))
        for start, end, text in sorted(replacements, reverse=True):
            body = body[:start] + text + body[end:]
        trailing = body[len(body.rstrip()) :]
        body = body.rstrip() + b"".join(pending) + trailing
        self._edit(span.start, span.open_end, body + (b"/>" if empty else b">"))

    @staticmethod
    def _written_name(element: etree._Element, prefixed: str) -> bytes:
        prefix, _, local = prefixed.partition(":")
        if prefix == "xml":  # always bound, to a namespace that no element declares
            return prefixed.encode()
        uri = NS[prefix]
        written = next((p for p, u in element.nsmap.items() if u == uri and p), None)
        if written is None:
            raise OdfError(f"the file does not declare the namespace {uri} where this attribute goes")
        return f"{written}:{local}".encode()

    # -- the result ------------------------------------------------------------------
    def result(self) -> bytes:
        """The part with every recorded edit made. ``OdfError`` if two edits overlap (one replaces an element,
        another reaches into it): nothing sensible can be made of that."""
        out = bytearray()
        position = 0
        for start, end, _order, data in sorted(self._edits, key=lambda edit: edit[:3]):
            if start < position:
                raise OdfError("two edits overlap: one reaches into an element that another replaces or removes")
            out += self.raw[position:start]
            out += data() if callable(data) else data
            position = end
        out += self.raw[position:]
        return bytes(out)

    def __iter__(self) -> Iterator[etree._Element]:
        return iter(self._elements)


def _attribute_text(value: str, quote: bytes) -> bytes:
    """``value`` as it is written between ``quote`` marks."""
    text = value.replace("&", "&amp;").replace("<", "&lt;")
    text = text.replace('"', "&quot;") if quote == b'"' else text.replace("'", "&apos;")
    return text.replace("\n", "&#10;").replace("\t", "&#9;").encode()


def qname_in(prefixed: str, nsmap: Mapping[str, str]) -> str:
    """``"p:name"`` as a Clark name, with the namespace ``nsmap`` gives the prefix."""
    prefix, _, name = prefixed.partition(":")
    return f"{{{nsmap[prefix]}}}{name}"
