"""OpenThesaurus' text export converted to WN-LMF, the thesaurus format of a language package (D1846).

The export has one group of synonyms per line, its terms separated by ``;``. A term may carry notes in brackets, before
or after the word: ``abhauen (ugs.)``, ``(sich) hinwegsetzen (über)``. A group becomes a synset; each term, without its
notes, a lemma with a sense in it. Fragments (``Deputat...``) and groups left with fewer than two distinct words are
dropped: they offer no alternative. OpenThesaurus says nothing of a word's part of speech, so every one is ``u``
(unknown) and a synset has no definition.

The data is taken under the LGPL 2.1 (D1846); the converted file says so in its lexicon and keeps the export's licence
text in the package's notice.
"""

from __future__ import annotations

import re
from xml.sax.saxutils import quoteattr

#: Fewer groups than this is not OpenThesaurus' export (it has about 48,000); a broken download is refused.
MIN_GROUPS = 10_000

_NOTE = re.compile(r"\([^()]*\)")
_SPACES = re.compile(r"\s+")


class NotOpenThesaurus(ValueError):
    """The file is not OpenThesaurus' text export, or not under the licence the package takes it under."""


def _lemma(term: str) -> str:
    previous = None
    while previous != term:  # notes may nest: "(etwas) (ugs.)"
        previous, term = term, _NOTE.sub(" ", term)
    return _SPACES.sub(" ", term).strip()


def groups(text: str) -> list[list[str]]:
    """The groups of synonyms of an export, each a list of distinct words."""
    found = []
    for line in text.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        words = []
        for term in line.split(";"):
            word = _lemma(term)
            if word and "..." not in word and word not in words:
                words.append(word)
        if len(words) >= 2:
            found.append(words)
    return found


def check(text: str, min_groups: int = MIN_GROUPS) -> None:
    """:class:`NotOpenThesaurus` unless ``text`` is an export under the LGPL 2.1 or later with enough groups."""
    comments = (line.lstrip("#") for line in text.splitlines()[:30] if line.startswith("#"))
    header = _SPACES.sub(" ", " ".join(comments))
    if "OpenThesaurus" not in header:
        raise NotOpenThesaurus("the file does not say it is OpenThesaurus")
    if "GNU Lesser General Public License" not in header or "version 2.1" not in header:
        raise NotOpenThesaurus("the file is not under the LGPL 2.1, as the German package takes it")
    count = len(groups(text))
    if count < min_groups:
        raise NotOpenThesaurus(f"the file has {count} groups of synonyms, fewer than {min_groups}")


def to_wn_lmf(text: str, *, version: str) -> bytes:
    """The export as a WN-LMF 1.3 document with one lexicon, ``openthesaurus-de``."""
    senses_of: dict[str, list[str]] = {}
    synsets = []
    for number, words in enumerate(groups(text), start=1):
        synset = f"openthesaurus-de-{number}"
        synsets.append(f'    <Synset id="{synset}" ili="" partOfSpeech="u"/>')
        for word in words:
            senses_of.setdefault(word, []).append(synset)
    entries = []
    for number, (word, synset_ids) in enumerate(senses_of.items(), start=1):
        senses = "".join(f'<Sense id="openthesaurus-de-e{number}-{i}" synset="{s}"/>' for i, s in enumerate(synset_ids))
        entries.append(
            f'    <LexicalEntry id="openthesaurus-de-e{number}">'
            f'<Lemma writtenForm={quoteattr(word)} partOfSpeech="u"/>{senses}</LexicalEntry>'
        )
    head = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!DOCTYPE LexicalResource SYSTEM "http://globalwordnet.github.io/schemas/WN-LMF-1.3.dtd">\n'
        '<LexicalResource xmlns:dc="https://globalwordnet.github.io/schemas/dc/">\n'
        '  <Lexicon id="openthesaurus-de" label="OpenThesaurus" language="de" email="-"'
        f' license="https://www.gnu.org/licenses/old-licenses/lgpl-2.1.html" version={quoteattr(version)}'
        ' url="https://www.openthesaurus.de/">\n'
    )
    tail = "  </Lexicon>\n</LexicalResource>\n"
    return (head + "\n".join(entries) + "\n" + "\n".join(synsets) + "\n" + tail).encode("utf-8")
