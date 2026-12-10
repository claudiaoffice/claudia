"""Reading language packages (E17.9, ``specs/server/language-packages.feature``): what a server with the German and
the English package answers offline, and that a missing or damaged package leaves out only its language."""

from __future__ import annotations

import json
import shutil
import threading

import pytest

from claudia_language import PackageError, read_languages, read_package
from claudia_language.testing import write_package, write_packages


@pytest.fixture(params=[False, True], ids=["read-at-once", "read-on-first-use"])
def languages(tmp_path, request):
    """Both packages, read at once (as the build reads a package back) and on first use (as a server reads them,
    D1855): every question is answered the same either way."""
    return read_languages(write_packages(tmp_path), on_first_use=request.param)


def test_a_server_with_both_packages_answers_spelling_questions(languages):
    german = languages.dictionary_for("de")
    assert german.is_right("Adresse")
    assert not german.is_right("Adress")
    assert german.alternatives("Adress")[0] == "Adresse"
    english = languages.dictionary_for("en")
    assert english.is_right("address")
    assert not english.is_right("adress")


def test_inflected_forms_and_their_stems(languages):
    english = languages.dictionary_for("en-GB")
    assert english.is_right("houses")
    assert english.stems("houses") == ["house"]
    assert english.stems("hosues") == []


def test_claudias_additions_are_merged_into_the_dictionary(languages):
    german = languages.dictionary_for("de")
    assert german.is_right("Klimaticket")
    assert german.is_right("Klimatickets")  # an addition inflects with the base's flags


def test_the_forbidden_list_takes_a_word_out(languages):
    english = languages.dictionary_for("en-GB")
    assert not english.is_right("alright")
    assert "alright" not in english.alternatives("alrigt")


def test_the_dictionary_knows_a_regional_english_and_plain_en_is_british(languages):
    assert languages.dictionary_for("en-GB").is_right("colour")
    assert not languages.dictionary_for("en-GB").is_right("color")
    assert languages.dictionary_for("en-US").is_right("color")
    assert languages.dictionary_for("en") is languages.dictionary_for("en-GB")  # D1852


def test_a_region_without_its_own_dictionary_uses_the_languages_first(languages):
    assert languages.dictionary_for("de-AT") is languages.dictionary_for("de-DE")


def test_thesaurus_and_frequencies_answer_offline(languages):
    german = languages.package_for("de")
    assert any("Wagen" in sense.words for sense in german.thesaurus.senses("Auto"))
    english = languages.package_for("en")
    [car] = english.thesaurus.senses("car")
    assert car.words == ("car", "automobile")
    assert car.gloss == "a motor vehicle with four wheels"
    assert english.thesaurus.senses("Car") == [car]
    assert english.thesaurus.senses("bicycle") == []
    assert german.frequencies.zipf("Haus") > german.frequencies.zipf("Hausflur")
    assert german.frequencies.zipf("Fahrrad") is None
    assert english.frequencies.zipf("The") == 7.7


def test_word_lists_by_name(languages):
    english = languages.package_for("en")
    assert english.word_lists.names() == ("conjunctions",)
    assert "but" in english.word_lists.words("conjunctions")
    assert english.word_lists.words("fillers") == frozenset()


def test_words_are_split_by_the_unicode_word_rules(languages):
    text = "Die Straßenbahn fährt 1.000 m, schick's per E-Mail."
    segments = languages.package_for("de").splitter.split(text)
    words = [text[s.start : s.end] for s in segments if s.kind == "word"]
    assert words == ["Die", "Straßenbahn", "fährt", "m", "schick's", "per", "E", "Mail"]
    assert [text[s.start : s.end] for s in segments if s.kind == "number"] == ["1.000"]
    assert "".join(text[s.start : s.end] for s in segments) == text
    assert all(a.end == b.start for a, b in zip(segments, segments[1:], strict=False))


def test_the_package_says_what_it_is_and_where_its_data_comes_from(languages):
    english = languages.package_for("en")
    assert (english.tag, english.name) == ("en", "English")
    assert english.hyphenation == {"en-GB": "en-GB", "en-US": "en-US"}
    assert {n.source for n in english.notices} == {"SCOWL", "Open English WordNet"}
    assert all(n.commercial_use for n in english.notices)


def test_taking_a_package_away_leaves_out_its_language_and_nothing_else(tmp_path):
    write_package(tmp_path, "de")
    languages = read_languages(tmp_path)
    assert languages.tags == ("de",)
    assert languages.dictionary_for("de").is_right("Adresse")
    assert languages.package_for("en") is None
    assert languages.dictionary_for("en-GB") is None
    assert languages.missing("en-GB") == "no language package for en"
    assert languages.missing("de") is None
    assert languages.missing("not a tag!") == "'not a tag!' is not a language tag"
    assert languages.left_out == ()


