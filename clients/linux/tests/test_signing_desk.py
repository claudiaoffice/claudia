"""What the Linux shell does with the page's ``signing_*`` requests (E2.14 #914, D2209), without GTK.

Every part is a stand-in here: the secret storage, the signing page, the Open dialog, the passphrase window and the
on/off setting. The flows are what is tested: what is asked of whom, in which order, what is kept, and what the page
is told — and that the page is never told the passphrase or the private key.
"""

from __future__ import annotations

import base64
import json
from typing import Any

import pytest

from claudia_shell_gtk.signing_desk import SigningDesk
from claudia_shell_gtk.signing_store import KeyStoreProblem

PASSPHRASE = "correct horse battery"
FILE = b"-----BEGIN PGP PRIVATE KEY BLOCK-----\nfile\n-----END PGP PRIVATE KEY BLOCK-----\n"
LOCKED = "-----BEGIN PGP PRIVATE KEY BLOCK-----\nlocked\n-----END PGP PRIVATE KEY BLOCK-----\n"
KEY = {
    "fingerprint": "9F3AE2B0112233445566778899AABBCCB271008A",
    "short": "9F3A E2B0 … B271 008A",
    "created": "2026-11-07T09:00:00.000Z",
    "userIds": ["Tobi <tobi@example.org>"],
    "locked": LOCKED,
    "publicKey": "xjMEZ0==",
}
SHOWN = {
    "fingerprint": KEY["fingerprint"],
    "short": KEY["short"],
    "created": KEY["created"],
    "user_ids": KEY["userIds"],
    "public_key": KEY["publicKey"],
}


class Store:
    def __init__(self, kept: str | None = None, *, broken: bool = False):
        self.kept = kept
        self.broken = broken

    def load(self) -> str | None:
        if self.broken:
            raise KeyStoreProblem("The name org.freedesktop.secrets was not provided")
        return self.kept

    def save(self, locked: str) -> None:
        if self.broken:
            raise KeyStoreProblem("The name org.freedesktop.secrets was not provided")
        self.kept = locked

    def remove(self) -> None:
        self.kept = None


class Page:
    """The signing page: answers at once with ``answer(request)``."""

    def __init__(self, answer=None):
        self.asked: list[dict[str, Any]] = []
        self._answer = answer or (lambda request: {"ok": True, "key": KEY})

    def ask(self, request, on_reply) -> None:
        self.asked.append(dict(request))
        on_reply({"id": "x", **self._answer(request)})


class World:
    def __init__(self, *, kept=None, on=False, file=FILE, passphrase=PASSPHRASE, page=None, broken=False):
        self.store = Store(kept, broken=broken)
        self.page = page or Page()
        self.on = on
        self.sent: list[dict[str, Any]] = []
        self.dialogs: list[str] = []
        self._file = file
        self._passphrase = passphrase
        self.desk = SigningDesk(
            store=self.store,
            page=self.page,
            choose_file=self._choose,
            ask_passphrase=self._ask,
            load_on=lambda: self.on,
            save_on=self._save_on,
            send=self.sent.append,
        )

    def _choose(self, on_chosen) -> None:
        self.dialogs.append("open")
        on_chosen(self._file)

    def _ask(self, kind, on_given) -> None:
        self.dialogs.append(f"passphrase:{kind}")
        on_given(self._passphrase)

    def _save_on(self, on: bool) -> None:
        self.on = on

    def handle(self, **message) -> dict[str, Any]:
        self.desk.handle({"request": "s1", **message})
        assert len(self.sent) == 1, self.sent
        return self.sent.pop()


# --- how signing stands ---------------------------------------------------------------------------------------------


def test_with_no_key_kept_signing_is_off_and_there_is_no_key():
    world = World()
    assert world.handle(type="signing_status") == {
        "type": "signing_state",
        "request": "s1",
        "outcome": "done",
        "on": False,
    }


def test_a_kept_key_is_described_without_its_passphrase():
    world = World(kept=LOCKED, on=True)
    answer = world.handle(type="signing_status")
    assert answer == {"type": "signing_state", "request": "s1", "outcome": "done", "on": True, "key": SHOWN}
    assert world.page.asked == [{"op": "describe", "locked": LOCKED}]
    assert world.dialogs == []


def test_on_without_a_kept_key_reads_as_off():
    assert World(on=True).handle(type="signing_status")["on"] is False


def test_a_secret_storage_that_does_not_answer_is_a_failure_the_page_can_show():
    answer = World(broken=True).handle(type="signing_status")
    assert answer["outcome"] == "failed" and "org.freedesktop.secrets" in answer["message"]
    assert answer["on"] is False


# --- importing a key ------------------------------------------------------------------------------------------------


@pytest.mark.must_not_break("E2.14")
def test_importing_asks_for_the_file_and_the_passphrase_itself_and_tells_the_page_neither():
    """The key risk of D2209: the page, which the server serves, must never learn the passphrase, the key file or the
    private key, only what the dialog shows and the public key."""
    world = World()
    answer = world.handle(type="signing_import")
    assert world.dialogs == ["open", "passphrase:unlock"]
    assert world.page.asked == [
        {"op": "import", "file": base64.b64encode(FILE).decode("ascii"), "passphrase": PASSPHRASE}
    ]
    assert world.store.kept == LOCKED
    assert world.on is True
    assert answer == {"type": "signing_state", "request": "s1", "outcome": "done", "on": True, "key": SHOWN}
    told = json.dumps(answer)
    for secret in (PASSPHRASE, "PRIVATE KEY", "locked", base64.b64encode(FILE).decode("ascii")):
        assert secret not in told


