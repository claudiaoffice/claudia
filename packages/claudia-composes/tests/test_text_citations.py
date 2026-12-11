"""Citations in a text (E9.16, D2186): a field that holds the ids of bibliography entries and reads as the text's
citation style says, so it follows the entries and never goes stale."""

import pytest

from claudia_composes import (
    CITATION_STYLES,
    DEFAULT_CITATION_STYLE,
    AddBibliographyEntry,
    Paragraph,
    RemoveBibliographyEntry,
    RenameBibliographyEntry,
    TextModel,
    citation_style,
)
from claudia_core import FIELD_CHAR, CiteField, Document, InsertText, MemoryStore, Shown


def entry(key, authors, year, title="A Title"):
    fields = [f"title = {{{title}}}"]
    if authors:
        fields.append(f"author = {{{authors}}}")
    if year:
        fields.append(f"year = {{{year}}}")
    return f"@misc{{{key}, {', '.join(fields)}}}"


@pytest.fixture
def text():
    d = Document(TextModel([Paragraph("b1", "body", "As shown ")]), store=MemoryStore())
    d.execute(
        AddBibliographyEntry("e1", entry("victor", "Victor, D. and Geels, F. and Sharpe, S.", "2019")), author="a"
    )
    d.execute(AddBibliographyEntry("e2", entry("meadows", "Meadows, Donella", "1999")), author="a")
    d.execute(AddBibliographyEntry("e3", entry("mr", "Meadows, D. and Randers, J.", "2004")), author="a")
    return d


def cite(text, *entries, mode="paren", at=9):
    text.execute(InsertText("b1", at, FIELD_CHAR, fields=(CiteField(tuple(entries), mode),)), author="ann")


def shown(text):
    return text.model.structure.shown()["b1"]


def test_a_citation_reads_as_authors_and_year_in_parentheses(text):
    cite(text, "e1")
    assert shown(text) == (Shown("(Victor et al., 2019)"),)


@pytest.mark.parametrize(
    ("entries", "mode", "words"),
    [
        (("e2",), "paren", "(Meadows, 1999)"),
        (("e3",), "paren", "(Meadows & Randers, 2004)"),
        (("e3",), "text", "Meadows and Randers (2004)"),
        (("e1",), "text", "Victor et al. (2019)"),
        (("e1", "e2"), "paren", "(Victor et al., 2019; Meadows, 1999)"),
        (("e1", "e2"), "text", "Victor et al. (2019); Meadows (1999)"),
    ],
)
def test_the_author_year_style(text, entries, mode, words):
    cite(text, *entries, mode=mode)
    assert shown(text) == (Shown(words),)


def test_without_authors_the_title_stands_for_them_and_without_a_year_n_d(text):
    text.execute(AddBibliographyEntry("e4", entry("ipcc", "", "", "Climate Change 2022: Impacts")), author="a")
    cite(text, "e4")
    assert shown(text) == (Shown("(Climate Change 2022: Impacts, n.d.)"),)


def test_works_the_style_cannot_tell_apart_get_letters_after_the_year_in_the_order_of_their_titles(text):
    text.execute(AddBibliographyEntry("e5", entry("m2", "Meadows, Donella", "1999", "Beyond the Limits")), author="a")
    cite(text, "e2", "e5")
    assert shown(text) == (Shown("(Meadows, 1999a; Meadows, 1999b)"),)  # "A Title" before "Beyond the Limits"


def test_a_citation_follows_its_entries_and_renaming_an_entry_changes_nothing(text):
    cite(text, "e2")
    text.execute(RenameBibliographyEntry("e2", "Leverage points"), author="ann")
    assert shown(text) == (Shown("(Meadows, 1999)"),)
    text.execute(AddBibliographyEntry("e5", entry("m2", "Meadows, Donella", "1999", "Beyond")), author="a")
    assert shown(text) == (Shown("(Meadows, 1999a)"),)


def test_a_citation_of_an_entry_that_is_gone_is_broken_until_undo_brings_it_back(text):
    cite(text, "e2")
    text.execute(RemoveBibliographyEntry("e2"), author="ann")
    assert shown(text)[0].state == "broken"
    text.undo("ann")
    assert shown(text) == (Shown("(Meadows, 1999)"),)


def test_the_style_is_a_setting_of_the_text_written_only_when_it_is_not_the_default(text):
    assert text.model.citation_style == DEFAULT_CITATION_STYLE == "author-year"
    assert "citation_style" not in text.model.serialize()
    assert citation_style("no such style") is CITATION_STYLES[DEFAULT_CITATION_STYLE]


def test_a_citation_survives_saving_and_reopening(text):
    cite(text, "e1", "e2", mode="text")
    reopened = TextModel.restore(text.model.serialize())
    assert reopened.paragraph("b1").fields == (CiteField(("e1", "e2"), "text"),)
    assert reopened.structure.shown()["b1"] == (Shown("Victor et al. (2019); Meadows (1999)"),)
