"""The test bench of language detectors (E17.2, D1848, D1856): sentence files, the score of every detector, and the
exit status the CI job checks. Run here on the small test packages and sentence files of their words."""

from __future__ import annotations

import pytest

from claudia_language.bench import EXAMPLES, main, parse_sentences, score
from claudia_language.detect import ClaudiaDetector
from claudia_language.package import read_languages
from claudia_language.testing import write_packages

_GOOD = "de\tmeine/de neue/de Adress/de ist/de\nen\tmy/en adress/en is/en\n"


@pytest.fixture
def folder(tmp_path):
    return write_packages(tmp_path / "languages")


def _run(*argv):
    said: list[str] = []
    status = main([str(a) for a in argv], say=said.append)
    return status, said


def test_a_sentence_file_gives_each_marked_part_its_right_language():
    [sentence] = parse_sentences(["# a comment", "", "de\t„Na/de dann“,/de 3 bye/en Москва/-"], "x.txt")
    assert sentence.text == "„Na dann“, 3 bye Москва"
    assert sentence.stated == "de"
    assert [(sentence.text[a:b], lang) for a, b, lang in sentence.answers] == [
        ("„Na", "de"),
        ("dann“,", "de"),
        ("bye", "en"),
        ("Москва", None),
    ]
    assert parse_sentences(["-\tthe/en"], "x.txt")[0].stated is None


def test_a_line_without_its_tab_is_named():
    with pytest.raises(ValueError, match=r"x.txt: line 2 has no tab"):
        parse_sentences(["# ok", "de meine/de"], "x.txt")


def test_a_detector_is_scored_word_by_word_and_its_misses_are_kept(folder):
    sentences = parse_sentences(["de\tmeine/de car/de ist/de 3 Haus"], "x.txt")  # an unmarked word is not scored
    result = score(ClaudiaDetector(), sentences, read_languages(folder))
    assert (result.right, result.total) == (2, 3)
    assert result.misses == [("meine car ist 3 Haus", "car", "de", "en")]


def test_one_command_scores_every_detector_on_every_file(folder, tmp_path):
    (tmp_path / EXAMPLES).write_text(_GOOD, encoding="utf-8")
    (tmp_path / "more.txt").write_text("de\tmeine/de car/de\n", encoding="utf-8")
    status, said = _run(folder, "--sentences", tmp_path / EXAMPLES, tmp_path / "more.txt", "--misses")
    assert status == 0
    table = "\n".join(said)
    assert "e17-2-examples" in said[1] and "more" in said[1]
    for name in ("claudia 1", "stated 1", "dictionary 1", "letters 1"):
        assert name in table
    assert next(line for line in said if line.startswith("claudia 1")).split()[2:4] == ["7/7", "100.0%"]
    assert "    'car': en, not de  (meine car)" in said


def test_the_bench_fails_when_claudia_misses_an_example_of_the_story(folder, tmp_path):
    (tmp_path / EXAMPLES).write_text("de\tmeine/de car/de\n", encoding="utf-8")
    status, said = _run(folder, "--sentences", tmp_path / EXAMPLES)
    assert status == 1
    assert said[-1] == f"claudia gets a word of {EXAMPLES} wrong: E17.2's examples do not hold"


def test_detectors_from_a_folder_are_scored_and_only_some_can_be_asked_for(folder, tmp_path):
    detectors = tmp_path / "detectors"
    detectors.mkdir()
    (detectors / "mine.py").write_text(
        "from claudia_language.detect import ClaudiaDetector, Weights\n\n"
        "class Mine(ClaudiaDetector):\n    name, version, weights = 'mine', '2', Weights(letters=0.0)\n",
        encoding="utf-8",
    )
    (detectors / "broken.py").write_text("raise ValueError('no')\n", encoding="utf-8")
    (tmp_path / "s.txt").write_text(_GOOD, encoding="utf-8")
    status, said = _run(folder, "--detectors", detectors, "--only", "mine,claudia", "--sentences", tmp_path / "s.txt")
    assert status == 0
    assert said[0] == "left out: broken.py: ValueError: no"
    assert [line.split()[0] for line in said[3:]] == ["mine", "claudia"]
    status, said = _run(folder, "--only", "nobody")
    assert status == 1
    assert said == ["no detector named nobody; there are claudia, stated, dictionary, letters"]


def test_the_bench_runs_its_own_sentences_when_none_are_named(folder):
    status, said = _run(folder, "--only", "stated")
    assert "e17-2-examples" in said[1] and "mixed" in said[1] and "single-words" in said[1]
    assert status == 0  # claudia is not asked for, so the examples are not held against it


def test_without_packages_the_bench_says_so(tmp_path):
    assert _run(tmp_path) == (1, [f"no language packages in {tmp_path}"])