@pytest.mark.parametrize(("file", "passphrase"), [(None, PASSPHRASE), (FILE, None)])
def test_closing_a_dialog_cancels_and_keeps_nothing(file, passphrase):
    world = World(file=file, passphrase=passphrase)
    answer = world.handle(type="signing_import")
    assert answer == {"type": "signing_state", "request": "s1", "outcome": "cancelled", "on": False}
    assert world.store.kept is None and world.on is False


def test_a_refused_key_is_refused_with_the_reason_and_nothing_changes():
    refusing = Page(
        lambda _r: {"ok": False, "problem": "wrong_passphrase", "message": "The passphrase does not open this key."}
    )
    world = World(kept=LOCKED, on=False, page=refusing)
    answer = world.handle(type="signing_import")
    assert answer["outcome"] == "refused"
    assert answer["problem"] == "wrong_passphrase"
    assert answer["message"] == "The passphrase does not open this key."
    assert world.store.kept == LOCKED and world.on is False


def test_a_key_whose_public_part_is_too_large_for_the_contract_is_refused():
    huge = Page(lambda _r: {"ok": True, "key": {**KEY, "publicKey": "A" * 49156}})
    world = World(page=huge)
    answer = world.handle(type="signing_import")
    assert answer["outcome"] == "refused" and answer["problem"] == "too_large"
    assert world.store.kept is None


def test_a_secret_storage_that_will_not_keep_it_is_a_failure_and_signing_stays_off():
    world = World(broken=True)
    answer = world.handle(type="signing_import")
    assert answer["outcome"] == "failed"
    assert world.on is False


def test_a_signing_page_that_is_not_there_is_a_failure():
    gone = Page(lambda _r: {"ok": False, "problem": "unavailable", "message": "the signing page could not be loaded"})
    answer = World(page=gone).handle(type="signing_import")
    assert answer["outcome"] == "failed" and answer["message"] == "the signing page could not be loaded"


# --- creating a key -------------------------------------------------------------------------------------------------


def test_creating_asks_for_a_new_passphrase_and_keeps_the_new_key():
    world = World()
    answer = world.handle(type="signing_create", name="Tobi Berger", email="tobi@example.org")
    assert world.dialogs == ["passphrase:new"]
    assert world.page.asked == [
        {"op": "create", "name": "Tobi Berger", "email": "tobi@example.org", "passphrase": PASSPHRASE}
    ]
    assert world.store.kept == LOCKED and world.on is True
    assert answer["outcome"] == "done" and answer["key"] == SHOWN


# --- on and off -----------------------------------------------------------------------------------------------------


def test_turning_on_without_a_key_is_refused():
    answer = World().handle(type="signing_turn", on=True)
    assert answer["outcome"] == "refused" and answer["problem"] == "no_key" and answer["on"] is False


def test_turning_off_keeps_the_key_and_turning_on_again_uses_it():
    world = World(kept=LOCKED, on=True)
    off = world.handle(type="signing_turn", on=False)
    assert off["on"] is False and off["key"] == SHOWN
    assert world.store.kept == LOCKED
    on = world.handle(type="signing_turn", on=True)
    assert on["outcome"] == "done" and on["on"] is True
    assert world.dialogs == []


# --- one at a time --------------------------------------------------------------------------------------------------


def test_a_second_request_while_a_dialog_is_open_is_refused_as_busy():
    held: list = []
    world = World()
    world.desk = SigningDesk(
        store=world.store,
        page=world.page,
        choose_file=held.append,  # the Open dialog stays open
        ask_passphrase=lambda _kind, on_given: on_given(PASSPHRASE),
        load_on=lambda: world.on,
        save_on=lambda on: None,
        send=world.sent.append,
    )
    world.desk.handle({"type": "signing_import", "request": "s1"})
    world.desk.handle({"type": "signing_create", "request": "s2", "name": "T", "email": "t@example.org"})
    assert world.sent == [
        {
            "type": "signing_state",
            "request": "s2",
            "outcome": "refused",
            "problem": "busy",
            "message": "Another signing dialog is open.",
            "on": False,
        }
    ]
    held[0](None)
    assert world.sent[-1]["request"] == "s1" and world.sent[-1]["outcome"] == "cancelled"


def test_after_a_failure_the_next_request_is_handled_not_refused_as_busy():
    world = World(broken=True)
    assert world.handle(type="signing_turn", on=True)["outcome"] == "failed"
    world.store.broken = False
    assert world.handle(type="signing_status")["outcome"] == "done"


def test_how_signing_stands_is_answered_while_a_key_dialog_is_open():
    """A document that opens asks how signing stands (to give the document the public key); an Open dialog left open
    in another window must not make that wait or fail."""
    held: list = []
    world = World(kept=LOCKED, on=True)
    world.desk = SigningDesk(
        store=world.store,
        page=world.page,
        choose_file=held.append,  # the Open dialog stays open
        ask_passphrase=lambda _kind, on_given: on_given(PASSPHRASE),
        load_on=lambda: world.on,
        save_on=lambda on: None,
        send=world.sent.append,
    )
    world.desk.handle({"type": "signing_import", "request": "s1"})
    world.desk.handle({"type": "signing_status", "request": "s2"})
    assert world.sent == [{"type": "signing_state", "request": "s2", "outcome": "done", "on": True, "key": SHOWN}]
    held[0](None)
    assert world.sent[-1]["request"] == "s1" and world.sent[-1]["outcome"] == "cancelled"
    world.desk.handle({"type": "signing_create", "request": "s3", "name": "T", "email": "t@example.org"})
    assert world.sent[-1]["request"] == "s3" and world.sent[-1]["outcome"] == "done"
