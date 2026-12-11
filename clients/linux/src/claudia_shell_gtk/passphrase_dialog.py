"""The shell's own window for a signing key's passphrase (E2.14 #914, D2209): typed here, never in the page, which the
server serves. ``unlock`` asks for an imported key's passphrase once; ``new`` asks twice for a new key's and lets the
person go on only when ``passphrases.new_passphrase_problem`` has nothing against it. The passphrase goes to the
callback and nowhere else: it is not kept, logged or shown again.
"""

from __future__ import annotations

from collections.abc import Callable

from ._gi import Adw, Gtk
from .i18n import translate as _
from .passphrases import new_passphrase_problem

__all__ = ["PassphraseDialog", "ask_passphrase"]

_GO = "go"
_CANCEL = "cancel"


class PassphraseDialog:
    """One passphrase window; :meth:`present` shows it over ``parent``."""

    def __init__(self, kind: str, on_given: Callable[[str | None], None]) -> None:
        self._kind = kind
        self._on_given = on_given
        self._answered = False
        new = kind == "new"
        self.dialog = Adw.AlertDialog.new(
            _("Choose a passphrase for your signing key") if new else _("Passphrase of your signing key"),
            _("It locks the key on this computer. Claudia never sends it anywhere.")
            if new
            else _("Type the passphrase this key was saved with."),
        )
        self.dialog.add_response(_CANCEL, _("Cancel"))
        self.dialog.add_response(_GO, _("Create Key") if new else _("Use Key"))
        self.dialog.set_response_appearance(_GO, Adw.ResponseAppearance.SUGGESTED)
        self.dialog.set_default_response(_GO)
        self.dialog.set_close_response(_CANCEL)

        self.first = Gtk.PasswordEntry(show_peek_icon=True, activates_default=True)
        self.first.set_property("placeholder-text", _("Passphrase"))
        self.second = Gtk.PasswordEntry(show_peek_icon=True, activates_default=True)
        self.second.set_property("placeholder-text", _("The same again"))
        self.problem = Gtk.Label(xalign=0, wrap=True)
        self.problem.add_css_class("dim-label")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.append(self.first)
        if new:
            box.append(self.second)
            box.append(self.problem)
            for entry in (self.first, self.second):
                entry.connect("changed", lambda _entry: self._check())
        else:
            self.first.connect("changed", lambda _entry: self._check())
        self.dialog.set_extra_child(box)
        self.dialog.connect("response", self._respond)
        self._check()

    def present(self, parent: Gtk.Widget) -> None:
        self.dialog.present(parent)
        self.first.grab_focus()

    def _check(self) -> None:
        if self._kind == "new":
            why = new_passphrase_problem(self.first.get_text(), self.second.get_text())
            self.problem.set_text(why or "")
            self.dialog.set_response_enabled(_GO, why is None)
        else:
            self.dialog.set_response_enabled(_GO, bool(self.first.get_text()))

    def _respond(self, _dialog: Adw.AlertDialog, response: str) -> None:
        if self._answered:
            return
        self._answered = True
        given = self.first.get_text() if response == _GO else None
        for entry in (self.first, self.second):
            entry.set_text("")  # nothing of it stays in the widgets
        self._on_given(given)


def ask_passphrase(parent: Gtk.Widget) -> Callable[[str, Callable[[str | None], None]], None]:
    """The ``ask_passphrase`` of ``signing_desk.SigningDesk`` for windows over ``parent``."""

    def ask(kind: str, on_given: Callable[[str | None], None]) -> None:
        PassphraseDialog(kind, on_given).present(parent)

    return ask
