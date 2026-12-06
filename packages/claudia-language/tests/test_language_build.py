"""Building the language packages (E17.9, ``specs/server/language-packages.feature``, "building the packages"): one
command builds German and English from pinned sources, offline in these tests, and a source that is not the pinned
file is not built into a package."""

from __future__ import annotations

import gzip
import hashlib
import io
import json
import shutil
import zipfile
from importlib import resources

import msgpack
import pytest
import wn

from claudia_language import _licences, _openthesaurus, read_languages, read_package
from claudia_language.build import (
    BuildError,
    _deb_data,
    _member,
    _section,
    _thesaurus,
    _wn_loads,
    _zipf_lines,
    build,
    main,
    read_lock,
)
from claudia_language.testing import source_files, source_lock, write_sources


def _offline(url):
    raise AssertionError(f"the test reached for the network: {url}")


@pytest.fixture
def sources(tmp_path):
    folder = tmp_path / "sources"
    return folder, read_lock(write_sources(folder))


@pytest.mark.must_not_break("E17.9")
def test_one_command_builds_german_and_english_from_their_pinned_sources(tmp_path, sources):
    """The key risk of E17.9: the packages cannot be made again from their sources, or come out without a part or
    without the notice of a source."""
    folder, lock = sources
    built, failed = build(tmp_path / "out", lock=lock, sources=folder, download=_offline, refresh=False)
    assert (built, failed) == (["de", "en"], {})
    languages = read_languages(tmp_path / "out")
    assert languages.tags == ("de", "en")
    assert languages.left_out == ()
    german = languages.package_for("de")
    assert german.dictionary().is_right("Adresse")
    assert german.frequencies.zipf("Haus") == 5.41
    assert german.word_lists.words("conjunctions") >= {"und", "oder", "weil"}
    assert {n.source for n in german.notices} == {"igerman98", "OpenThesaurus", "wordfreq", "Claudia"}
    assert any("Wagen" in sense.words for sense in german.thesaurus.senses("Auto"))
    assert {n.source for n in languages.package_for("en").notices} == {
        "SCOWL (en_GB-ize)",
        "SCOWL (en_US)",
        "Open English WordNet",
        "wordfreq",
        "Claudia",
    }
    [car] = languages.package_for("en").thesaurus.senses("car")
    assert "automobile" in car.words
    assert languages.dictionary_for("en-US").is_right("color")
    assert not (tmp_path / "out" / ".partial").exists()


def test_the_letter_patterns_the_detector_scores_with_are_built_into_every_package(tmp_path, sources):
    """D1856: counted from the words of the package's dictionaries, Claudia's additions with them."""
    folder, lock = sources
    build(tmp_path / "out", lock=lock, sources=folder, download=_offline, refresh=False)
    for tag in ("de", "en"):
        package = read_package(tmp_path / "out" / tag)
        assert package.scripts == ("Latn",)
        assert package.letters is not None
        lines = (tmp_path / "out" / tag / "letters.tsv").read_text(encoding="utf-8").splitlines()
        assert lines[0].startswith("# letter triple") and lines[1].startswith("*\t")


def test_the_notices_carry_the_sources_own_words(tmp_path, sources):
    folder, lock = sources
    build(tmp_path / "out", lock=lock, sources=folder, download=_offline, refresh=False)
    german = read_package(tmp_path / "out" / "de")
    texts = {n.source: n.text for n in german.notices}
    assert texts["igerman98"] == "igerman98: GPL-2+\n"
    assert texts["wordfreq"].startswith("## License\n")
    assert "SUBTLEX" in texts["wordfreq"]
    assert "## Citations" not in texts["wordfreq"]
    meta = json.loads((tmp_path / "out" / "de" / "package.json").read_text())
    assert set(meta["sources"]) == {"igerman98", "openthesaurus", "wordfreq-de", "wordfreq-readme"}


def test_claudias_additions_are_built_into_the_package(tmp_path, sources):
    folder, lock = sources
    build(tmp_path / "out", lock=lock, sources=folder, download=_offline, refresh=False)
    german = read_package(tmp_path / "out" / "de").dictionary()
    assert german.is_right("Chatbot")  # not in the base, in data/de/additions.dic
    assert german.is_right("Chatbots")  # and inflected with the base's flags


