"""The language detector (E17.2, D1843, D1848, D1856; ``specs/server/language-detector.feature``) on the small test
packages: what every detector is held to, the first detector, the simple ones it is measured against, detectors from
a folder, and the letter patterns. The story's examples on the real packages are the test bench's (``bench.py``)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from claudia_language import PackageError, read_languages, read_package
from claudia_language._hunspell import dictionary_words
from claudia_language._letters import LETTERS_FILE, LetterModel, count_letters, triples, write_letters
from claudia_language.detect import (
    NO_LANGUAGE,
    ClaudiaDetector,
    Stated,
    Weights,
    WordLanguage,
    builtin_detectors,
    load_detectors,
    read_words,
)
from claudia_language.testing import write_package, write_packages


@pytest.fixture
def languages(tmp_path):
    return read_languages(write_packages(tmp_path), on_first_use=True)


def _said(detection, text):
    return [(text[w.start : w.end], w.language) for w in detection.words]


def _read(text, languages, base=None, spans=(), detector=None):
    return read_words(text, Stated(base, tuple(spans)), languages, detector or ClaudiaDetector())


# ------------------------------------------------------------------------------------------------- the first detector
def test_a_misspelled_word_takes_the_language_of_its_sentence(languages):
    text = "meine neue Adress ist"
    assert _said(_read(text, languages, "de"), text) == [
        ("meine", "de"),
        ("neue", "de"),
        ("Adress", "de"),
        ("ist", "de"),
    ]
    text = "my adress is"
    assert _said(_read(text, languages, "en"), text) == [("my", "en"), ("adress", "en"), ("is", "en")]


def test_words_of_another_language_inside_a_sentence_are_in_that_language(languages):
    text = "meine neue car ist"
    assert _said(_read(text, languages, "de"), text)[2] == ("car", "en")


def test_a_word_right_in_both_languages_keeps_the_stated_language(languages):
    for base in ("de", "en"):
        detection = _read("Hand also", languages, base)
        assert [w.language for w in detection.words] == [base, base]


def test_every_word_has_a_language_and_a_confidence_and_numbers_and_punctuation_are_not_words(languages):
    text = "meine 3 Autos, nicht mehr."
    detection = _read(text, languages, "de")
    assert [text[w.start : w.end] for w in detection.words] == ["meine", "Autos", "nicht", "mehr"]
    assert all(w.language == "de" and 0 <= w.confidence <= 1 for w in detection.words)
    assert detection.detector == "claudia 2"


def test_words_stated_as_no_language_are_never_given_one(languages):
    text = "meine ls la ist"
    detection = _read(text, languages, "de", [(6, 11, NO_LANGUAGE)])
    assert _said(detection, text) == [("meine", "de"), ("ls", None), ("la", None), ("ist", "de")]
    assert [w.confidence for w in detection.words][1:3] == [1.0, 1.0]


def test_the_most_specific_stated_language_is_the_starting_point(languages):
    stated = Stated("de", ((0, 20, "en"), (5, 9, "de")))
    assert stated.at(5, 9) == "de"
    assert stated.at(0, 4) == "en"
    assert stated.at(25, 30) == "de"
    assert stated.tags() == ("de", "en")
    assert Stated().at(0, 1) is None
    assert Stated("de", ((0, 2, NO_LANGUAGE),)).tags() == ("de",)


def test_a_stated_tag_that_is_no_language_tag_states_nothing():
    from claudia_language._detection import primary

    assert [primary(t) for t in ("de-AT", "!!", None, NO_LANGUAGE)] == ["de", None, None, None]


def test_a_word_without_letters_fits_every_script():
    from claudia_language._evidence import script_share

    assert script_share("42", ("Latn",)) == 1.0
    assert script_share("Mосква", ("Latn",)) == pytest.approx(1 / 6)


def test_a_package_without_letters_is_scored_by_dictionary_and_neighbours(tmp_path):
    write_packages(tmp_path)
    (tmp_path / "en" / LETTERS_FILE).unlink()
    text = "meine neue (car) ist"  # with no letters to lean on, it takes a break to switch for one word
    assert _said(_read(text, read_languages(tmp_path), "de"), text)[2] == ("car", "en")


def test_a_text_with_no_language_stated_is_read_by_its_words(languages):
    text = "the house is"
    assert {lang for _, lang in _said(_read(text, languages), text)} == {"en"}


def test_a_word_of_a_script_no_language_uses_has_none(languages):
    text = "meine Москва ist"
    detection = _read(text, languages, "de")
    assert _said(detection, text) == [("meine", "de"), ("Москва", None), ("ist", "de")]


def test_a_language_without_a_package_is_not_guessed_and_is_named(tmp_path):
    write_package(tmp_path, "de")
    languages = read_languages(tmp_path)
    detection = _read("my adress is", languages, "en-GB")
    # nor given to German for want of another choice: spelling glasses would gloss every word (spelling-glasses.feature)
    assert [w.language for w in detection.words] == [None, None, None]
    assert detection.missing == ("en",)
    # a German clause in it is still German, on its dictionary's words
    text = "my adress: meine neue Adresse ist"
    assert [language for _, language in _said(_read(text, languages, "en-GB"), text)] == [None] * 2 + ["de"] * 4


def test_the_same_text_gives_the_same_answer_every_time(languages):
    text = "meine neue car ist the house"
    assert _read(text, languages, "de") == _read(text, languages, "de")


def test_a_server_without_packages_gives_no_word_a_language(tmp_path):
    detection = _read("meine neue", read_languages(tmp_path))
    assert [w.language for w in detection.words] == [None, None]


def test_a_variant_is_a_subclass_with_other_weights(languages):
    """Comparing approaches is the point of D1848: a variant changes the weights and nothing else."""

    class NeverSwitch(ClaudiaDetector):
        name, version, weights = "never-switch", "1", Weights(switch=-100.0, switch_at_break=-100.0)

    text = "meine neue car ist"
    assert _said(_read(text, languages, "de", detector=NeverSwitch()), text)[2] == ("car", "de")
    assert _read(text, languages, "de", detector=NeverSwitch()).detector == "never-switch 1"


# ---------------------------------------------------------------------------------- what every detector is held to
class _Wrong:
    name, version = "wrong", "1"

    def __init__(self, answer):
        self.answer = answer

    def detect(self, text, words, stated, languages):
        return self.answer(words)


def test_a_detector_that_does_not_answer_once_per_word_is_refused(languages):
    with pytest.raises(ValueError, match="did not answer once per word"):
        _read("meine neue", languages, "de", detector=_Wrong(lambda words: []))


def test_no_detector_gives_a_word_a_language_without_a_package_or_one_stated_as_none(languages):
    wrong = _Wrong(lambda words: [WordLanguage(w.start, w.end, "fr", 0.9) for w in words])
    assert [w.language for w in _read("meine neue", languages, "de", detector=wrong).words] == [None, None]
    always = _Wrong(lambda words: [WordLanguage(w.start, w.end, "de", 0.9) for w in words])
    detection = _read("meine neue", languages, "de", [(0, 5, NO_LANGUAGE)], detector=always)
    assert [w.language for w in detection.words] == [None, "de"]


# ------------------------------------------------------------------------------------ the simple detectors to compare
def test_the_builtin_detectors_are_claudia_and_three_simple_ones(languages):
    assert list(builtin_detectors()) == ["claudia", "stated", "dictionary", "letters"]


def test_the_stated_detector_gives_every_word_the_stated_language(languages):
    detector = builtin_detectors()["stated"]
    assert [w.language for w in _read("my car", languages, "de", detector=detector).words] == ["de", "de"]
    assert [w.language for w in _read("my car", languages, None, detector=detector).words] == [None, None]


def test_the_dictionary_detector_trusts_a_word_one_dictionary_has(languages):
    detector = builtin_detectors()["dictionary"]
    text = "meine car Hand Adress"
    detection = _read(text, languages, "de", detector=detector)
    assert _said(detection, text) == [("meine", "de"), ("car", "en"), ("Hand", "de"), ("Adress", "de")]
    assert _said(_read("Hand xyz", languages, None, detector=detector), "Hand xyz") == [("Hand", "de"), ("xyz", None)]


def test_the_letters_detector_goes_by_letters_alone(languages, tmp_path):
    detector = builtin_detectors()["letters"]
    detection = _read("Hausflur automobile", languages, None, detector=detector)
    assert [w.language for w in detection.words] == ["de", "en"]
    assert all(0.5 <= w.confidence <= 1 for w in detection.words)
    (tmp_path / "bare").mkdir()
    folder = write_package(tmp_path / "bare", "de")
    (folder / LETTERS_FILE).unlink()
    assert _read("Haus", read_languages(tmp_path / "bare"), None, detector=detector).words[0].language is None


# --------------------------------------------------------------------------------------------- detectors in a folder
_VARIANT = """
from claudia_language.detect import ClaudiaDetector, Weights

