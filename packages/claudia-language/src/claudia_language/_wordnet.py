"""A thesaurus in WN-LMF, the XML of the Global WordNet Association (D1846): Open English WordNet as published,
OpenThesaurus converted to it when the German package is built. Plain or gzipped (``.gz``).

Read once with the standard library's expat parser, which fetches no DTD and no external entity. Only what the
thesaurus interface needs is kept: each lemma's synsets, each synset's words and first definition.
"""

from __future__ import annotations

import gzip
import io
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

from .parts import Sense


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


class WordNetThesaurus:
    """The senses of the words of one WN-LMF file."""

    def __init__(self, path: Path) -> None:
        self._synsets_of: dict[str, list[str]] = defaultdict(list)
        self._words_of: dict[str, tuple[str, ...]] = {}
        self._glosses: dict[str, str] = {}
        with gzip.open(path) if path.suffix == ".gz" else path.open("rb") as stream:
            self._read(stream)
        if not self._synsets_of:
            raise ValueError(f"{path.name} has no lexical entries")
        self._synsets_of = dict(self._synsets_of)

    def _read(self, stream: io.BufferedIOBase) -> None:
        words_of: dict[str, list[str]] = defaultdict(list)
        lemma: str | None = None
        for _event, element in ET.iterparse(stream, events=("end",)):
            kind = _local(element.tag)
            if kind == "Lemma":
                lemma = element.get("writtenForm")
            elif kind == "Sense" and lemma is not None:
                synset = element.get("synset")
                if synset:
                    self._synsets_of[lemma].append(synset)
                    words_of[synset].append(lemma)
            elif kind == "LexicalEntry":
                lemma = None
                element.clear()
            elif kind == "Synset":
                synset_id = element.get("id")
                definition = next((child for child in element if _local(child.tag) == "Definition"), None)
                if synset_id and definition is not None and definition.text:
                    self._glosses[synset_id] = definition.text.strip()
                element.clear()
        self._words_of = {key: tuple(dict.fromkeys(value)) for key, value in words_of.items()}

    def senses(self, word: str) -> list[Sense]:
        synsets = self._synsets_of.get(word) or self._synsets_of.get(word.lower()) or []
        return [Sense(s, self._glosses.get(s), self._words_of.get(s, ())) for s in dict.fromkeys(synsets)]
