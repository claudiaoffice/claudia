"""The bibliography of a text (E9.15 slice 1, D2183, D2184): entries added as BibTeX, one citation key once."""

import pytest

from claudia_composes import (
    AddBibliographyEntry,
    BibliographyChanged,
    RemoveBibliographyEntry,
    TextModel,
)
from claudia_core import CommandLog, Document, Redacted, Refusal

VICTOR = """@misc{victor2019accelerating,
  title  = {Accelerating the Low Carbon Transition},
  year   = {2019},
  author = {Victor, David G. and Geels, Frank W. and Sharpe, Simon}
}"""
MEADOWS = '@article{meadows1999leverage, author = "Meadows, Donella", title = {Leverage Points}, year = 1999}'


def keys(doc):
    return [entry.key for entry in doc.model.bibliography]


def reopened(doc):
    return Document.open(TextModel, CommandLog.from_data(doc.log.to_data(), TextModel.registry))


def test_a_new_text_has_an_empty_bibliography(doc):
    assert keys(doc) == []
    assert "bibliography" not in doc.model.serialize()  # a text without one writes what it wrote before


def test_an_entry_is_added_after_the_others(doc):
    doc.execute(AddBibliographyEntry(VICTOR), author="ann")
    doc.execute(AddBibliographyEntry(MEADOWS), author="ann")
    assert keys(doc) == ["victor2019accelerating", "meadows1999leverage"]


@pytest.mark.must_not_break("E9.15")
def test_an_added_entry_keeps_its_bibtex_text_unchanged_through_undo_redo_and_reopening(doc):
    """The key risk of E9.15: the document changes the BibTeX a person gave it (a field, a brace, a space lost)."""
    text = "\n" + VICTOR.replace("{2019}", '"2019" # {}') + "\n"
    doc.execute(AddBibliographyEntry(text), author="ann")
    assert doc.model.bibliography.get("victor2019accelerating").text == text
    doc.undo("ann")
    doc.redo("ann")
    assert [entry.text for entry in doc.model.bibliography] == [text]
    assert [entry.text for entry in reopened(doc).model.bibliography] == [text]
    assert [entry.text for entry in TextModel.restore(doc.model.serialize()).bibliography] == [text]


def test_undo_takes_the_entry_away_and_redo_brings_it_back_in_its_place(doc):
    doc.execute(AddBibliographyEntry(VICTOR), author="ann")
    doc.execute(AddBibliographyEntry(MEADOWS), author="bob")
    doc.undo("ann")
    assert keys(doc) == ["meadows1999leverage"]
    doc.redo("ann")
    assert keys(doc) == ["victor2019accelerating", "meadows1999leverage"]


def test_adding_is_one_step_in_the_history_that_names_the_key(doc):
    applied = doc.execute(AddBibliographyEntry(VICTOR), author="ann")
    assert applied.command.label == "Add a bibliography entry"
    assert applied.command.summary == "added victor2019accelerating to the bibliography"


@pytest.mark.parametrize("clash", ["victor2019accelerating", "Victor2019Accelerating"])
def test_a_citation_key_the_bibliography_has_is_refused_whatever_its_case(doc, clash):
    doc.execute(AddBibliographyEntry(VICTOR), author="ann")
    with pytest.raises(Refusal, match="already") as refused:
        doc.execute(AddBibliographyEntry(f"@misc{{{clash}, title = {{Another}}}}"), author="bob")
    assert refused.value.params == {"key": "victor2019accelerating"}
    assert keys(doc) == ["victor2019accelerating"]


def test_what_is_not_an_entry_is_refused_and_changes_nothing(doc):
    with pytest.raises(Refusal):
        doc.execute(AddBibliographyEntry("not bibtex"), author="ann")
    assert keys(doc) == []


def test_the_clients_are_told_the_whole_bibliography(doc):
    told: list = []
    doc.subscribe(lambda event: told.append(event) if isinstance(event, BibliographyChanged) else None)
    doc.execute(AddBibliographyEntry(VICTOR), author="ann")
    [event] = told
    data = event.to_data()
    assert data["type"] == "bibliography"
    assert [entry["key"] for entry in data["entries"]] == ["victor2019accelerating"]
    assert data["entries"][0]["authors"] == ["Victor", "Geels", "Sharpe"]


def test_removing_an_entry_the_bibliography_does_not_have_is_refused(doc):
    with pytest.raises(ValueError):
        doc.execute(RemoveBibliographyEntry("nobody"), author="ann")


def test_the_commands_are_plain_data():
    for command in (AddBibliographyEntry(VICTOR, 2), RemoveBibliographyEntry("k")):
        assert type(command).from_data(command.to_data(), TextModel.registry) == command


def test_a_redacted_entry_keeps_none_of_its_text():
    redacted = AddBibliographyEntry(VICTOR).redacted()
    assert isinstance(redacted, Redacted)
    assert "Victor" not in repr(redacted.to_data())
