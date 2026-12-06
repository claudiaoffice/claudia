"""Small German and English language packages for tests: a handful of words each, in the format real packages have,
written into a folder in a few milliseconds and needing no network.

The words are the examples of ``specs/server/language-packages.feature``; the data is written for these tests and is
Claudia's own.
"""

from __future__ import annotations

import gzip
import hashlib
import io
import json
import tarfile
import zipfile
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import msgpack

from ._letters import LETTERS_FILE, count_letters, write_letters

__all__ = ["source_files", "source_lock", "write_package", "write_packages", "write_sources"]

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


def write_package(root: str | Path, tag: str, more: Mapping[str, Sequence[str]] | None = None) -> Path:
    """Write the test package ``tag`` (``de`` or ``en``) into ``root/<tag>`` and return its folder. ``more`` adds words
    to dictionaries by their tag (``{"de-DE": ["dann"]}``): what the browser tests' sentences need."""
    words_of = {variant: [*words, *(more or {}).get(variant, ())] for variant, words in _WORDS.items()}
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
        "scripts": ["Latn"],
    }
    (folder / "package.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    for variant in spec["dictionaries"]:
        words = words_of[variant]
        (folder / "dictionary" / f"{variant}.aff").write_text(_AFF, encoding="utf-8")
        (folder / "dictionary" / f"{variant}.dic").write_text(f"{len(words)}\n" + "\n".join(words) + "\n", "utf-8")
    if spec["additions"]:
        (folder / "dictionary" / "additions.dic").write_text("\n".join(spec["additions"]) + "\n", encoding="utf-8")
    if spec["forbidden"]:
        (folder / "dictionary" / "forbidden.txt").write_text("\n".join(spec["forbidden"]) + "\n", encoding="utf-8")
    stems = [w.split("/")[0] for variant in spec["dictionaries"] for w in words_of[variant]]
    added = [w.split("/")[0] for w in spec["additions"]]
    write_letters(folder / LETTERS_FILE, count_letters(dict.fromkeys([*stems, *added])))
    (folder / "thesaurus.xml").write_text(_wn_lmf(tag, spec["synsets"]), encoding="utf-8")
    lines = [f"{word}\t{zipf}" for word, zipf in spec["frequencies"].items()]
    (folder / "frequencies.tsv").write_text("# word<TAB>zipf\n" + "\n".join(lines) + "\n", encoding="utf-8")
    for name, entries in spec["lists"].items():
        (folder / "lists" / f"{name}.txt").write_text("\n".join(entries) + "\n", encoding="utf-8")
    for source, url, licence, commercial in spec["notices"]:
        notice = {"source": source, "url": url, "licence": licence, "commercial_use": commercial, "text": ""}
        (folder / "notices" / f"{source.lower().replace(' ', '-')}.json").write_text(json.dumps(notice), "utf-8")
    return folder


def write_packages(root: str | Path, more: Mapping[str, Sequence[str]] | None = None) -> Path:
    """Write the German and the English test package into ``root`` and return it; ``more`` as for
    :func:`write_package`."""
    for tag in _PACKAGES:
        write_package(root, tag, more)
    return Path(root)


# ---------------------------------------------------------------------------------------------------- sources
def _ar(members: dict[str, bytes]) -> bytes:
    out = bytearray(b"!<arch>\n")
    for name, body in members.items():
        header = f"{name + '/':<16}{0:<12}{0:<6}{0:<6}{'100644':<8}{len(body):<10}`\n".encode("ascii")
        out += header + body + (b"\n" if len(body) % 2 else b"")
    return bytes(out)


def _tar_xz(members: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:xz") as tar:
        for name, body in members.items():
            info = tarfile.TarInfo(name.rstrip("/"))
            if name.endswith("/"):
                info.type = tarfile.DIRTYPE
                tar.addfile(info)
                continue
            info.size = len(body)
            tar.addfile(info, io.BytesIO(body))
    return buffer.getvalue()


def _zip(members: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, body in members.items():
            archive.writestr(name, body)
    return buffer.getvalue()


def _dic(words: list[str]) -> bytes:
    return (f"{len(words)}\n" + "\n".join(words) + "\n").encode("utf-8")


def _wordfreq(buckets: dict[int, list[str]]) -> bytes:
    packed: list = [{"format": "cB", "version": 1}] + [buckets.get(i, []) for i in range(max(buckets) + 1)]
    return gzip.compress(msgpack.packb(packed), mtime=0)


_OPENTHESAURUS = """# OpenThesaurus - German Thesaurus in text format
# Automatically generated 2026-12-05 23:20
# This library is free software; you can redistribute it and/or modify it under the terms of the GNU Lesser General
# Public License as published by the Free Software Foundation; either version 2.1 of the License, or (at your option)
Auto;Wagen;Kraftwagen (veraltet);(ein) fahrbarer Untersatz (ugs.)
Haus;Gebäude
Deputat...;Konzessions...
Einzelgänger
"""

_README = (
    "# wordfreq\n\n## License\n\nThe data is CC BY-SA 4.0; credits to SUBTLEX and OpenSubtitles.\n\n## Citations\n\nx\n"
)


def source_files() -> dict[str, bytes]:
    """Small sources in the formats the real ones have: igerman98 as a Debian package, SCOWL as zips, wordfreq's
    msgpack lists and README. By file name, as the build keeps them."""
    deb_data = {
        "./usr/share/": b"",
        "./usr/share/hunspell/de_DE.aff": _AFF.encode(),
        "./usr/share/hunspell/de_DE.dic": _dic(_WORDS["de-DE"]),
        "./usr/share/doc/hunspell-de-de/copyright": b"igerman98: GPL-2+\n",
    }
    return {
        "hunspell-de-de.deb": _ar({"debian-binary": b"2.0\n", "control.tar.xz": b"", "data.tar.xz": _tar_xz(deb_data)}),
        "hunspell-en_GB-ize.zip": _zip(
            {"en_GB-ize.aff": _AFF.encode(), "en_GB-ize.dic": _dic(_WORDS["en-GB"]), "README_en_GB-ize.txt": b"SCOWL"}
        ),
        "hunspell-en_US.zip": _zip(
            {"en_US.aff": _AFF.encode(), "en_US.dic": _dic(_WORDS["en-US"]), "README_en_US.txt": b"SCOWL"}
        ),
        "wordfreq-README.md": _README.encode(),
        "OpenThesaurus-Textversion.zip": _zip(
            {"openthesaurus.txt": _OPENTHESAURUS.encode(), "LICENSE.txt": b"LGPL 2.1 or CC BY-SA 4.0"}
        ),
        "english-wordnet.xml.gz": gzip.compress(_wn_lmf("en", _PACKAGES["en"]["synsets"]).encode(), mtime=0),
        "wordfreq-large_de.msgpack.gz": _wordfreq({173: ["die"], 359: ["haus"], 592: ["hausflur"]}),
        "wordfreq-large_en.msgpack.gz": _wordfreq({127: ["the"], 360: ["house"]}),
    }


def source_lock(files: dict[str, bytes]) -> str:
    """A lock, in the format of ``languages.lock.json``, that pins ``files`` (as :func:`source_files` names them)."""

    def pin(source_id: str, name: str, archive: str | None, credit: dict | None) -> dict:
        body = files[name]
        entry: dict[str, Any] = {
            "id": source_id,
            "name": name,
            "url": f"https://example.test/{name}",
            "archive": archive,
        }
        entry |= {"sha256": hashlib.sha256(body).hexdigest(), "size": len(body)}
        return entry | ({"credit": credit} if credit else {})

    def credit(source: str, licence: str, **where: str) -> dict:
        return {"source": source, "home": "https://example.test/", "licence": licence, "commercial_use": True} | where

    wordfreq = credit("wordfreq", "CC-BY-SA-4.0", **{"from": "wordfreq-readme", "section": "## License"})
    openthesaurus = pin("openthesaurus", "OpenThesaurus-Textversion.zip", "zip", None)
    openthesaurus = {k: v for k, v in openthesaurus.items() if k not in ("sha256", "size")}
    openthesaurus |= {"pin": "at-build", "max_size": 100_000}
    openthesaurus["credit"] = credit("OpenThesaurus", "LGPL-2.1-or-later", member="LICENSE.txt")
    sources = [
        pin("igerman98", "hunspell-de-de.deb", "deb", credit("igerman98", "GPL-2.0-or-later", member=_COPYRIGHT)),
        pin(
            "scowl-en-gb",
            "hunspell-en_GB-ize.zip",
            "zip",
            credit("SCOWL (en_GB-ize)", "MIT", member="README_en_GB-ize.txt"),
        ),
        pin("scowl-en-us", "hunspell-en_US.zip", "zip", credit("SCOWL (en_US)", "MIT", member="README_en_US.txt")),
        pin("wordfreq-readme", "wordfreq-README.md", None, None),
        openthesaurus,
        pin(
            "oewn", "english-wordnet.xml.gz", None, credit("Open English WordNet", "CC-BY-4.0", text="OEWN, CC BY 4.0")
        ),
        pin("wordfreq-de", "wordfreq-large_de.msgpack.gz", None, wordfreq),
        pin("wordfreq-en", "wordfreq-large_en.msgpack.gz", None, wordfreq),
    ]
    hunspell = "./usr/share/hunspell/de_DE"
    packages = {
        "de": {
            "name": "German",
            "version": "test",
            "dictionaries": {"de-DE": {"source": "igerman98", "aff": f"{hunspell}.aff", "dic": f"{hunspell}.dic"}},
            "hyphenation": {"de-DE": "de"},
            "frequencies": "wordfreq-de",
            "thesaurus": {
                "source": "openthesaurus",
                "member": "openthesaurus.txt",
                "convert": "openthesaurus",
                "min_groups": 1,
            },
        },
        "en": {
            "name": "English",
            "version": "test",
            "dictionaries": {
                "en-GB": {"source": "scowl-en-gb", "aff": "en_GB-ize.aff", "dic": "en_GB-ize.dic"},
                "en-US": {"source": "scowl-en-us", "aff": "en_US.aff", "dic": "en_US.dic"},
            },
            "hyphenation": {"en-GB": "en-GB", "en-US": "en-US"},
            "frequencies": "wordfreq-en",
            "thesaurus": {"source": "oewn"},
        },
    }
    return json.dumps({"format": 1, "sources": sources, "packages": packages}, indent=1)


_COPYRIGHT = "./usr/share/doc/hunspell-de-de/copyright"


def write_sources(folder: str | Path) -> str:
    """Write :func:`source_files` into ``folder`` and return the lock that pins them."""
    files = source_files()
    root = Path(folder)
    root.mkdir(parents=True, exist_ok=True)
    for name, body in files.items():
        (root / name).write_bytes(body)
    return source_lock(files)
