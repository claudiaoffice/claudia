"""Where this Linux device keeps the person's signing key (E2.14 #914, D2201): the desktop's secret storage.

The key goes to the Secret Service through libsecret: on GNOME the login keyring, which "Passwords and Keys" shows
as "Claudia signing key"; KDE's wallet speaks the same service. What is kept is the private key as the signing core
hands it out (clients/neutralino/src/signing/keys.ts, D2206), still locked by its passphrase, so the keyring is a second
lock, not the only one. Nothing of it is written to a file of ours, and it never reaches a command line.

No GTK: libsecret is imported only when a store is made, so this module loads where it is not installed.
"""

from __future__ import annotations

from typing import Any

SCHEMA_NAME = "de.claudiaoffice.SigningKey"
LABEL = "Claudia signing key"
PURPOSE = "signing-key"


class KeyStoreProblem(Exception):
    """The secret storage refused, or there is none; the message is its own words, for the dialog and the log."""


class SecretServiceKeyStore:
    """The signing key in the Secret Service. ``collection`` is ``"default"`` (the login keyring) or ``"session"``
    (in memory until logout; the tests use it); ``purpose`` tells items apart under the one schema.

    ``secret``, ``schema`` and ``errors`` replace libsecret, its schema and the errors it raises, for tests of what
    happens where there is no Secret Service."""

    def __init__(
        self,
        *,
        collection: str = "default",
        purpose: str = PURPOSE,
        secret: Any = None,
        schema: Any = None,
        errors: tuple[type[BaseException], ...] | None = None,
    ):
        if secret is None:
            secret, schema, errors = _libsecret()
        self._secret = secret
        self._schema = schema
        self._errors = errors or ()
        self._collection = secret.COLLECTION_SESSION if collection == "session" else secret.COLLECTION_DEFAULT
        self.purpose = purpose

    def load(self) -> str | None:
        """The kept key, or ``None`` if none was kept."""
        return self._call(self._secret.password_lookup_sync, self._schema, self._attributes, None)

    def save(self, locked: str) -> None:
        """Keep ``locked``, replacing the key kept before."""
        stored = self._call(
            self._secret.password_store_sync, self._schema, self._attributes, self._collection, LABEL, locked, None
        )
        if not stored:
            raise KeyStoreProblem("the secret storage did not keep the signing key")

    def remove(self) -> None:
        """Forget the kept key; nothing kept is not a problem."""
        self._call(self._secret.password_clear_sync, self._schema, self._attributes, None)

    @property
    def _attributes(self) -> dict[str, str]:
        return {"purpose": self.purpose}

    def _call(self, function: Any, *args: Any) -> Any:
        try:
            return function(*args)
        except self._errors as problem:
            raise KeyStoreProblem(str(getattr(problem, "message", None) or problem)) from problem


def _libsecret() -> tuple[Any, Any, tuple[type[BaseException], ...]]:
    try:
        import gi

        gi.require_version("Secret", "1")
        from gi.repository import GLib, Secret
    except (ImportError, ValueError) as problem:
        raise KeyStoreProblem(f"libsecret is not installed: {problem}") from problem
    schema = Secret.Schema.new(SCHEMA_NAME, Secret.SchemaFlags.NONE, {"purpose": Secret.SchemaAttributeType.STRING})
    return Secret, schema, (GLib.Error,)
