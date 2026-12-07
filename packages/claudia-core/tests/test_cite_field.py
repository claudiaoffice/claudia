"""Citations as fields (E9.16, D2186): the ids of the entries cited and how the citation stands in its sentence; what
it reads as is the model's to say."""

import pytest

from claudia_core import (
    FIELD_CHAR,
    CiteField,
    ListBook,
    Paragraph,
    Placed,
    RefField,
    SchemeBook,
    SetField,
    Shown,
    StyleBook,
    TextStructure,
    field_from_data,
)


def test_a_citation_is_plain_data():
    cite = CiteField(("e1", "e2"), "text")
    assert cite.to_data() == {"kind": "cite", "entries": ["e1", "e2"], "mode": "text"}
    assert field_from_data(cite.to_data()) == cite
    assert field_from_data({"kind": "cite", "entries": ["e1"]}) == CiteField(("e1",))


@pytest.mark.parametrize(
    "data",
    [
        {"kind": "cite", "entries": []},
        {"kind": "cite", "entries": [""]},
        {"kind": "cite", "entries": [3]},
        {"kind": "cite", "entries": ["e1", "e1"]},
        {"kind": "cite", "entries": ["e1"], "mode": "footnote"},
    ],
)
def test_a_citation_that_makes_no_sense_is_refused(data):
    with pytest.raises(ValueError):
        field_from_data(data)


class _Host:
    """One paragraph, with a citation and a reference to itself in it."""

    styles = StyleBook([])
    lists = ListBook()
    schemes = SchemeBook()
    structure_version = (0,)

    def __init__(self, paragraph):
        self.paragraph = paragraph

    def reading_order(self):
        yield Placed(self.paragraph, "s1", True, None)


def _host():
    return _Host(
        Paragraph("b1", "body", f"see {FIELD_CHAR}{FIELD_CHAR}", fields=(CiteField(("e1",)), RefField("b1", "text")))
    )


def test_a_model_that_does_not_work_out_citations_shows_them_as_broken_and_references_as_ever():
    assert TextStructure(_host()).shown()["b1"] == (Shown("", "broken"), Shown("see "))


def test_a_citation_reads_as_the_model_s_resolver_says_made_once_for_every_reading():
    host = _host()
    made = []

    def resolver():
        made.append(1)
        return lambda field: Shown(f"({len(field.entries)})")

    host.field_resolver = resolver
    structure = TextStructure(host)
    made.clear()
    assert structure.shown()["b1"][0] == Shown("(1)")
    assert made == [1]


def test_changing_a_citation_is_a_step_of_its_own_kind():
    change = SetField("b1", 0, CiteField(("e1", "e2")))
    assert change.label == "Change a citation"
    assert change.summary == "Changed a citation"