def test_a_folder_that_does_not_exist_has_no_languages(tmp_path):
    assert read_languages(tmp_path / "nowhere").tags == ()


def test_not_a_language_tag_has_no_package(languages):
    assert languages.package_for("not a tag!") is None


def test_a_damaged_dictionary_leaves_out_its_package_and_says_why(tmp_path):
    write_packages(tmp_path)
    (tmp_path / "en" / "dictionary" / "en-GB.aff").write_bytes(b"SFX S Y 9\nSFX S\n")
    languages = read_languages(tmp_path)
    assert languages.tags == ("de",)
    [(name, why)] = languages.left_out
    assert name == "en"
    assert why.startswith("dictionary/en-GB could not be read")


def _break(folder, path, content):
    target = folder / path
    if content is None:
        target.unlink()
    else:
        target.write_text(content, encoding="utf-8")


def _meta(folder, **changes):
    meta = json.loads((folder / "package.json").read_text())
    meta.update(changes)
    return json.dumps(meta)


@pytest.mark.parametrize(
    ("damage", "reason"),
    [
        (lambda f: _break(f, "package.json", None), "package.json is missing"),
        (lambda f: _break(f, "package.json", "{"), "package.json is not JSON"),
        (lambda f: _break(f, "package.json", "[]"), "package.json is not a JSON object"),
        (lambda f: _break(f, "package.json", _meta(f, format=2)), "package format 2 is not known"),
        (lambda f: _break(f, "package.json", _meta(f, tag="nl")), "package.json says 'nl', but the folder is 'de'"),
        (lambda f: _break(f, "package.json", _meta(f, tag="")), "'tag' is missing"),
        (lambda f: _break(f, "package.json", _meta(f, tag="!!")), "package.json: '!!' is not a language tag"),
        (lambda f: _break(f, "package.json", _meta(f, dictionaries=[])), "'dictionaries' must name at least one"),
        (lambda f: _break(f, "package.json", _meta(f, dictionaries=["en-GB"])), "dictionary 'en-GB' is not of"),
        (lambda f: _break(f, "package.json", _meta(f, dictionaries=["de-AT"])), "dictionary/de-AT.aff is missing"),
        (lambda f: _break(f, "package.json", _meta(f, hyphenation=["de"])), "'hyphenation' must map"),
        (lambda f: _break(f, "notices/igerman98.json", '{"source": "x"}'), "'commercial_use' must be true or false"),
        (lambda f: _break(f, "frequencies.tsv", "Haus\tviel\n"), "frequencies.tsv could not be read: frequencies.tsv"),
        (lambda f: _break(f, "thesaurus.xml", "<LexicalResource/>"), "thesaurus.xml could not be read: thesaurus.xml"),
        (lambda f: _break(f, "thesaurus.xml", "<Lexi"), "thesaurus.xml could not be read"),
        (lambda f: _break(f, "dictionary/de-DE.dic", None), "dictionary/de-DE.dic is missing"),
    ],
)
def test_what_makes_a_package_unusable_is_named(tmp_path, damage, reason):
    folder = write_package(tmp_path, "de")
    damage(folder)
    with pytest.raises(PackageError, match=None) as caught:
        read_package(folder)
    assert reason in str(caught.value)


def test_a_package_without_notices_is_not_used(tmp_path):
    folder = write_package(tmp_path, "de")
    for path in (folder / "notices").iterdir():
        path.unlink()
    with pytest.raises(PackageError, match="every source of a package needs its notice"):
        read_package(folder)


def test_a_package_without_optional_parts_still_answers_spelling(tmp_path):
    folder = write_package(tmp_path, "de")
    for name in ("thesaurus.xml", "frequencies.tsv", "dictionary/additions.dic"):
        (folder / name).unlink()
    for path in (folder / "lists").iterdir():
        path.unlink()
    package = read_package(folder)
    assert package.dictionary().is_right("Adresse")
    assert not package.dictionary().is_right("Klimaticket")
    assert package.thesaurus.senses("Auto") == []
    assert package.frequencies.zipf("Haus") is None
    assert package.word_lists.names() == ()


def test_hidden_folders_are_not_packages(tmp_path):
    write_package(tmp_path, "de")
    (tmp_path / ".partial").mkdir()
    (tmp_path / "README").write_text("not a folder")
    languages = read_languages(tmp_path)
    assert languages.tags == ("de",)
    assert languages.left_out == ()


def test_a_dic_file_without_its_count_line_is_read_all_the_same(tmp_path):
    folder = write_package(tmp_path, "de")
    dic = folder / "dictionary" / "de-DE.dic"
    dic.write_text(dic.read_text().split("\n", 1)[1], encoding="utf-8")
    assert read_package(folder).dictionary("de-DE").is_right("Hausflur")


