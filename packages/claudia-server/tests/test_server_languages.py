"""The server's language packages (E17.9, D1852, ``specs/server/language-packages.feature``): read from
``--languages`` or ``STATE_DIR/languages`` at start, named in the banner, a broken one left out with the reason."""

from __future__ import annotations

import pytest
from starlette.testclient import TestClient

from claudia_core.testing import ListModel
from claudia_language.testing import write_package, write_packages
from claudia_server.app import create_app
from claudia_server.auth import ScryptDirectory
from claudia_server.cli import UsageError, make_plan
from claudia_server.hub import Hub, MemoryProvider
from claudia_server.hyphenation import HyphenationService, Language, PatternFile
from claudia_server.languages import LanguageService


def _plan(tmp_path, *more):
    return make_plan(["--no-tls", "--state-dir", str(tmp_path / "s"), *more])


def _language_lines(plan):
    return [line for line in plan.banner if "language" in line or "syllables" in line]


def test_the_server_says_at_start_which_languages_it_has(tmp_path):
    write_packages(tmp_path / "s" / "languages")
    lines = _language_lines(_plan(tmp_path))
    folder = tmp_path / "s" / "languages"
    assert lines[0] == f"languages for the writing tools: de (German), en (English), from {folder}"


def test_a_folder_given_on_the_command_line_is_read_instead(tmp_path):
    write_package(tmp_path / "elsewhere", "en")
    lines = _language_lines(_plan(tmp_path, "--languages", str(tmp_path / "elsewhere")))
    assert lines[0].startswith("languages for the writing tools: en (English), from ")


def test_a_server_without_packages_says_so_and_starts(tmp_path):
    [line, *_] = _language_lines(_plan(tmp_path))
    assert line.startswith("no language packages in ")
    assert "--languages DIR" in line


def test_a_folder_on_the_command_line_must_exist(tmp_path):
    with pytest.raises(UsageError, match="--languages"):
        _plan(tmp_path, "--languages", str(tmp_path / "missing"))


def test_a_broken_package_is_left_out_and_named(tmp_path):
    write_packages(tmp_path / "s" / "languages")
    (tmp_path / "s" / "languages" / "en" / "dictionary" / "en-GB.aff").write_bytes(b"SFX S Y 9\nSFX S\n")
    lines = _language_lines(_plan(tmp_path))
    assert lines[0].startswith("languages for the writing tools: de (German), from ")
    assert any(line.startswith("  not used, language package en: dictionary/en-GB could not be read") for line in lines)


def test_a_dictionary_without_hyphenation_patterns_is_named(tmp_path):
    root = write_packages(tmp_path)
    german = Language("de", (), "German", "MIT", PatternFile("de.pat.txt", "https://e/p", "0" * 64, 1), None)
    service = LanguageService.from_folder(root, HyphenationService((german,), {}))
    lines = service.banner()
    assert "  en-GB: no hyphenation patterns for en-GB, so its syllables are not counted" in lines
    assert not any(line.startswith("  de-DE") for line in lines)
    assert service.languages.dictionary_for("de").is_right("Adresse")


def test_the_server_lists_its_languages_and_where_their_data_comes_from(tmp_path):
    """Help ▸ About ▸ Data and licences reads this (E17.9, D1852, D1854): the sources of the packages the server has."""
    write_package(tmp_path, "de")
    service = LanguageService.from_folder(tmp_path)
    client = TestClient(create_app(Hub(MemoryProvider(ListModel)), ScryptDirectory(), languages=service))
    answer = client.get("/api/languages")
    assert answer.status_code == 200
    assert answer.headers["cache-control"] == "no-cache"
    data = answer.json()
    assert data["format"] == 1
    [german] = data["languages"]
    assert (german["tag"], german["name"], german["dictionaries"]) == ("de", "German", ["de-DE"])
    assert [(s["source"], s["licence"]) for s in german["sources"]] == [
        ("igerman98", "GPL-2.0-or-later"),
        ("OpenThesaurus", "LGPL-2.1-or-later"),
    ]
    assert german["sources"][0]["url"] == "https://www.j3e.de/ispell/igerman98/"


def test_a_server_without_packages_lists_none(tmp_path):
    client = TestClient(
        create_app(Hub(MemoryProvider(ListModel)), ScryptDirectory(), languages=LanguageService.from_folder(tmp_path))
    )
    assert client.get("/api/languages").json() == {"format": 1, "languages": []}