def test_the_forbidden_list_takes_a_word_out_of_the_built_dictionary(tmp_path, sources):
    folder, lock = sources
    data = tmp_path / "data"
    shutil.copytree(str(resources.files("claudia_language").joinpath("data")), data)
    (data / "en" / "forbidden.txt").write_text("alright\n", encoding="utf-8")
    build(tmp_path / "out", lock=lock, sources=folder, download=_offline, data=data, refresh=False)
    english = read_package(tmp_path / "out" / "en").dictionary("en-GB")
    assert english.is_right("address")
    assert not english.is_right("alright")


def test_a_source_that_differs_from_its_pin_is_not_built_into_a_package(tmp_path, sources):
    folder, lock = sources
    (folder / "wordfreq-large_en.msgpack.gz").write_bytes(b"something else")
    built, failed = build(
        tmp_path / "out", lock=lock, sources=folder, download=lambda url: b"something else", refresh=False
    )
    assert built == ["de"]
    assert "wordfreq-large_en.msgpack.gz" in failed["en"]
    assert not (tmp_path / "out" / "en").exists()


def test_a_failed_build_leaves_the_earlier_package_as_it_was(tmp_path, sources):
    folder, lock = sources
    build(tmp_path / "out", lock=lock, sources=folder, download=_offline, refresh=False)
    (folder / "hunspell-de-de.deb").write_bytes(b"!<arch>\n")
    _, failed = build(tmp_path / "out", lock=lock, sources=folder, download=lambda url: b"!<arch>\n")
    assert "hunspell-de-de.deb" in failed["de"]
    assert read_package(tmp_path / "out" / "de").dictionary().is_right("Adresse")


def test_missing_sources_are_fetched_once_and_kept(tmp_path):
    files = source_files()
    lock = read_lock(source_lock(files))
    asked = []

    def download(url):
        asked.append(url)
        return files[url.rsplit("/", 1)[1]]

    assert build(tmp_path / "out", lock=lock, download=download) == (["de", "en"], {})
    assert len(asked) == len(files)
    assert sorted(p.name for p in (tmp_path / "out" / ".sources").iterdir()) == sorted(files)
    build(tmp_path / "out", lock=lock, download=_offline, refresh=False)  # all there: nothing fetched again


def test_the_command_line_builds_offline_and_reports(tmp_path, sources, capsys):
    folder, lock = sources
    assert main(["build", str(tmp_path / "out"), "--sources", str(folder), "--offline"], lock=lock) == 0
    assert "2 language packages in" in capsys.readouterr().out
    assert main(["build", str(tmp_path / "other"), "--offline"], lock=lock) == 1
    err = capsys.readouterr().err
    assert "error: de not built:" in err
    assert "--offline fetches nothing" in err


def test_the_packaged_lock_pins_german_and_english_over_https():
    lock = read_lock()
    assert list(lock.packages) == ["de", "en"]
    assert all(s.url.startswith("https://") for s in lock.sources.values())
    # OpenThesaurus' export changes every night: pinned when a package is built (D1853), every other source in the lock
    assert [s.id for s in lock.sources.values() if s.file is None] == ["openthesaurus"]
    assert lock.packages["de"]["thesaurus"]["convert"] == "openthesaurus"
    assert lock.packages["en"]["thesaurus"] == {"source": "oewn"}
    assert set(lock.packages["en"]["dictionaries"]) == {"en-GB", "en-US"}
    assert list(lock.packages["en"]["dictionaries"])[0] == "en-GB"  # plain en is British (D1852)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda d: d.update(format=2), "lock format 2 is not known"),
        (lambda d: d["sources"][0].update(archive="rar"), "'rar' archive"),
        (lambda d: d["packages"]["de"].update(frequencies="nowhere"), "reads 'nowhere', which is not a source"),
    ],
)
def test_a_lock_is_checked(change, message):
    data = json.loads(source_lock(source_files()))
    change(data)
    with pytest.raises(ValueError, match=message):
        read_lock(json.dumps(data))


def test_archives_that_are_not_what_the_lock_says_are_named():
    lock = read_lock(source_lock(source_files()))
    deb, zipped = lock.sources["igerman98"], lock.sources["scowl-en-gb"]
    with pytest.raises(BuildError, match="not a Debian package"):
        _deb_data(b"PK")
    with pytest.raises(BuildError, match="no data.tar"):
        _deb_data(b"!<arch>\ndebian-binary/   0           0     0     100644  4         `\n2.0\n")
    with pytest.raises(BuildError, match="nothing.aff could not be taken out"):
        _member(zipped, source_files()["hunspell-en_GB-ize.zip"], "nothing.aff")
    with pytest.raises(BuildError, match="could not be taken out"):
        _member(deb, source_files()["hunspell-de-de.deb"], "./nothing")
    with pytest.raises(BuildError, match="is not a file"):
        _member(deb, source_files()["hunspell-de-de.deb"], "./usr/share")
    assert _member(lock.sources["wordfreq-readme"], b"same", "ignored") == b"same"


