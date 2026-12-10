"""The signing page in its hidden web view, for real (E2.14 #914, D2206): WebKit loads the built page from the shell's
own scheme, and a key made there comes back. Needs GTK, a display (xvfb-run), WebKit's GObject bindings
(gir1.2-webkit-6.0) and a built page (``npm run build:signing-page`` in clients/neutralino); skipped where one is
missing."""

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


def test_a_refusal_comes_back_as_an_answer(signing_page):
    replies: list[dict] = []
    signing_page.ask({"op": "import", "file": "bm90IGEga2V5", "passphrase": "test"}, replies.append)
    pump(lambda: replies, timeout=30, what="the signing page's answer")
    assert replies[0]["problem"] == "not_a_key"
