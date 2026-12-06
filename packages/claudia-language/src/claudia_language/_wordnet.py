"""A thesaurus in WN-LMF, the XML of the Global WordNet Association (D1846): Open English WordNet as published,
OpenThesaurus converted to it when the German package is built.

Read once with the standard library's expat parser, which fetches no DTD and no external entity. Only what the
thesaurus interface needs is kept: each lemma's synsets, each synset's words and first definition.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

from .parts import Sense


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


class WordNetThesaurus:
    """The senses of the words of one WN-LMF file."""

    def __init__(self, path: Path) -> None:
        synsets_of: dict[str, list[str]] = defaultdict(list)
        words_of: dict[str, list[str]] = defaultdict(list)
        glosses: dict[str, str] = {}
        lemma: str | None = None
        for _event, element in ET.iterparse(path, events=("end",)):
            name = _local(element.tag)
            if name == "Lemma":
                lemma = element.get("writtenForm")
            elif name == "Sense" and lemma is not None:
                synset = element.get("synset")
                if synset:
                    synsets_of[lemma].append(synset)
                    words_of[synset].append(lemma)
            elif name == "LexicalEntry":
                lemma = None
                element.clear()
            elif name == "Synset":
                synset_id = element.get("id")
                definition = next((child for child in element if _local(child.tag) == "Definition"), None)
                if synset_id and definition is not None and definition.text:
                    glosses[synset_id] = definition.text.strip()
                element.clear()
        if not synsets_of:
            raise ValueError(f"{path.name} has no lexical entries")
        self._synsets_of = dict(synsets_of)
        self._words_of = {key: tuple(dict.fromkeys(value)) for key, value in words_of.items()}
        self._glosses = glosses

    def senses(self, word: str) -> list[Sense]:
        synsets = self._synsets_of.get(word) or self._synsets_of.get(word.lower()) or []
        return [Sense(s, self._glosses.get(s), self._words_of.get(s, ())) for s in dict.fromkeys(synsets)]
