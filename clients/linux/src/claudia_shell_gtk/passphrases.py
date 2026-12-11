"""The rule for a new signing key's passphrase (E2.14 #914): what the shell's passphrase window checks before it lets
the person go on. An imported key's passphrase is not checked here: the key itself says whether it opens. No GTK."""

from __future__ import annotations

from .i18n import translate as _

MIN_LENGTH = 8
"""The shortest passphrase a new key gets. The key is also locked by the secret storage; this keeps a lost copy of
the key from being opened by trying short words."""


def new_passphrase_problem(first: str, second: str) -> str | None:
    """Why ``first`` (typed again as ``second``) cannot lock a new key, or ``None`` if it can."""
    if not first:
        return _("Choose a passphrase.")
    if len(first) < MIN_LENGTH:
        return _("A passphrase has at least {count} characters.").format(count=MIN_LENGTH)
    if first != second:
        return _("The two passphrases are not the same.")
    return None
