"""The signing page in its hidden web view, for real (E2.14 #914, D2206): WebKit loads the built page from the shell's
own scheme, and a key made there comes back. Needs GTK, a display (xvfb-run), WebKit's GObject bindings
(gir1.2-webkit-6.0) and a built page (``npm run build:signing-page`` in clients/neutralino); skipped where one is
missing."""

import base64
from pathlib import Path

import pytest
from support import pump

from claudia_shell_gtk.signing_requests import find_page_folder_here

pytestmark = pytest.mark.gtk


@pytest.fixture
def signing_page():
    folder = find_page_folder_here()
    if folder is None:
        pytest.skip("no built signing page (npm run build:signing-page in clients/neutralino)")
    try:
        from claudia_shell_gtk.signing_page import SigningPage
    except (ImportError, ValueError) as problem:
        pytest.skip(f"WebKit is not available: {problem}")
    return SigningPage(folder)


@pytest.mark.must_not_break("E2.14")
def test_a_key_made_in_the_signing_page_comes_back_to_the_shell(signing_page):
    """The key risk of signing in a page of the shell's own: that it loads and answers at all, under the restrictions
    it has (its own scheme, no network)."""
    replies: list[dict] = []
    signing_page.ask(
        {"op": "create", "name": "Tobi", "email": "tobi@example.org", "passphrase": "test"}, replies.append
    )
    pump(lambda: replies, timeout=30, what="the signing page's answer")
    assert replies[0]["ok"] is True, replies[0]
    assert replies[0]["key"]["userIds"] == ["Tobi <tobi@example.org>"]


def test_a_key_from_gnupg_is_imported_in_webkit_with_its_passphrase(signing_page):
    # The GnuPG Ed25519 key pysequoia refused (D2206), unlocked by WebKit's own WebCrypto rather than Node's.
    fixture = Path(__file__).parents[2] / "neutralino" / "tests" / "fixtures" / "signing" / "ed25519-gnupg.sec.asc"
    replies: list[dict] = []
    file = base64.b64encode(fixture.read_bytes()).decode("ascii")
    signing_page.ask({"op": "import", "file": file, "passphrase": "test passphrase"}, replies.append)
    pump(lambda: replies, timeout=30, what="the signing page's answer")
    assert replies[0]["ok"] is True, replies[0]
    assert replies[0]["key"]["userIds"][0].endswith("(Claudia test key) <tobi4@example.org>")


def test_a_refusal_comes_back_as_an_answer(signing_page):
    replies: list[dict] = []
    signing_page.ask({"op": "import", "file": "bm90IGEga2V5", "passphrase": "test"}, replies.append)
    pump(lambda: replies, timeout=30, what="the signing page's answer")
    assert replies[0]["problem"] == "not_a_key"


@pytest.mark.must_not_break("E2.14")
def test_importing_through_the_desk_and_the_real_page_keeps_the_key_and_tells_the_page_only_the_public_part(
    signing_page,
):
    """The Linux chain end to end, with the real signing page: a GnuPG key and its passphrase go in, the locked key
    is kept, the page is told the fingerprint and the public key, and nothing secret reaches the page; asked again
    later, the kept key is described without the passphrase."""
    import json

    from claudia_shell_gtk.signing_desk import SigningDesk

    fixture = Path(__file__).parents[2] / "neutralino" / "tests" / "fixtures" / "signing" / "ed25519-gnupg.sec.asc"
    kept: dict[str, str] = {}
    sent: list[dict] = []
    on = {"value": False}

    class Store:
        def load(self):
            return kept.get("key")

        def save(self, locked):
            kept["key"] = locked

    desk = SigningDesk(
        store=Store(),
        page=signing_page,
        choose_file=lambda on_chosen: on_chosen(fixture.read_bytes()),
        ask_passphrase=lambda _kind, on_given: on_given("test passphrase"),
        load_on=lambda: on["value"],
        save_on=lambda value: on.__setitem__("value", value),
        send=sent.append,
    )
    desk.handle({"type": "signing_import", "request": "s1"})
    pump(lambda: sent, timeout=30, what="the answer to the import")
    answer = sent.pop()
    assert answer["outcome"] == "done" and answer["on"] is True, answer
    assert kept["key"].startswith("-----BEGIN PGP PRIVATE KEY BLOCK-----")
    told = json.dumps(answer)
    assert "test passphrase" not in told and "PRIVATE KEY" not in told

    desk.handle({"type": "signing_status", "request": "s2"})
    pump(lambda: sent, timeout=30, what="the answer to the status")
    assert sent[0]["key"]["fingerprint"] == answer["key"]["fingerprint"]
