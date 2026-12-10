"""The shell's passphrase window (E2.14 #914, D2209), in GTK: what it lets through and what it hands on."""

import pytest

pytestmark = pytest.mark.gtk


def _dialog(kind):
    from claudia_shell_gtk.passphrase_dialog import PassphraseDialog

    given: list[str | None] = []
    return PassphraseDialog(kind, given.append), given


def test_an_imported_keys_passphrase_goes_to_the_one_who_asked_and_leaves_no_trace():
    dialog, given = _dialog("unlock")
    assert dialog.dialog.get_response_enabled("go") is False
    dialog.first.set_text("the key's passphrase")
    assert dialog.dialog.get_response_enabled("go") is True
    dialog.dialog.emit("response", "go")
    assert given == ["the key's passphrase"]
    assert dialog.first.get_text() == ""


def test_a_new_passphrase_must_be_long_enough_and_typed_twice_the_same():
    dialog, given = _dialog("new")
    dialog.first.set_text("short")
    dialog.second.set_text("short")
    assert dialog.dialog.get_response_enabled("go") is False
    assert "at least" in dialog.problem.get_text()
    dialog.first.set_text("correct horse")
    dialog.second.set_text("correct hose")
    assert dialog.dialog.get_response_enabled("go") is False
    dialog.second.set_text("correct horse")
    assert dialog.dialog.get_response_enabled("go") is True
    assert dialog.problem.get_text() == ""
    dialog.dialog.emit("response", "go")
    assert given == ["correct horse"]


def test_cancel_gives_nothing_and_answers_once():
    dialog, given = _dialog("unlock")
    dialog.first.set_text("typed but not used")
    dialog.dialog.emit("response", "cancel")
    dialog.dialog.emit("response", "go")
    assert given == [None]
