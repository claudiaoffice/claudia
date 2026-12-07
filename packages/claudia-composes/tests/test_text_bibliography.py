"""The bibliography of a text (E9.15 slice 1, D2183, D2184): entries added as BibTeX, one citation key once."""

import pytest

from claudia_composes import (
    AddBibliographyEntry,
    BibliographyChanged,
    RemoveBibliographyEntry,
    RenameBibliographyEntry,
    TextModel,
)
from claudia_core import CiteField, CommandLog, Document, Redacted, Refusal

VICTOR = """@misc{victor2019accelerating,
  title  = {Accelerating the Low Carbon Transition},
  year   = {2019},
  author = {Victor, David G. and Geels, Frank W. and Sharpe, Simon}
}"""
MEADOWS = '@article{meadows1999leverage, author = "Meadows, Donella", title = {Leverage Points}, year = 1999}'


def keys(doc):
    return [kept.entry.key for kept in doc.model.bibliography]


def reopened(doc):
    return Document.open(TextModel, CommandLog.from_data(doc.log.to_data(), TextModel.registry))


def test_a_new_text_has_an_empty_bibliography(doc):
    assert keys(doc) == []
    assert "bibliography" not in doc.model.serialize()  # a text without one writes what it wrote before


def test_an_entry_is_added_after_the_others(doc):
    doc.execute(AddBibliographyEntry("e1", VICTOR), author="ann")
    doc.execute(AddBibliographyEntry("e2", MEADOWS), author="ann")
    assert keys(doc) == ["victor2019accelerating", "meadows1999leverage"]


@pytest.mark.must_not_break("E9.15")
def test_an_added_entry_keeps_its_bibtex_text_unchanged_through_undo_redo_and_reopening(doc):
    """The key risk of E9.15: the document changes the BibTeX a person gave it (a field, a brace, a space lost)."""
    text = "\n" + VICTOR.replace("{2019}", '"2019" # {}') + "\n"
    doc.execute(AddBibliographyEntry("e1", text), author="ann")
    assert doc.model.bibliography.get("e1").entry.text == text
    doc.undo("ann")
    doc.redo("ann")
    assert [kept.entry.text for kept in doc.model.bibliography] == [text]
    assert [kept.entry.text for kept in reopened(doc).model.bibliography] == [text]
    assert [kept.entry.text for kept in TextModel.restore(doc.model.serialize()).bibliography] == [text]


def test_undo_takes_the_entry_away_and_redo_brings_it_back_in_its_place(doc):
    doc.execute(AddBibliographyEntry("e1", VICTOR), author="ann")
    doc.execute(AddBibliographyEntry("e2", MEADOWS), author="bob")
    doc.undo("ann")
    assert keys(doc) == ["meadows1999leverage"]
    doc.redo("ann")
    assert keys(doc) == ["victor2019accelerating", "meadows1999leverage"]


def test_adding_is_one_step_in_the_history_that_names_the_key(doc):
    applied = doc.execute(AddBibliographyEntry("e1", VICTOR), author="ann")
    assert applied.command.label == "Add a bibliography entry"
    assert applied.command.summary == "added victor2019accelerating to the bibliography"


@pytest.mark.parametrize("clash", ["victor2019accelerating", "Victor2019Accelerating"])
def test_a_citation_key_the_bibliography_has_is_refused_whatever_its_case(doc, clash):
    doc.execute(AddBibliographyEntry("e1", VICTOR), author="ann")
    with pytest.raises(Refusal, match="already") as refused:
        doc.execute(AddBibliographyEntry("e2", f"@misc{{{clash}, title = {{Another}}}}"), author="bob")
    assert refused.value.params == {"key": "victor2019accelerating"}
    assert keys(doc) == ["victor2019accelerating"]


def test_what_is_not_an_entry_is_refused_and_changes_nothing(doc):
    with pytest.raises(Refusal):
        doc.execute(AddBibliographyEntry("e1", "not bibtex"), author="ann")
    assert keys(doc) == []


def test_the_clients_are_told_the_whole_bibliography(doc):
    told: list = []
    doc.subscribe(lambda event: told.append(event) if isinstance(event, BibliographyChanged) else None)
    doc.execute(AddBibliographyEntry("e1", VICTOR), author="ann")
    [event] = told
    data = event.to_data()
    assert data["type"] == "bibliography"
    assert [(entry["id"], entry["key"]) for entry in data["entries"]] == [("e1", "victor2019accelerating")]
    assert data["entries"][0]["name"] == "Victor et al. 2019"
    assert data["entries"][0]["named"] is False
    assert data["entries"][0]["authors"] == ["Victor", "Geels", "Sharpe"]


def test_removing_an_entry_the_bibliography_does_not_have_is_refused(doc):
    with pytest.raises(ValueError):
        doc.execute(RemoveBibliographyEntry("e9"), author="ann")


def test_the_commands_are_plain_data():
    for command in (
        AddBibliographyEntry("e1", VICTOR, 2, "Victor"),
        RemoveBibliographyEntry("e1"),
        RenameBibliographyEntry("e1", "Low carbon"),
    ):
        assert type(command).from_data(command.to_data(), TextModel.registry) == command


def test_a_redacted_entry_keeps_none_of_its_text():
    redacted = AddBibliographyEntry("e1", VICTOR).redacted()
    assert isinstance(redacted, Redacted)
    assert "Victor" not in repr(redacted.to_data())


def test_an_id_is_given_once(doc):
    doc.execute(AddBibliographyEntry("e1", VICTOR), author="ann")
    with pytest.raises(ValueError):
        doc.execute(AddBibliographyEntry("e1", MEADOWS), author="ann")


