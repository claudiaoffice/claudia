"""carried_over (D2023): what a kept file said of the old words of a paragraph, carried over to the new words, word by
word."""

from __future__ import annotations

from claudia_office_io import UNKNOWN, carried_over
from claudia_office_io.retyped import _MATCHED_WHOLE


def _looks(before: str, after: str, old: list) -> str:
    return "".join(carried_over(before, after, old, "?"))


def test_a_word_left_as_it_was_keeps_what_it_had_and_one_typed_in_takes_the_one_before_it():
    assert _looks("ab cd", "ab xy cd", list("AAACC")) == "AAAAAACC"


def test_a_word_typed_over_another_takes_what_its_first_character_had():
    assert _looks("ab cd.", "ab efgh.", list("AAABBC")) == "AAABBBBC"


def test_words_typed_at_the_start_take_what_the_first_known_character_has():
    assert _looks("cd", "ab cd", list("CD")) == "CCCCD"


def test_nothing_known_is_the_default():
    assert _looks("", "new", []) == "???"
    assert _looks("ab", "ab", [UNKNOWN, UNKNOWN]) == "??"


def test_a_long_text_is_matched_by_what_it_starts_and_ends_with():
    words = " ".join(["w"] * _MATCHED_WHOLE)
    before, after = words + " end", words + " new end"
    old = ["A"] * len(words) + ["B"] * len(" end")
    assert carried_over(before, after, old) == ["A"] * len(words) + ["B"] * len(" new end")


def test_a_long_text_typed_over_in_the_middle_takes_what_the_old_middle_began_with():
    words = " ".join(["w"] * _MATCHED_WHOLE)
    before, after = words + " old end", words + " new end"
    old = ["A"] * len(words) + ["B"] + ["O"] * 3 + ["E"] * 4
    assert carried_over(before, after, old)[len(words) + 1 : len(words) + 4] == ["O", "O", "O"]