def test_a_third_language_is_a_folder_not_code(tmp_path):
    """Nothing in the code is specific to German or English (D1846): a package for Dutch, built the same way, is read
    and answers like the others."""
    write_packages(tmp_path)
    dutch = tmp_path / "nl"
    shutil.copytree(tmp_path / "de", dutch)
    meta = json.loads((dutch / "package.json").read_text())
    meta |= {"tag": "nl", "name": "Dutch", "dictionaries": ["nl-NL"], "hyphenation": {"nl-NL": "nl"}}
    (dutch / "package.json").write_text(json.dumps(meta))
    for suffix in (".aff", ".dic"):
        (dutch / "dictionary" / f"de-DE{suffix}").rename(dutch / "dictionary" / f"nl-NL{suffix}")
    (dutch / "dictionary" / "nl-NL.dic").write_text("2\nadres\nhuis\n", encoding="utf-8")
    languages = read_languages(tmp_path)
    assert languages.tags == ("de", "en", "nl")
    assert languages.dictionary_for("nl").is_right("adres")
    assert not languages.dictionary_for("nl").is_right("Adresse")


def test_a_server_reads_a_packages_data_the_first_time_it_is_asked(tmp_path, monkeypatch):
    """A server checks a package at start and reads its dictionary, thesaurus and frequencies on the first question
    (D1855), so a desktop app's server does not wait for them."""
    read = []
    from claudia_language import _hunspell

    real = _hunspell.HunspellDictionary.__init__

    def counting(self, *args, **kwargs):
        read.append(args[0].name)
        real(self, *args, **kwargs)

    monkeypatch.setattr(_hunspell.HunspellDictionary, "__init__", counting)
    package = read_package(write_package(tmp_path, "de"), on_first_use=True)
    assert read == []
    assert package.dictionary().is_right("Adresse")
    assert package.dictionary().is_right("Haus")
    assert read == ["de-DE"]  # once, not on every question


def test_a_damaged_file_read_on_first_use_is_named_on_every_question(tmp_path):
    write_packages(tmp_path)
    (tmp_path / "en" / "dictionary" / "en-GB.aff").write_bytes(b"SFX S Y 9\nSFX S\n")
    (tmp_path / "en" / "thesaurus.xml").write_text("<Lexi", encoding="utf-8")
    (tmp_path / "en" / "frequencies.tsv").write_text("the\tmany\n", encoding="utf-8")
    languages = read_languages(tmp_path, on_first_use=True)
    assert languages.tags == ("de", "en")  # the files are there; what is in them is read later
    english = languages.package_for("en")
    for _ in range(2):
        with pytest.raises(PackageError, match="dictionary/en-GB could not be read"):
            english.dictionary("en-GB").is_right("colour")
    with pytest.raises(PackageError, match="thesaurus.xml could not be read"):
        english.thesaurus.senses("car")
    with pytest.raises(PackageError, match="frequencies.tsv could not be read"):
        english.frequencies.zipf("the")
    assert english.dictionary("en-US").is_right("color")  # the other dictionary is fine
    assert languages.dictionary_for("de").is_right("Adresse")


def test_a_part_asked_from_two_threads_at_once_is_read_once(tmp_path, monkeypatch):
    from claudia_language import _wordnet

    started, go, read = threading.Event(), threading.Event(), []
    real = _wordnet.WordNetThesaurus.__init__

    def slow(self, *args, **kwargs):
        read.append(1)
        started.set()
        go.wait(5)
        real(self, *args, **kwargs)

    monkeypatch.setattr(_wordnet.WordNetThesaurus, "__init__", slow)
    thesaurus = read_package(write_package(tmp_path, "en"), on_first_use=True).thesaurus
    answers = []
    threads = [threading.Thread(target=lambda: answers.append(thesaurus.senses("car"))) for _ in range(2)]
    threads[0].start()
    started.wait(5)
    threads[1].start()
    go.set()
    for thread in threads:
        thread.join(5)
    assert read == [1]
    assert answers[0] == answers[1] != []


def test_a_file_that_could_not_be_read_for_a_passing_reason_is_read_again_on_the_next_question(tmp_path, monkeypatch):
    """PERF-30: an OSError on the first read (a disk busy, a file locked for a moment) was kept and raised for every
    later question, until the server was restarted. Only a damaged file is kept as an error; others are tried again."""
    from claudia_language import _hunspell

    real = _hunspell.HunspellDictionary.__init__
    tries = []

    def flaky(self, *args, **kwargs):
        tries.append(args[0].name)
        if len(tries) == 1:
            raise OSError("the disk was busy")
        real(self, *args, **kwargs)

    monkeypatch.setattr(_hunspell.HunspellDictionary, "__init__", flaky)
    package = read_package(write_package(tmp_path, "de"), on_first_use=True)
    with pytest.raises(PackageError, match="dictionary/de-DE could not be read: the disk was busy"):
        package.dictionary().is_right("Adresse")
    assert package.dictionary().is_right("Adresse")
    assert tries == ["de-DE", "de-DE"]