def test_word_frequencies_are_read_from_wordfreqs_format():
    packed = gzip.compress(msgpack.packb([{"format": "cB", "version": 1}, [], ["a", "b"]]))
    assert _zipf_lines(packed) == ["a\t8.99", "b\t8.99"]
    with pytest.raises(BuildError, match="not wordfreq's cB format"):
        _zipf_lines(gzip.compress(msgpack.packb([{"format": "other"}])))


def test_a_markdown_section_ends_at_the_next_heading_of_its_level():
    text = "# T\n\n## License\n\nfree\n\n### Detail\n\nmore\n\n## Next\n\nno\n"
    assert _section(text, "## License") == "## License\n\nfree\n\n### Detail\n\nmore\n"
    with pytest.raises(BuildError, match="no section"):
        _section(text, "## Missing")


# ---------------------------------------------------------------------------------------------------- the thesauri
def test_the_german_thesaurus_is_openthesaurus_converted_when_the_package_is_built(tmp_path, sources):
    folder, lock = sources
    build(tmp_path / "out", lock=lock, sources=folder, download=_offline, refresh=False)
    german = read_package(tmp_path / "out" / "de").thesaurus
    [car] = german.senses("Auto")
    assert car.words == ("Auto", "Wagen", "Kraftwagen", "fahrbarer Untersatz")  # notes in brackets taken off
    assert german.senses("Kraftwagen") == [car]
    assert german.senses("Einzelgänger") == []  # a group of one word offers no alternative
    assert german.senses("Deputat") == []  # fragments are not words


def test_a_source_pinned_when_built_is_fetched_afresh_and_its_pin_written_into_the_package(tmp_path, sources):
    """D1853: OpenThesaurus' export changes every night, so the build takes the current one and records which."""
    folder, lock = sources
    older = zipfile.ZipFile(io.BytesIO(source_files()["OpenThesaurus-Textversion.zip"]))
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("openthesaurus.txt", older.read("openthesaurus.txt").replace(b"Haus;", b"Haus;Bau;"))
        archive.writestr("LICENSE.txt", older.read("LICENSE.txt"))
    newer = buffer.getvalue()
    asked = []

    def download(url):
        asked.append(url.rsplit("/", 1)[1])
        return newer

    build(tmp_path / "out", lock=lock, sources=folder, download=download)
    assert asked == ["OpenThesaurus-Textversion.zip"]  # the pinned sources were there already
    meta = json.loads((tmp_path / "out" / "de" / "package.json").read_text())
    assert meta["sources"]["openthesaurus"] == hashlib.sha256(newer).hexdigest()
    notice = json.loads((tmp_path / "out" / "de" / "notices" / "openthesaurus.json").read_text())
    assert (notice["sha256"], notice["pinned"]) == (hashlib.sha256(newer).hexdigest(), "when built")
    assert (folder / "OpenThesaurus-Textversion.zip").read_bytes() == newer  # kept for an offline build


def test_offline_a_source_pinned_when_built_must_have_been_fetched_before(tmp_path, sources):
    folder, lock = sources
    (folder / "OpenThesaurus-Textversion.zip").unlink()
    built, failed = build(tmp_path / "out", lock=lock, sources=folder, download=_refuse, refresh=False)
    assert built == ["en"]
    assert "OpenThesaurus-Textversion.zip" in failed["de"]


def test_a_source_pinned_when_built_has_a_largest_size(tmp_path, sources):
    folder, lock = sources
    _, failed = build(tmp_path / "out", lock=lock, sources=folder, download=lambda url: b"x" * 100_001)
    assert "OpenThesaurus-Textversion.zip is larger than 100000 bytes" in failed["de"]


def test_a_download_that_fails_names_the_source(tmp_path, sources):
    folder, lock = sources
    _, failed = build(tmp_path / "out", lock=lock, sources=folder, download=_refuse)
    assert "https://example.test/OpenThesaurus-Textversion.zip" in failed["de"]


