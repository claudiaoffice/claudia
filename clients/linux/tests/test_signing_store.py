"""Where a Linux device keeps the signing key (E2.14 #914, D2201): the desktop's secret storage, through libsecret.

On GNOME that is the login keyring, which "Passwords and Keys" shows; KDE's wallet speaks the same Secret Service. What
is kept is the private key as the signing core hands it out, still locked by its passphrase.

The tests against the real Secret Service run in a child process on the session bus the tests were started with (the
test process itself has none, conftest.py), and use the service's *session* collection, which lives in memory until
logout, under a purpose of their own: they leave nothing in the person's login keyring. Where no Secret Service
answers (no session bus, as on CI, or no keyring daemon) they are skipped.
"""

import json
import os
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

from claudia_shell_gtk.signing_store import KeyStoreProblem, SecretServiceKeyStore

LOCKED = '-----BEGIN PGP PRIVATE KEY BLOCK-----\n\nxVgEZ"quoted" \\ back\n-----END PGP PRIVATE KEY BLOCK-----\n'
SRC = Path(__file__).parents[1] / "src"

# What the child process does, step by step, with the real Secret Service; it prints what it saw as JSON.
SCENARIO = """
import json, sys
import gi
gi.require_version("Secret", "1")
from gi.repository import Secret
from claudia_shell_gtk.signing_store import LABEL, SCHEMA_NAME, KeyStoreProblem, SecretServiceKeyStore

purpose, locked = sys.argv[1], sys.stdin.read()
store = SecretServiceKeyStore(collection="session", purpose=purpose)
seen = {}
try:
    seen["before"] = store.load()
except KeyStoreProblem as problem:
    print(json.dumps({"unavailable": str(problem)}))
    sys.exit(0)
store.save(locked)
seen["kept"] = store.load()
schema = Secret.Schema.new(SCHEMA_NAME, Secret.SchemaFlags.NONE, {"purpose": Secret.SchemaAttributeType.STRING})
items = Secret.password_search_sync(schema, {"purpose": purpose}, Secret.SearchFlags.ALL, None)
seen["labels"] = [item.get_label() for item in items]
store.save("another")
seen["replaced"] = store.load()
store.remove()
seen["removed"] = store.load()
store.remove()
seen["removed_twice"] = "no problem"
print(json.dumps(seen))
"""


@pytest.fixture(scope="module")
def real_service():
    bus = os.environ.get("CLAUDIA_TEST_SESSION_BUS", "")
    if not bus:
        pytest.skip("no session bus, so no Secret Service")
    env = {**os.environ, "DBUS_SESSION_BUS_ADDRESS": bus, "PYTHONPATH": str(SRC)}
    answer = subprocess.run(
        [sys.executable, "-c", SCENARIO, f"test-{uuid.uuid4()}"],
        input=LOCKED,
        capture_output=True,
        text=True,
        env=env,
        timeout=60,
        check=True,
    )
    seen = json.loads(answer.stdout)
    if "unavailable" in seen:
        pytest.skip(f"no Secret Service here: {seen['unavailable']}")
    return seen


@pytest.mark.must_not_break("E2.14")
def test_the_key_is_kept_in_the_secret_storage_and_given_back_unchanged(real_service):
    """The key risk of keeping the key on Linux: what comes back is exactly what was kept, so the passphrase still opens
    it, and it is kept by the desktop's secret storage, not in a file of ours."""
    assert real_service["kept"] == LOCKED


def test_nothing_is_kept_before_a_key_was_saved(real_service):
    assert real_service["before"] is None


def test_saving_again_replaces_the_key(real_service):
    assert real_service["replaced"] == "another"


def test_removing_forgets_it_and_removing_nothing_is_no_problem(real_service):
    assert real_service["removed"] is None
    assert real_service["removed_twice"] == "no problem"


def test_passwords_and_keys_shows_it_as_claudias_signing_key(real_service):
    assert real_service["labels"] == ["Claudia signing key"]


class _Refusing:
    """A stand-in for libsecret where the Secret Service does not answer, as on a desktop without a keyring."""

    COLLECTION_DEFAULT = "default"
    COLLECTION_SESSION = "session"

    class Error(Exception):
        pass

    def __getattr__(self, name):
        if name.startswith("password_"):

            def refuse(*_args):
                raise _Refusing.Error("The name org.freedesktop.secrets was not provided by any .service files")

            return refuse
        raise AttributeError(name)


def _refusing_store():
    return SecretServiceKeyStore(secret=_Refusing(), schema=object(), errors=(_Refusing.Error,))


@pytest.mark.parametrize("call", ["load", "remove"])
def test_without_a_secret_service_it_says_so(call):
    with pytest.raises(KeyStoreProblem, match="org.freedesktop.secrets"):
        getattr(_refusing_store(), call)()


def test_without_a_secret_service_nothing_is_saved():
    with pytest.raises(KeyStoreProblem):
        _refusing_store().save(LOCKED)
