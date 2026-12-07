"""Citation styles (E9.16, D2186): what a citation in the words reads as.

A citation holds only the ids of the entries it cites and how it stands in its sentence
(:class:`~claudia_core.CiteField`); the words it reads as are worked out from the bibliography by the text's citation
style each time the text is read, never stored. So changing the style, an entry or the order of works changes every
citation at once, and a citation cannot go stale.

A style is a :class:`CitationStyle`: given the whole bibliography it makes a resolver for one reading of the text, so
that it can look at every entry first (an author-year style gives works it cannot otherwise tell apart letters after
the year, a numbered style numbers works in the order they are first cited). New styles register in
:data:`CITATION_STYLES`. The words a style uses ("et al.", "n.d.") are English for now; a style in the language of the
text comes with the setting that chooses it.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from typing import Protocol

from claudia_core import CiteField, Field, FieldResolver, Shown

from .bibliography import Bibliography, KeptEntry
from .bibtex import BibEntry

#: How many words of its title a work without authors is cited by.
TITLE_WORDS = 5


class CitationStyle(Protocol):
    """A way of writing citations: its ``id`` (what a text keeps), its ``title`` (what people choose it by) and
    :meth:`resolver`."""

    id: str
    title: str

    def resolver(self, bibliography: Bibliography) -> FieldResolver:
        """What each citation reads as, for one reading of a text whose bibliography is ``bibliography``."""
        ...


class AuthorYear:
    """Author and year, as APA and Harvard write them: "(Victor et al., 2019)" in parentheses, "Victor et al. (2019)"
    in the sentence; two authors "Meadows & Randers" ("and" in the sentence), three or more the first and "et al.".
    Works with the same authors and year get a letter after the year, in the order of their titles; several works in
    one citation are separated by semicolons, in the order the person gave them."""

    id = "author-year"
    title = "Author and year"

    def resolver(self, bibliography: Bibliography) -> FieldResolver:
        """See :class:`CitationStyle`."""
        letters = _letters(bibliography)
        kept = {each.id: each for each in bibliography}

        def resolve(field: Field) -> Shown:
            if not isinstance(field, CiteField):
                return Shown("", "broken")
            cited = [kept.get(entry) for entry in field.entries]
            if not cited or any(each is None for each in cited):
                return Shown("", "broken")
            works = [(each.entry, letters.get(each.id, "")) for each in cited if each is not None]
            if field.mode == "text":
                return Shown("; ".join(f"{_who(work, 'and')} ({_year(work)}{letter})" for work, letter in works))
            return Shown("(" + "; ".join(f"{_who(work, '&')}, {_year(work)}{letter}" for work, letter in works) + ")")

        return resolve


def _who(entry: BibEntry, both: str) -> str:
    names = entry.family_names()
    if len(names) == 1 and not entry.more_authors():
        return names[0]
    if len(names) == 2 and not entry.more_authors():  # noqa: PLR2004  # "A & B"; three or more are "A et al."
        return f"{names[0]} {both} {names[1]}"
    if names:
        return f"{names[0]} et al."
    words = (entry.field("title") or entry.key).split()
    return " ".join(words[:TITLE_WORDS]) + ("…" if len(words) > TITLE_WORDS else "")


def _year(entry: BibEntry) -> str:
    return entry.year() or "n.d."


def _letters(entries: Iterable[KeptEntry]) -> dict[str, str]:
    """The letter after the year of every entry whose authors and year another entry has too, by id: in the order of
    their titles, "a" first."""
    alike: dict[tuple[str, str], list[KeptEntry]] = defaultdict(list)
    for kept in entries:
        alike[(_who(kept.entry, "&").casefold(), _year(kept.entry))].append(kept)
    letters: dict[str, str] = {}
    for group in alike.values():
        if len(group) > 1:
            ordered = sorted(group, key=lambda kept: ((kept.entry.field("title") or "").casefold(), kept.id))
            letters.update({kept.id: _letter(at) for at, kept in enumerate(ordered)})
    return letters


def _letter(at: int) -> str:
    """ "a" to "z", then "aa", "ab", …: a letter for every work, however many."""
    return chr(ord("a") + at) if at < 26 else _letter(at // 26 - 1) + chr(ord("a") + at % 26)  # noqa: PLR2004


#: The citation styles there are, by id.
CITATION_STYLES: dict[str, CitationStyle] = {style.id: style for style in (AuthorYear(),)}
#: The style of a text that has not chosen one.
DEFAULT_CITATION_STYLE = AuthorYear.id


def citation_style(style_id: str) -> CitationStyle:
    """The style ``style_id``; the default for one this installation does not know (a text written by a newer
    Claudia), so its citations still read as something."""
    return CITATION_STYLES.get(style_id) or CITATION_STYLES[DEFAULT_CITATION_STYLE]
