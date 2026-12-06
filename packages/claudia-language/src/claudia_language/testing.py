"""Small German and English language packages for tests: a handful of words each, in the format real packages have,
written into a folder in a few milliseconds and needing no network.

The words are the examples of ``specs/server/language-packages.feature``; the data is written for these tests and is
Claudia's own.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

__all__ = ["write_package", "write_packages"]

_AFF = (
    "SET UTF-8\nTRY esianrtolcdugmphbyfvkwzESIANRTOLCDUGMPHBYFVKWZ\n\n"
    "SFX S Y 1\nSFX S 0 s .\n\nSFX N Y 1\nSFX N 0 n .\n"
)

_ENGLISH = ["address/S", "car/S", "automobile/S", "house/S", "my", "is", "the", "hand", "also", "alright"]
_WORDS = {
    "de-DE": ["Adresse/N", "Auto/S", "Wagen", "Haus", "Hausflur", "meine", "neue", "ist", "die", "Hand", "also"],
    "en-GB": [*_ENGLISH, "colour/S"],
    "en-US": [*_ENGLISH, "color/S"],
}

_PACKAGES: dict[str, dict[str, Any]] = {
    "de": {
        "name": "German",
        "dictionaries": ["de-DE"],
        "hyphenation": {"de-DE": "de"},
        "additions": ["Klimaticket/S"],
        "forbidden": [],
        "synsets": {"de-1": ("Kraftfahrzeug", ["Auto", "Wagen"])},
        "frequencies": {"Haus": 5.6, "Hausflur": 2.9, "die": 7.3},
        "lists": {"conjunctions": ["und", "oder", "aber"]},
        "notices": [
            ("igerman98", "https://www.j3e.de/ispell/igerman98/", "GPL-2.0-or-later", True),
            ("OpenThesaurus", "https://www.openthesaurus.de/", "LGPL-2.1-or-later", True),
        ],
    },
    "en": {
        "name": "English",
        "dictionaries": ["en-GB", "en-US"],
        "hyphenation": {"en-GB": "en-GB", "en-US": "en-US"},
        "additions": [],
        "forbidden": ["alright"],
        "synsets": {"en-1": ("a motor vehicle with four wheels", ["car", "automobile"])},
        "frequencies": {"house": 5.4, "the": 7.7},
        "lists": {"conjunctions": ["and", "or", "but"]},
        "notices": [
            ("SCOWL", "http://wordlist.aspell.net/", "MIT-like (SCOWL)", True),
            ("Open English WordNet", "https://en-word.net/", "CC-BY-4.0", True),
        ],
    },
}


def _wn_lmf(tag: str, synsets: dict[str, tuple[str, list[str]]]) -> str:
    entries, sets = [], []
    lemmas: dict[str, list[str]] = {}
    for synset, (_, words) in synsets.items():
        for word in words:
            lemmas.setdefault(word, []).append(synset)
    for number, (word, ids) in enumerate(lemmas.items()):
        senses = "".join(f'<Sense id="s{number}-{i}" synset="{s}"/>' for i, s in enumerate(ids))
        lemma = f'<Lemma writtenForm="{word}" partOfSpeech="n"/>'
        entries.append(f'<LexicalEntry id="e{number}">{lemma}{senses}</LexicalEntry>')
    for synset, (gloss, _) in synsets.items():
        sets.append(f'<Synset id="{synset}" partOfSpeech="n"><Definition>{gloss}</Definition></Synset>')
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<LexicalResource xmlns:dc="https://globalwordnet.github.io/schemas/dc/">'
        f'<Lexicon id="test-{tag}" label="test" language="{tag}" email="-" license="-" version="1">'
        + "".join(entries)
        + "".join(sets)
        + "</Lexicon></LexicalResource>\n"
    )


def write_package(root: str | Path, tag: str) -> Path:
    """Write the test package ``tag`` (``de`` or ``en``) into ``root/<tag>`` and return its folder."""
    spec = _PACKAGES[tag]
    folder = Path(root) / tag
    (folder / "dictionary").mkdir(parents=True, exist_ok=True)
    (folder / "notices").mkdir(exist_ok=True)
    (folder / "lists").mkdir(exist_ok=True)
    meta = {
        "format": 1,
        "tag": tag,
        "name": spec["name"],
        "version": "test",
        "dictionaries": spec["dictionaries"],
        "hyphenation": spec["hyphenation"],
    }
    (folder / "package.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    for variant in spec["dictionaries"]:
        words = _WORDS[variant]
        (folder / "dictionary" / f"{variant}.aff").write_text(_AFF, encoding="utf-8")
        (folder / "dictionary" / f"{variant}.dic").write_text(f"{len(words)}\n" + "\n".join(words) + "\n", "utf-8")
    if spec["additions"]:
        (folder / "dictionary" / "additions.dic").write_text("\n".join(spec["additions"]) + "\n", encoding="utf-8")
    if spec["forbidden"]:
        (folder / "dictionary" / "forbidden.txt").write_text("\n".join(spec["forbidden"]) + "\n", encoding="utf-8")
    (folder / "thesaurus.xml").write_text(_wn_lmf(tag, spec["synsets"]), encoding="utf-8")
    lines = [f"{word}\t{zipf}" for word, zipf in spec["frequencies"].items()]
    (folder / "frequencies.tsv").write_text("# word<TAB>zipf\n" + "\n".join(lines) + "\n", encoding="utf-8")
    for name, entries in spec["lists"].items():
        (folder / "lists" / f"{name}.txt").write_text("\n".join(entries) + "\n", encoding="utf-8")
    for source, url, licence, commercial in spec["notices"]:
        notice = {"source": source, "url": url, "licence": licence, "commercial_use": commercial, "text": ""}
        (folder / "notices" / f"{source.lower().replace(' ', '-')}.json").write_text(json.dumps(notice), "utf-8")
    return folder


def write_packages(root: str | Path) -> Path:
    """Write the German and the English test package into ``root`` and return it."""
    for tag in _PACKAGES:
        write_package(root, tag)
    return Path(root)