# ----------------------------------------------------------------------------- names (D2185)
def names(doc):
    return [kept.name for kept in doc.model.bibliography.named()]


def entry(key, authors, year, title="A Title"):
    return f"@misc{{{key}, author = {{{authors}}}, year = {{{year}}}, title = {{{title}}}}}"


@pytest.mark.parametrize(
    ("authors", "year", "name"),
    [
        ("Meadows, Donella", "1999", "Meadows 1999"),
        ("Meadows, Donella and Randers, Jørgen", "1999", "Meadows & Randers 1999"),
        ("Victor, D. and Geels, F. and Sharpe, S.", "2019", "Victor et al. 2019"),
        ("Gödel, Kurt and others", "1931", "Gödel et al. 1931"),
        ("{IPCC}", "", "IPCC"),
    ],
)
def test_an_entry_is_called_by_its_authors_and_year(doc, authors, year, name):
    doc.execute(AddBibliographyEntry("e1", entry("k", authors, year)), author="ann")
    assert names(doc) == [name]


def test_without_authors_an_entry_is_called_by_the_start_of_its_title_and_without_either_by_its_key(doc):
    doc.execute(
        AddBibliographyEntry(
            "e1", "@misc{a, title = {Climate Change 2022: Impacts, Adaptation and Vulnerability and more}, year = 2022}"
        ),
        author="ann",
    )
    doc.execute(AddBibliographyEntry("e2", "@misc{lonely}"), author="ann")
    assert names(doc) == ["Climate Change 2022: Impacts, Adaptation… 2022", "lonely"]


def test_entries_that_would_share_a_name_get_letters_after_the_year_in_the_order_of_their_titles(doc):
    doc.execute(AddBibliographyEntry("e1", entry("a", "Victor, D.", "2019", "Up and Down the Ladder")), author="ann")
    doc.execute(
        AddBibliographyEntry("e2", entry("b", "Victor, D.", "2019", "The Accelerating Transition")), author="ann"
    )
    assert names(doc) == ["Victor 2019b", "Victor 2019a"]  # "Accelerating …" before "Up and Down …"
    doc.undo("ann")
    assert names(doc) == ["Victor 2019"]


def test_a_name_and_a_citation_of_the_same_entry_get_the_same_letter(doc):
    doc.execute(AddBibliographyEntry("e1", entry("a", "Victor, D.", "2019", "Zebra")), author="ann")
    doc.execute(AddBibliographyEntry("e2", entry("b", "Victor, D.", "2019", "Aardvark")), author="ann")
    resolve = doc.model.field_resolver()
    assert [resolve(CiteField((each,))).text for each in ("e1", "e2")] == ["(Victor, 2019b)", "(Victor, 2019a)"]
    assert names(doc) == ["Victor 2019b", "Victor 2019a"]


def test_entries_without_a_year_that_would_share_a_name_are_numbered(doc):
    for n in (1, 2):
        doc.execute(AddBibliographyEntry(f"e{n}", entry(f"k{n}", "{IPCC}", "", "Same")), author="ann")
    assert names(doc) == ["IPCC", "IPCC (2)"]


def test_an_entry_is_renamed_in_one_step_and_an_empty_name_gives_it_back_the_worked_out_one(doc):
    doc.execute(AddBibliographyEntry("e1", VICTOR), author="ann")
    applied = doc.execute(RenameBibliographyEntry("e1", "  Low   carbon "), author="ann")
    assert applied.command.summary == "named a bibliography entry “Low carbon”"
    assert names(doc) == ["Low carbon"]
    assert doc.model.bibliography.get("e1").chosen == "Low carbon"
    doc.undo("ann")
    assert names(doc) == ["Victor et al. 2019"]
    doc.redo("ann")
    doc.execute(RenameBibliographyEntry("e1", ""), author="ann")
    assert names(doc) == ["Victor et al. 2019"]


def test_a_chosen_name_survives_reopening_and_the_undo_of_a_removal(doc):
    doc.execute(AddBibliographyEntry("e1", VICTOR), author="ann")
    doc.execute(RenameBibliographyEntry("e1", "Low carbon"), author="ann")
    assert names(reopened(doc)) == ["Low carbon"]
    doc.execute(RemoveBibliographyEntry("e1"), author="ann")
    doc.undo("ann")
    assert names(doc) == ["Low carbon"]


def test_a_name_another_entry_has_is_refused_whatever_its_case_and_a_worked_out_name_steps_aside(doc):
    doc.execute(AddBibliographyEntry("e1", VICTOR), author="ann")
    doc.execute(AddBibliographyEntry("e2", MEADOWS), author="ann")
    with pytest.raises(Refusal, match="already") as refused:
        doc.execute(RenameBibliographyEntry("e2", "VICTOR et al. 2019"), author="ann")
    assert refused.value.params == {"name": "Victor et al. 2019"}
    doc.execute(RenameBibliographyEntry("e2", "Smith 2000"), author="ann")
    doc.execute(AddBibliographyEntry("e3", entry("c", "Smith, Jane", "2000", "Gardens of the North")), author="ann")
    assert names(doc) == ["Victor et al. 2019", "Smith 2000", "Smith 2000a"]


def test_a_name_is_a_name_of_a_thing(doc):
    doc.execute(AddBibliographyEntry("e1", VICTOR), author="ann")
    for bad in ("x" * 61, "bell\x07"):
        with pytest.raises(Refusal):
            doc.execute(RenameBibliographyEntry("e1", bad), author="ann")
