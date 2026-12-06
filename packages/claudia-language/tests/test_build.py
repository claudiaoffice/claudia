"""Building the language packages (E17.9, ``specs/server/language-packages.feature``, "building the packages"): one
command builds German and English from pinned sources, offline in these tests, and a source that is not the pinned
file is not built into a package."""

from __future__ import annotations

import gzip
import json
import shutil
from importlib import resources

import msgpack
import pytest

from claudia_language import read_languages, read_package
from claudia_language.build import BuildError, _deb_data, _member, _section, _zipf_lines, build, main, read_lock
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
    built, failed = build(tmp_path / "out", lock=lock, sources=folder, download=_offline)
    assert (built, failed) == (["de", "en"], {})
    languages = read_languages(tmp_path / "out")
    assert languages.tags == ("de", "en")
    assert languages.left_out == ()
    german = languages.package_for("de")
    assert german.dictionary().is_right("Adresse")
    assert german.frequencies.zipf("Haus") == 5.41
    assert german.word_lists.words("conjunctions") >= {"und", "oder", "weil"}
    assert {n.source for n in german.notices} == {"igerman98", "wordfreq", "Claudia"}
    assert {n.source for n in languages.package_for("en").notices} == {
        "SCOWL (en_GB-ise)",
        "SCOWL (en_US)",
        "wordfreq",
        "Claudia",
    }
    assert languages.dictionary_for("en-US").is_right("color")
    assert not (tmp_path / "out" / ".partial").exists()


def test_the_notices_carry_the_sources_own_words(tmp_path, sources):
    folder, lock = sources
    build(tmp_path / "out", lock=lock, sources=folder, download=_offline)
    german = read_package(tmp_path / "out" / "de")
    texts = {n.source: n.text for n in german.notices}
    assert texts["igerman98"] == "igerman98: GPL-2+\n"
    assert texts["wordfreq"].startswith("## License\n")
    assert "SUBTLEX" in texts["wordfreq"]
    assert "## Citations" not in texts["wordfreq"]
    meta = json.loads((tmp_path / "out" / "de" / "package.json").read_text())
    assert set(meta["sources"]) == {"igerman98", "wordfreq-de", "wordfreq-readme"}


def test_claudias_additions_are_built_into_the_package(tmp_path, sources):
    folder, lock = sources
    build(tmp_path / "out", lock=lock, sources=folder, download=_offline)
    german = read_package(tmp_path / "out" / "de").dictionary()
    assert german.is_right("Chatbot")  # not in the base, in data/de/additions.dic


def test_the_forbidden_list_takes_a_word_out_of_the_built_dictionary(tmp_path, sources):
    folder, lock = sources
    data = tmp_path / "data"
    shutil.copytree(str(resources.files("claudia_language").joinpath("data")), data)
    (data / "en" / "forbidden.txt").write_text("alright\n", encoding="utf-8")
    build(tmp_path / "out", lock=lock, sources=folder, download=_offline, data=data)
    english = read_package(tmp_path / "out" / "en").dictionary("en-GB")
    assert english.is_right("address")
    assert not english.is_right("alright")


def test_a_source_that_differs_from_its_pin_is_not_built_into_a_package(tmp_path, sources):
    folder, lock = sources
    (folder / "wordfreq-large_en.msgpack.gz").write_bytes(b"something else")
    built, failed = build(tmp_path / "out", lock=lock, sources=folder, download=lambda url: b"something else")
    assert built == ["de"]
    assert "wordfreq-large_en.msgpack.gz" in failed["en"]
    assert not (tmp_path / "out" / "en").exists()


def test_a_failed_build_leaves_the_earlier_package_as_it_was(tmp_path, sources):
    folder, lock = sources
    build(tmp_path / "out", lock=lock, sources=folder, download=_offline)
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
    build(tmp_path / "out", lock=lock, download=_offline)  # all there: nothing fetched again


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
    assert all(s.file.url.startswith("https://") for s in lock.sources.values())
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
        _member(zipped, source_files()["hunspell-en_GB-ise.zip"], "nothing.aff")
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
