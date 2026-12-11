"""The rule for a new signing key's passphrase (E2.14 #914), as the shell's passphrase window applies it. No GTK."""

import pytest

from claudia_shell_gtk.passphrases import MIN_LENGTH, new_passphrase_problem


def test_two_equal_passphrases_of_enough_length_are_fine():
    assert new_passphrase_problem("correct horse", "correct horse") is None


@pytest.mark.parametrize(
    ("first", "second", "why"),
    [
        ("", "", "Choose a passphrase."),
        ("short", "short", f"A passphrase has at least {MIN_LENGTH} characters."),
        ("correct horse", "correct hose", "The two passphrases are not the same."),
    ],
)
def test_what_is_not_fine_says_why(first, second, why):
    assert new_passphrase_problem(first, second) == why