class Sticky(ClaudiaDetector):
    name, version, weights = "claudia-sticky", "1", Weights(switch=-6.0)
"""


def test_a_detector_is_a_class_in_a_python_file_of_a_folder(tmp_path, languages):
    (tmp_path / "variants.py").write_text(_VARIANT, encoding="utf-8")
    detectors, left_out = load_detectors(tmp_path)
    assert list(detectors) == ["claudia", "stated", "dictionary", "letters", "claudia-sticky"]
    assert left_out == ()
    assert _read("meine neue", languages, "de", detector=detectors["claudia-sticky"]).detector == "claudia-sticky 1"


def test_a_detector_file_that_cannot_be_loaded_is_left_out_and_named(tmp_path):
    (tmp_path / "broken.py").write_text("raise RuntimeError('half written')\n", encoding="utf-8")
    (tmp_path / "empty.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "taken.py").write_text(
        "class Again:\n    name, version = 'claudia', '9'\n    def detect(self, *a):\n        return []\n", "utf-8"
    )
    (tmp_path / "_helper.py").write_text("raise RuntimeError('never loaded')\n", encoding="utf-8")
    (tmp_path / "notes.txt").write_text("not a detector", encoding="utf-8")
    detectors, left_out = load_detectors(tmp_path)
    assert list(detectors) == ["claudia", "stated", "dictionary", "letters"]
    assert dict(left_out) == {
        "broken.py": "RuntimeError: half written",
        "empty.py": "ImportError: it defines no detector (a class with name, version and detect)",
        "taken.py": "the name 'claudia' is taken already",
    }


def test_no_folder_or_a_missing_one_gives_the_builtin_detectors(tmp_path):
    assert list(load_detectors(None)[0]) == list(load_detectors(tmp_path / "missing")[0]) == list(builtin_detectors())


# --------------------------------------------------------------------------------------------------- letter patterns
def test_letter_triples_mark_the_ends_of_a_word():
    assert triples("Haus") == ["^ha", "hau", "aus", "us$"]
    assert count_letters(["Haus", "aus", "3", ""])["aus"] == 2


def test_letter_patterns_are_written_and_read_back(tmp_path):
    counts = count_letters(["Haus", "Maus", "Hausflur"])
    write_letters(tmp_path / LETTERS_FILE, counts, least=2)
    model = LetterModel.read(tmp_path / LETTERS_FILE)
    assert model.score("Haus") > model.score("xyz")
    text = (tmp_path / LETTERS_FILE).read_text(encoding="utf-8")
    assert "\naus\t3\n" in text and "\nhau\t2\n" in text and "flu" not in text  # seen once: left out with least=2
    (tmp_path / "bad.tsv").write_text("hau\tthree\n", encoding="utf-8")
    with pytest.raises(ValueError, match="line 1 is not a letter triple and a count"):
        LetterModel.read(tmp_path / "bad.tsv")


def test_a_package_names_its_scripts_and_carries_its_letters(tmp_path):
    package = read_package(write_package(tmp_path, "de"))
    assert package.scripts == ("Latn",)
    assert package.letters is not None and package.letters.score("Haus") > package.letters.score("qzx")


def test_a_package_without_letters_or_scripts_is_read_all_the_same(tmp_path):
    folder = write_package(tmp_path, "de")
    (folder / LETTERS_FILE).unlink()
    meta = json.loads((folder / "package.json").read_text(encoding="utf-8"))
    del meta["scripts"]
    (folder / "package.json").write_text(json.dumps(meta), encoding="utf-8")
    package = read_package(folder)
    assert (package.letters, package.scripts) == (None, ("Latn",))


@pytest.mark.parametrize("scripts", [[], "Latn", [""], [3]])
def test_scripts_that_are_not_a_list_of_names_make_a_package_unusable(tmp_path, scripts):
    folder = write_package(tmp_path, "de")
    meta = json.loads((folder / "package.json").read_text(encoding="utf-8"))
    meta["scripts"] = scripts
    (folder / "package.json").write_text(json.dumps(meta), encoding="utf-8")
    with pytest.raises(PackageError, match="'scripts' must name the scripts"):
        read_package(folder)


def test_the_words_of_a_dic_file_are_read_without_their_flags(tmp_path):
    stem = tmp_path / "xx"
    Path(f"{stem}.aff").write_text("SET UTF-8\n", encoding="utf-8")
    Path(f"{stem}.dic").write_text("4\nHaus/S\n\tcomment\nMaus po:noun\nA\\/B/X\nGarten\n", encoding="utf-8")
    assert dictionary_words(stem) == ["Haus", "Maus", "A\\/B", "Garten"]
    Path(f"{stem}.dic").write_text("Haus/S\n", encoding="utf-8")  # no count line: read all the same
    assert dictionary_words(stem) == ["Haus"]
