"""Loaded by the forkserver of document processes before it freezes (``document_process.SHARED_LANGUAGES``; E17.6
merged into E3.15, the owner's choice of 2026-12-06): reads the language packages of the folder named by
``CLAUDIA_SHARED_LANGUAGES_DIR`` once, and a word of each language with the built-in detectors, so that their data
is in memory before the forkserver forks a text. Every text forked from it then shares them: measured on Linux, a text
that reads German and English holds 3 MB of its own instead of 140 MB, and its first reading takes 15 ms, not 1.3 s.

``LANGUAGES`` and ``DETECTORS`` are ``None`` when no folder was named (Windows has no forkserver: a text's process reads
the packages itself, ``document_side``). Importing it is all it does, as for ``_frozen_forkserver``.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

from claudia_language import Detector, Languages, Stated, builtin_detectors, read_languages, read_words

log = logging.getLogger("claudia_server")

FOLDER: Path | None = None
LANGUAGES: Languages | None = None
DETECTORS: dict[str, Detector] | None = None


def _read(folder: Path) -> tuple[Languages, dict[str, Detector]]:
    languages = read_languages(folder, on_first_use=True)  # as the server reads them: only what is used
    detectors = builtin_detectors()
    for package in languages.packages:  # a word read and checked in each language brings in all that reading needs
        for detector in detectors.values():
            read_words("ein Wort a word", Stated(package.tag), languages, detector)
        for dictionary in package.dictionaries.values():
            dictionary.is_right("Wort")
    return languages, detectors


_given = os.environ.get("CLAUDIA_SHARED_LANGUAGES_DIR")
if _given:
    try:
        LANGUAGES, DETECTORS = _read(Path(_given))
        FOLDER = Path(_given)
    except Exception:  # the texts read them themselves then, as on Windows
        log.exception("the forkserver could not read the language packages in %s", _given)
