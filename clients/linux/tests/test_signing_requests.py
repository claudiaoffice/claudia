"""The Linux shell's side of the signing page, without WebKit (E2.14 #914, D2206): which files the page's own URI scheme
serves, where they are found, how a request becomes a call into the page and how its answer finds the one who asked."""

import json

import pytest

from claudia_shell_gtk.signing_requests import (
    PAGE_URI,
    SCHEME,
    PageFiles,
    Requests,
    find_page_folder,
)


@pytest.fixture
def folder(tmp_path):
    (tmp_path / "signing-page.html").write_text("<!doctype html>", encoding="utf-8")
    (tmp_path / "signing-page.js").write_text("claudiaSigning = 1", encoding="utf-8")
    (tmp_path / "signing-page.js.LEGAL.txt").write_text("LGPL", encoding="utf-8")
    (tmp_path.parent / "secret.txt").write_text("not for the page", encoding="utf-8")
    return tmp_path


# --- the page's files ---------------------------------------------------------------------------------------------


def test_the_page_is_loaded_from_the_shells_own_scheme():
    assert f"{SCHEME}://page/signing-page.html" == PAGE_URI


def test_the_scheme_serves_the_page_and_its_script(folder):
    files = PageFiles(folder)
    assert files.resolve(PAGE_URI) == (b"<!doctype html>", "text/html")
    assert files.resolve(f"{SCHEME}://page/signing-page.js") == (b"claudiaSigning = 1", "text/javascript")


@pytest.mark.parametrize(
    "uri",
    [
        f"{SCHEME}://page/signing-page.js.LEGAL.txt",
        f"{SCHEME}://page/../secret.txt",
        f"{SCHEME}://page/%2e%2e/secret.txt",
        f"{SCHEME}://other/signing-page.html",
        "https://example.org/signing-page.js",
        f"{SCHEME}://page/missing.js",
    ],
)
def test_the_scheme_serves_nothing_else(folder, uri):
    assert PageFiles(folder).resolve(uri) is None


def test_the_page_is_found_where_the_package_puts_it(tmp_path):
    shell = tmp_path / "claudia_shell_gtk"
    (shell / "data" / "signing-page").mkdir(parents=True)
    (shell / "data" / "signing-page" / "signing-page.html").write_text("x", encoding="utf-8")
    assert find_page_folder({}, shell, checkout=None) == shell / "data" / "signing-page"


def test_in_a_checkout_the_page_is_found_where_npm_builds_it(tmp_path):
    built = tmp_path / "clients" / "neutralino" / "dist" / "signing-page"
    built.mkdir(parents=True)
    (built / "signing-page.html").write_text("x", encoding="utf-8")
    assert find_page_folder({}, tmp_path / "nowhere", checkout=tmp_path) == built


def test_an_environment_variable_names_another_folder(tmp_path):
    (tmp_path / "signing-page.html").write_text("x", encoding="utf-8")
    assert find_page_folder({"CLAUDIA_SIGNING_PAGE_DIR": str(tmp_path)}, tmp_path / "x", checkout=None) == tmp_path


def test_without_a_built_page_there_is_none(tmp_path):
    assert find_page_folder({}, tmp_path / "shell", checkout=tmp_path) is None


# --- requests and answers -----------------------------------------------------------------------------------------


def test_a_request_becomes_one_call_into_the_page_with_its_fields_intact():
    requests = Requests()
    script = requests.ask({"op": "import", "file": 'a"b\\c\n</script>', "passphrase": "pässwort"}, lambda _reply: None)
    assert script.startswith("claudiaSigning(") and script.endswith(")")
    sent = json.loads(json.loads(script[len("claudiaSigning(") : -1]))
    assert sent["op"] == "import"
    assert sent["file"] == 'a"b\\c\n</script>'
    assert sent["passphrase"] == "pässwort"
    assert isinstance(sent["id"], str) and sent["id"]


def test_the_answer_goes_to_the_one_who_asked_and_only_once():
    requests = Requests()
    seen: list[dict] = []
    script = requests.ask({"op": "create"}, seen.append)
    request_id = json.loads(json.loads(script[len("claudiaSigning(") : -1]))["id"]
    reply = {"id": request_id, "ok": True, "key": {"fingerprint": "AB"}}
    assert requests.answer(json.dumps(reply)) is True
    assert seen == [reply]
    assert requests.answer(json.dumps(reply)) is False
    assert seen == [reply]


@pytest.mark.parametrize(
    "text", ["{not json", "[]", json.dumps({"id": "nobody asked", "ok": True}), json.dumps({"ok": 1})]
)
def test_an_answer_nobody_asked_for_is_dropped(text):
    assert Requests().answer(text) is False


def test_the_requests_still_waiting_can_be_given_up():
    requests = Requests()
    seen: list[dict] = []
    requests.ask({"op": "create"}, seen.append)
    requests.give_up("the signing page could not be loaded")
    assert seen == [
        {"id": seen[0]["id"], "ok": False, "problem": "unavailable", "message": "the signing page could not be loaded"}
    ]