def _refuse(url):
    raise OSError("no network in this test")


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("# A thesaurus\nAuto;Wagen\n", "does not say it is OpenThesaurus"),
        ("# OpenThesaurus, all rights reserved\nAuto;Wagen\n", "not under the LGPL 2.1"),
    ],
)
def test_only_openthesaurus_under_the_lgpl_is_converted(text, message):
    with pytest.raises(_openthesaurus.NotOpenThesaurus, match=message):
        _openthesaurus.check(text)


def test_a_broken_openthesaurus_download_is_refused():
    header = "# OpenThesaurus\n# GNU Lesser General Public License version 2.1\n"
    _openthesaurus.check(header + "Auto;Wagen\n", min_groups=1)
    with pytest.raises(_openthesaurus.NotOpenThesaurus, match="1 groups of synonyms, fewer than 10000"):
        _openthesaurus.check(header + "Auto;Wagen\n")


def test_a_conversion_wn_cannot_load_is_not_built():
    with pytest.raises(BuildError, match="does not load as WordNet"):
        _wn_loads(b'<?xml version="1.0"?><LexicalResource/>')
    before = wn.config.data_directory
    _wn_loads(_openthesaurus.to_wn_lmf("Auto;Wagen\n", version="test"))
    assert wn.config.data_directory == before  # wn's own folder is left alone


def test_the_check_with_wn_leaves_no_database_open_so_windows_can_remove_it():
    """On Windows a file that is open cannot be removed: the scratch folder of the check failed to go away (D1855's
    Windows build) while ``wn`` held its database open."""
    from wn import _db

    open_before = set(_db.pool)
    _wn_loads(_openthesaurus.to_wn_lmf("Auto;Wagen\n", version="test"))
    with pytest.raises(BuildError):
        _wn_loads(b'<?xml version="1.0"?><LexicalResource/>')
    assert set(_db.pool) == open_before


def test_a_thesaurus_published_plain_is_stored_gzipped():
    lock = read_lock(source_lock(source_files()))
    plain = b"<LexicalResource/>"
    blobs = {"oewn": plain}
    assert gzip.decompress(_thesaurus({"source": "oewn"}, lock, blobs)) == plain


# ---------------------------------------------------------------------------------------------------- licences
@pytest.mark.parametrize(
    ("credit", "why"),
    [
        ({"source": "x", "licence": "MIT", "commercial_use": False}, "does not allow commercial use"),
        ({"source": "x", "licence": "MIT"}, "does not allow commercial use"),
        ({"source": "x", "licence": "CC-BY-NC-SA-4.0", "commercial_use": True}, "limits its use"),
        ({"source": "x", "licence": "free for non-commercial use", "commercial_use": True}, "limits its use"),
        ({"source": "x", "licence": "for educational purposes", "commercial_use": True}, "limits its use"),
        ({"source": "DeReWo 2012", "licence": "own", "commercial_use": True}, "forbid commercial use"),
        ({"source": "SUBTLEX-DE", "licence": "own", "commercial_use": True}, "forbid commercial use"),
        ({"source": "Leipzig Wortschatz", "licence": "CC BY", "commercial_use": True}, "forbid commercial use"),
    ],
)
def test_data_that_forbids_commercial_use_is_refused(credit, why):
    assert why in _licences.refusal(credit)


def test_open_licences_are_shipped():
    for licence in ("GPL-2.0-or-later", "LGPL-2.1-or-later", "CC-BY-4.0", "CC-BY-SA-4.0 (data), credits to SUBTLEX"):
        assert _licences.refusal({"source": "wordfreq", "licence": licence, "commercial_use": True}) is None


def test_a_package_with_a_refused_source_is_not_built(tmp_path, sources):
    folder, _ = sources
    data = json.loads(source_lock(source_files()))
    data["sources"][0]["credit"]["licence"] = "CC-BY-NC-4.0"
    built, failed = build(
        tmp_path / "out", lock=read_lock(json.dumps(data)), sources=folder, download=_offline, refresh=False
    )
    assert built == ["en"]
    assert "not shipped: igerman98: its licence 'CC-BY-NC-4.0' limits its use" in failed["de"]


def test_a_part_without_a_credit_is_not_in_the_lock():
    data = json.loads(source_lock(source_files()))
    del data["sources"][0]["credit"]
    with pytest.raises(ValueError, match="'igerman98', which has no credit for its notice"):
        read_lock(json.dumps(data))
