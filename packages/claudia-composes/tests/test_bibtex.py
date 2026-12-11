"""Claudia's own reader of a BibTeX entry (E9.15, D2182): what it reads, what it keeps and what it refuses."""

import pytest

from claudia_composes import MAX_ENTRY_CHARS, BibEntry, read_entry
from claudia_core import Refusal

VICTOR = """@misc{victor2019accelerating,
  title  = {Accelerating the Low Carbon Transition},
  year   = {2019},
  author = {Victor, David G. and Geels, Frank W. and Sharpe, Simon}
}"""


def test_an_entry_has_its_type_key_and_fields():
    entry = read_entry(VICTOR)
    assert (entry.entry_type, entry.key) == ("misc", "victor2019accelerating")
    assert entry.field("title") == "Accelerating the Low Carbon Transition"
    assert entry.field("year") == "2019"
    assert entry.field("journal") is None


def test_the_text_is_kept_exactly_as_it_was_given():
    text = "  \n" + VICTOR.replace("\n", "\r\n") + "\n\n"
    assert read_entry(text).text == text


def test_types_and_field_names_are_found_whatever_their_case():
    entry = read_entry("@Article{k, TITLE = {T}}")
    assert entry.entry_type == "article"
    assert entry.field("title") == "T"


def test_the_key_keeps_its_case():
    assert read_entry("@book{Meadows1999, title={T}}").key == "Meadows1999"


@pytest.mark.parametrize(
    ("value", "decoded"),
    [
        ('"Quoted"', "Quoted"),
        ("1999", "1999"),
        ("{Nested {Braces} Here}", "Nested Braces Here"),
        ('"With {"} inside"', 'With " inside'),
        ('{A} # " and " # {B}', "A and B"),
        ('{G{\\"o}del}', "Gödel"),
        ('{G\\"odel}', "Gödel"),
        ("{\\'Etienne and \\c{c}a}", "Étienne and ça"),
        ("{Stra{\\ss}e}", "Straße"),
        ("{pages 10--20}", "pages 10–20"),
        ("{Mind---the gap}", "Mind—the gap"),
        ("{R\\&D and 50\\%}", "R&D and 50%"),
        ("{\\emph{Leverage} Points}", "Leverage Points"),
        ("{  Spread\n   over   lines }", "Spread over lines"),
        ("jan", "jan"),  # a macro of a .bib file's @string: its name, until strings are read (later)
    ],
)
def test_values_are_decoded_for_display(value, decoded):
    assert read_entry(f"@misc{{k, note = {value}}}").field("note") == decoded


def test_the_written_value_stays_available_undecoded():
    entry = read_entry('@misc{k, title = {G{\\"o}del}}')
    assert entry.written("title") == '{G{\\"o}del}'


def test_a_trailing_comma_and_round_brackets_are_bibtex_too():
    assert read_entry("@misc(k, title = {T},)").field("title") == "T"


def test_an_entry_without_fields_is_an_entry():
    assert read_entry("@misc{k}").key == "k"


@pytest.mark.parametrize(
    ("author", "names", "more"),
    [
        ("{Victor, David G. and Geels, Frank W. and Sharpe, Simon}", ("Victor", "Geels", "Sharpe"), False),
        ("{Donella H. Meadows}", ("Meadows",), False),
        ("{{IPCC}}", ("IPCC",), False),
        ("{{Barnes and Noble} and Smith, J.}", ("Barnes and Noble", "Smith"), False),
        ('{Kurt G{\\"o}del and others}', ("Gödel",), True),
    ],
)
def test_the_family_names_of_the_authors(author, names, more):
    entry = read_entry(f"@misc{{k, author = {author}}}")
    assert (entry.family_names(), entry.more_authors()) == (names, more)


def test_without_authors_the_editors_are_named():
    assert read_entry("@book{k, editor = {Smith, Jane}}").family_names() == ("Smith",)


def test_the_year_comes_from_a_biblatex_date_when_there_is_no_year():
    assert read_entry("@online{k, date = {2022-02-28}}").year() == "2022"
    assert read_entry("@online{k}").year() == ""


def test_what_the_clients_are_told_of_an_entry():
    assert read_entry(VICTOR).to_summary() == {
        "key": "victor2019accelerating",
        "type": "misc",
        "authors": ["Victor", "Geels", "Sharpe"],
        "more_authors": False,
        "year": "2019",
        "title": "Accelerating the Low Carbon Transition",
        "text": VICTOR,
    }


def test_an_entry_is_plain_data():
    entry = read_entry(VICTOR)
    assert BibEntry.from_text(entry.text) == entry


@pytest.mark.parametrize(
    "text",
    [
        "",
        "   ",
        "title = {T}",  # no @
        "@{k, title={T}}",  # no type
        "@misc k, title={T}}",  # no opening bracket
        "@misc{, title={T}}",  # no key
        "@misc{k title={T}}",  # no comma after the key
        "@misc{k, title={T}",  # not closed
        "@misc{k, title={T}, year={1999}",  # not closed either
        "@misc{k, title={T}}}",  # a bracket too many
        "@misc{k, title={T}) ",  # closed with the other bracket
        "@misc{k, title {T}}",  # no =
        "@misc{k, title = }",  # no value
        "@misc{k, title = {unbalanced}}}",
        '@misc{k, title = "open}',
        "@misc{k, title = {T} # }",  # nothing after #
        "@misc{k, title={T}, title={U}}",  # a field twice
        "@misc{k, = {T}}",  # a value without a field name
        "@misc{k, title={T}} @misc{l, title={U}}",  # two entries
        "@misc{k, title={T}} trailing words",
        "@string{jan = {January}}",
        '@preamble{"\\newcommand{\\x}{y}"}',
        "@comment{whatever}",
        "@misc{k{x}, title={T}}",  # a brace in the key
    ],
)
def test_what_is_not_one_entry_is_refused_with_a_sentence(text):
    with pytest.raises(Refusal):
        read_entry(text)


def test_an_entry_too_long_is_refused_before_it_is_read():
    with pytest.raises(Refusal, match="too long"):
        read_entry("@misc{k, note = {" + "x" * MAX_ENTRY_CHARS + "}}")


def test_a_refusal_says_where_the_entry_goes_wrong():
    with pytest.raises(Refusal) as refused:
        read_entry("@misc{k,\n  title = {T}\n  year = {1999}}")
    assert refused.value.params.get("line") == 3


def test_braces_nested_too_deeply_are_refused():
    with pytest.raises(Refusal):
        read_entry("@misc{k, note = " + "{" * 200 + "}" * 200 + "}")
