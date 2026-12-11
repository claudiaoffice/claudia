"""``read_print_setup`` and ``write_print_setup`` on the pptx files other programs write: no ``presProps``, no notes
size, a size that is no number, a paper of nobody's, and a ``presProps`` that defines entities (SEC-15)."""

from __future__ import annotations

from io import BytesIO

import pytest
from claudia_creates_io.pptx_setup import _P, _props, _q, part_names, read_print_setup, write_print_setup
from lxml import etree
from pptx import Presentation

from claudia_core import PageSetup
from claudia_creates import PrintSetup

HANDOUTS = PrintSetup("handouts-4", PageSetup.preset("a4", orientation="portrait"))


def a_presentation():
    buffer = BytesIO()
    Presentation().save(buffer)
    return Presentation(BytesIO(buffer.getvalue()))


def without_props(prs):
    rel = next(rel for rel in prs.part.rels.values() if rel.reltype.endswith("/presProps"))
    prs.part.drop_rel(rel.rId)
    return prs


def notes_size(prs):
    return prs.part._element.find(_q(_P, "notesSz"))


def test_a_file_without_presentation_properties_is_not_written_and_reads_as_new():
    prs = without_props(a_presentation())
    assert _props(prs) is None
    assert write_print_setup(prs, HANDOUTS) is False
    assert read_print_setup(prs) == PrintSetup()
    assert part_names(prs) == {"ppt/presentation.xml"}


def test_a_file_without_a_notes_size_is_not_written():
    prs = a_presentation()
    notes = notes_size(prs)
    notes.getparent().remove(notes)
    assert write_print_setup(prs, HANDOUTS) is False


def test_print_properties_are_put_before_the_show_properties_powerpoint_reads_after_them():
    prs = a_presentation()
    assert write_print_setup(prs, HANDOUTS)
    root = etree.fromstring(_props(prs).blob)
    names = [etree.QName(child).localname for child in root]
    assert "prnPr" in names
    if "showPr" in names:
        assert names.index("prnPr") < names.index("showPr")
    assert read_print_setup(prs).layout == "handouts-4"


def test_a_notes_size_that_is_no_number_keeps_the_layout_and_the_paper_of_a_new_presentation():
    prs = a_presentation()
    write_print_setup(prs, HANDOUTS)
    notes_size(prs).set("cx", "wide")
    assert read_print_setup(prs) == PrintSetup("handouts-4", PrintSetup().page)


def test_a_paper_of_nobodys_size_is_a_custom_page():
    prs = a_presentation()
    write_print_setup(prs, HANDOUTS)
    notes_size(prs).set("cx", "5000000")
    notes_size(prs).set("cy", "7000000")
    page = read_print_setup(prs).page
    assert (page.paper, page.orientation) == ("custom", "portrait")


def test_an_entity_in_the_presentation_properties_cannot_read_a_file_or_grow():
    """A file anybody wrote: the reader takes it with ``parse_xml``, so an entity names no file on the server's disk
    and a billion laughs is refused instead of filling the memory."""
    prs = a_presentation()
    props = _props(prs)
    head = b'<p:presentationPr xmlns:p="' + _P.encode() + b'"><p:prnPr prnWhat="&x;"/></p:presentationPr>'
    props._blob = b'<!DOCTYPE p:presentationPr [<!ENTITY x SYSTEM "file:///etc/hostname">]>' + head
    with pytest.raises(etree.XMLSyntaxError):
        read_print_setup(prs)
    laughs = "".join(f'<!ENTITY x{n} "{f"&x{n - 1};" * 10}">' for n in range(1, 8))
    props._blob = (
        b'<!DOCTYPE p:presentationPr [<!ENTITY x0 "lol">' + laughs.encode() + b"]>" + head.replace(b"&x;", b"&x7;")
    )
    with pytest.raises(etree.XMLSyntaxError):
        read_print_setup(prs)
