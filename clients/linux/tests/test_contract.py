"""The shell contract (E5.12): what page and shell may say to each other, and how versions are negotiated.

The JSON schema in ``clients/contract/`` is the specification that every shell and the page implement. The module under
test validates by hand (no dependency at run time); these tests prove that it and the schema agree.
"""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest

from claudia_shell_gtk import contract
from claudia_shell_gtk.contract import ContractError, UnknownMessageType

SCHEMA_FILE = Path(__file__).resolve().parents[2] / "contract" / "shell-contract.v1.schema.json"


@pytest.fixture(scope="module")
def schema() -> dict:
    return json.loads(SCHEMA_FILE.read_text(encoding="utf-8"))


def text(**message: object) -> str:
    return json.dumps(message)


HELLO = {"type": "hello", "contract": 1, "app": "composes", "frontend": "0.1.0"}
ACTION = {"type": "action", "action": "file.save"}
UNDO_ON = {"edit.undo": {"enabled": True}}
STATE = {"type": "action_state", "states": {"edit.undo": {"enabled": False}, "view.page": {"checked": True}}}
WELCOME = {
    "type": "welcome",
    "contract": 1,
    "shell": {"name": "gtk", "platform": "linux", "version": "0.1.0"},
    "capabilities": [],
}

# Messages the page may send and the shell must accept ...
# What the page may know of a signing key (E2.14, D2209).
SIGNING_KEY = {
    "fingerprint": "9F3AE2B0112233445566778899AABBCCB271008A",
    "short": "9F3A E2B0 … B271 008A",
    "created": "2026-11-07T09:00:00.000Z",
    "user_ids": ["Tobi <tobi@example.org>"],
    "public_key": "xjMEZ0==",
}

VALID = [
    HELLO,
    {"type": "hello", "contract": 1, "app": "computes"},
    {"type": "hello", "contract": 1},  # a page that does not know its server's app yet
    {"type": "hello", "contract": 1, "view": "start"},  # (sheet 11) the front page: the short menu
    {"type": "hello", "contract": 1, "app": "composes", "view": "document"},
    {**HELLO, "something_new": [1, 2, 3]},  # (additive evolution: unknown fields are ignored)
    ACTION,
    {**ACTION, "target": "page"},
    STATE,
    {"type": "action_state", "states": {"edit.undo": {"label": "Undo typing"}}},
    # (slice 6 of the menu work, D1645) an entry left out, and a menu with nothing left and why
    {"type": "action_state", "states": {"insert.image": {"visible": False}}, "empty": {"insert": "x"}},
    {"type": "error", "code": "unsupported_contract", "message": "no", "supported": [1]},
    {**WELCOME, "locale": "de"},  # (E5.7) shell -> page too, but the schema does not care which side sends what
    {**WELCOME, "locale": "de-DE"},
    {**WELCOME, "app": "composes"},  # (D444) the window's own app
    # (E5.8) the page asks the shell to connect to another server, and the shell says why it could not
    {"type": "connect", "address": "https://demo.example.org:8420"},
    {"type": "connect_failed", "code": "insecure", "message": "Use https://"},
    {"type": "connect_failed", "code": "not_trusted", "message": "no", "something_new": 1},
    # (E5.8) the list of servers goes both ways: the shell sends what it remembers, the page sends it back renamed
    {"type": "servers", "servers": []},
    {
        "type": "servers",
        "servers": [
            {"origin": "http://127.0.0.1:41233", "label": "This computer", "custom": True, "local": True},
            {"origin": "https://demo.example.org:8420", "label": "demo", "custom": False},
            {"origin": "http://127.0.0.1:8765", "label": "Shared", "custom": False, "shared": True},  # E8.5, D1622
        ],
    },
    {**WELCOME, "ask_administrator": True},  # (D1624) a page of the shared service that she may not set up
    # (D501, D502) files through the shell's own dialogs, in pieces
    {"type": "pick_file", "request": "f1-abc", "accept": ["docx", "odt"], "title": "Open a File"},
    {"type": "pick_file", "request": "f1", "accept": []},
    {"type": "save_file", "request": "f2", "name": "Budget 2027.xlsx", "size": 1234, "mime": "application/zip"},
    {"type": "save_file", "request": "f3", "name": "pages.pdf", "size": 0, "purpose": "print"},
    {"type": "file_chunk", "request": "f2", "index": 0, "data": "aGVsbG8="},
    {"type": "file_done", "request": "f2", "chunks": 1},
    {"type": "file_result", "request": "f1", "outcome": "picked", "name": "a.docx", "size": 5},
    {
        "type": "file_result",
        "request": "f1",
        "outcome": "picked",
        "name": "a.docx",
        "size": 5,
        "path": "/home/ann/a.docx",
    },
    {"type": "file_result", "request": "f2", "outcome": "saved", "path": "/home/ann/Documents/Budget 2027.xlsx"},
    {"type": "file_result", "request": "f3", "outcome": "opened", "path": "/tmp/claudia-print/pages.pdf"},
    {"type": "file_result", "request": "f2", "outcome": "failed", "message": "The disk is full."},
    {"type": "offer_file", "request": "d1", "name": "Budget.xlsx", "size": 1234},  # (D505)
    # the signing key on this device (E2.14, D2209): the page asks, the shell answers with what the dialog shows
    {"type": "signing_status", "request": "s1"},
    {"type": "signing_import", "request": "s2"},
    {"type": "signing_create", "request": "s3", "name": "Tobi Berger", "email": "tobi@example.org"},
    {"type": "signing_turn", "request": "s4", "on": False},
    {"type": "signing_state", "request": "s1", "outcome": "done", "on": False},
    {"type": "signing_state", "request": "s2", "outcome": "done", "on": True, "key": SIGNING_KEY},
    {"type": "signing_state", "request": "s2", "outcome": "cancelled", "on": False},
    {
        "type": "signing_state",
        "request": "s2",
        "outcome": "refused",
        "problem": "wrong_passphrase",
        "message": "The passphrase does not open this key.",
        "on": False,
    },
    {"type": "signing_state", "request": "s2", "outcome": "failed", "message": "No keyring.", "on": False},
]
# ... and messages nobody may accept.
INVALID = [
    {"type": "hello", "app": "composes"},  # no version
    {"type": "hello", "contract": "1", "app": "composes"},  # the version is a number
    {"type": "hello", "contract": 0, "app": "composes"},
    {"type": "hello", "contract": 1, "app": "Composes!"},
    {"type": "action"},
    {"type": "action", "action": "Save"},  # ids are namespaced and lower case
    {"type": "action", "action": "file.save", "target": 3},
    {"type": "action_state", "states": {}},  # says nothing
    {"type": "action_state", "states": {}, "empty": {}},  # an action is always named: version 1 stays as it was
    {"type": "action_state", "states": {"edit.undo": {"visible": "no"}}},
    {"type": "action_state", "states": UNDO_ON, "empty": {"Insert!": "x"}},  # a menu is named by its word in lower case
    {"type": "action_state", "states": UNDO_ON, "empty": {"insert": 3}},
    {"type": "action_state", "states": UNDO_ON, "empty": {"insert": "x" * 257}},
    {"type": "action_state", "states": {"edit.undo": {"enabled": "no"}}},
    {"type": "action_state", "states": {"Undo": {"enabled": True}}},
    {"type": "action_state"},
    {"type": "error", "code": "nope", "message": "x"},
    {"type": "error", "code": "internal"},
    {**WELCOME, "locale": 7},  # (E5.7) not a string
    {**WELCOME, "locale": "not a locale!"},
    {**WELCOME, "app": "Composes!"},  # (D444) an app is a lower-case word
    {"type": "hello", "contract": 1, "view": "settings"},  # (sheet 11) only the front page or a document
    {"type": "connect"},  # (E5.8) to what?
    {"type": "connect", "address": 7},
    {"type": "connect", "address": ""},
    {"type": "connect", "address": "x" * 300},
    {"type": "connect_failed", "code": "nope", "message": "x"},
    {"type": "connect_failed", "code": "insecure"},
    {"type": "connect_failed", "code": "insecure", "message": "x" * 600},
    {"type": "servers"},
    {"type": "servers", "servers": "all of them"},
    {"type": "servers", "servers": [{"label": "no origin", "custom": False}]},
    {"type": "servers", "servers": [{"origin": 7, "label": "x", "custom": False}]},
    {"type": "servers", "servers": [{"origin": "https://a.example.org", "label": "x" * 200, "custom": False}]},
    {"type": "servers", "servers": [{"origin": "https://a.example.org", "label": "x", "custom": "yes"}]},
    {"type": "servers", "servers": [{"origin": "https://a.example.org", "label": "x", "custom": False, "local": 1}]},
    {"type": "servers", "servers": [{"origin": "https://a.example.org", "label": "x", "custom": False, "shared": 1}]},
    {**WELCOME, "ask_administrator": "yes"},
    {**WELCOME, "setup_code": "K7QM-4TXR-92HB", "ask_administrator": True},  # (D1624) one or the other
    {"type": "servers", "servers": [{"origin": "https://a.example.org", "label": "x", "custom": False}] * 65},
    {"type": "pick_file", "accept": []},  # (D501) no request
    {"type": "pick_file", "request": "f1", "accept": [".docx"]},
    {"type": "pick_file", "request": "f1", "accept": ["a"] * 33},
    {"type": "save_file", "request": "f2", "name": "../etc/passwd", "size": 1},
    {"type": "save_file", "request": "f2", "name": "a\\b.txt", "size": 1},
    {"type": "save_file", "request": "f2", "name": "a", "size": 104857601},
    {"type": "save_file", "request": "f2", "name": "a", "size": 1, "purpose": "mail"},
    {"type": "file_chunk", "request": "f2", "index": 0, "data": "not base64!"},
    {"type": "file_chunk", "request": "f2", "index": 0, "data": "A" * 49153},
    {"type": "file_chunk", "request": "f2", "index": -1, "data": ""},
    {"type": "file_done", "request": "f2"},
    {"type": "file_result", "request": "f2", "outcome": "lost"},
    {"type": "offer_file", "request": "d1", "name": "a.txt"},
    {"type": "offer_file", "request": "d1", "name": "", "size": 1},
    {"type": "signing_status"},  # no request
    {"type": "signing_create", "request": "s3", "name": "Tobi"},  # no email
    {"type": "signing_create", "request": "s3", "name": "", "email": "tobi@example.org"},
    {"type": "signing_create", "request": "s3", "name": "Tobi", "email": "not an address"},
    {"type": "signing_turn", "request": "s4", "on": "yes"},
    {"type": "signing_state", "request": "s1", "outcome": "done"},  # no on
    {"type": "signing_state", "request": "s1", "outcome": "lost", "on": False},
    {"type": "signing_state", "request": "s1", "outcome": "done", "on": True, "key": {"fingerprint": "ab"}},
    {
        "type": "signing_state",
        "request": "s1",
        "outcome": "done",
        "on": True,
        "key": {**SIGNING_KEY, "public_key": "A" * 49153},
    },
]


def test_the_schema_is_a_valid_json_schema(schema: dict) -> None:
    jsonschema.Draft202012Validator.check_schema(schema)


def test_the_schema_names_its_version(schema: dict) -> None:
    assert schema["$id"].endswith("shell-contract.v1.schema.json")
    assert contract.CONTRACT_VERSION == 1
    assert contract.SUPPORTED_VERSIONS == (1,)


@pytest.mark.parametrize("message", VALID, ids=lambda m: json.dumps(m)[:60])
def test_valid_messages_are_accepted_by_schema_and_parser(schema: dict, message: dict) -> None:
    jsonschema.validate(message, schema)
    assert contract.parse(json.dumps(message))["type"] == message["type"]


@pytest.mark.parametrize("message", INVALID, ids=lambda m: json.dumps(m)[:60])
def test_invalid_messages_are_refused_by_schema_and_parser(schema: dict, message: dict) -> None:
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(message, schema)
    with pytest.raises(ContractError) as refused:
        contract.parse(json.dumps(message))
    assert refused.value.code == "bad_message"


def test_what_the_shell_builds_is_valid_by_the_schema(schema: dict) -> None:
    jsonschema.validate(contract.welcome(shell_version="0.1.0", capabilities=["native-menu", "actions"]), schema)
    jsonschema.validate(contract.welcome(shell_version="0.1.0", capabilities=["native-menu"], locale="de-DE"), schema)
    jsonschema.validate(contract.welcome(shell_version="0.1.0", capabilities=[], app="composes"), schema)
    jsonschema.validate(contract.action("file.save"), schema)
    jsonschema.validate(contract.error("bad_message", "what?"), schema)
    jsonschema.validate(contract.error("unsupported_contract", "too new", supported=[1]), schema)
    for code in contract.CONNECT_FAILED_CODES:
        jsonschema.validate(contract.connect_failed(code, "why"), schema)
    jsonschema.validate(contract.servers([]), schema)
    jsonschema.validate(contract.signing_state("s1", "done", on=False), schema)
    refused = contract.signing_state("s1", "refused", on=False, problem="no_private_key", message="x")
    jsonschema.validate(refused, schema)
    jsonschema.validate(contract.signing_state("s1", "done", on=True, key=SIGNING_KEY), schema)
    jsonschema.validate(
        contract.servers([{"origin": "https://a.example.org", "label": "A", "custom": False}]),
        schema,
    )


def test_the_schema_and_the_module_agree_on_why_a_connection_can_fail(schema: dict) -> None:
    in_schema = set(schema["$defs"]["connect_failed"]["properties"]["code"]["enum"])
    assert in_schema == set(contract.CONNECT_FAILED_CODES)


def test_a_connect_failure_needs_a_known_reason_and_cuts_a_long_message() -> None:
    with pytest.raises(ContractError):
        contract.connect_failed("because", "x")
    assert len(contract.connect_failed("unreachable", "x" * 900)["message"]) == 512


def test_welcome_carries_a_locale_only_when_given_one() -> None:
    # (E5.7) additive and optional: a shell that says nothing about locale builds exactly what it always did
    assert "locale" not in contract.welcome(shell_version="0.1.0", capabilities=[])
    assert contract.welcome(shell_version="0.1.0", capabilities=[], locale="de")["locale"] == "de"


def test_welcome_carries_the_setup_code_of_the_shells_own_server_only_when_given_one() -> None:
    # (D1373) additive and optional, like the locale; the schema takes the code only in its grouped form
    schema = json.loads(SCHEMA_FILE.read_text())
    assert "setup_code" not in contract.welcome(shell_version="0.1.0", capabilities=[])
    welcome = contract.welcome(shell_version="0.1.0", capabilities=[], setup_code="K7QM-4TXR-92HB")
    assert welcome["setup_code"] == "K7QM-4TXR-92HB"
    jsonschema.validate(welcome, schema)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate({**welcome, "setup_code": "not a code"}, schema)


def test_welcome_says_who_the_shell_is() -> None:
    welcome = contract.welcome(shell_version="0.1.0", capabilities=["native-menu"])
    assert welcome["contract"] == 1
    assert welcome["shell"] == {"name": "gtk", "platform": "linux", "version": "0.1.0"}
    assert welcome["capabilities"] == ["native-menu"]


def test_text_that_is_not_json_is_refused() -> None:
    with pytest.raises(ContractError) as refused:
        contract.parse("{nope")
    assert refused.value.code == "bad_json"


@pytest.mark.parametrize("raw", ["[]", '"hello"', "3", "null"])
def test_a_message_must_be_an_object(raw: str) -> None:
    with pytest.raises(ContractError) as refused:
        contract.parse(raw)
    assert refused.value.code == "bad_message"


def test_an_unknown_type_is_told_apart_so_that_it_can_be_ignored() -> None:
    with pytest.raises(UnknownMessageType) as refused:
        contract.parse(text(type="telepathy", contract=1))
    assert refused.value.code == "unknown_type"


def test_a_message_without_a_type_is_bad() -> None:
    with pytest.raises(ContractError) as refused:
        contract.parse(text(contract=1))
    assert refused.value.code == "bad_message"


def test_an_oversized_message_is_refused_before_it_is_parsed() -> None:
    huge = json.dumps({**ACTION, "target": "x" * contract.MAX_MESSAGE_BYTES})
    with pytest.raises(ContractError) as refused:
        contract.parse(huge)
    assert refused.value.code == "bad_message"
    assert "too large" in str(refused.value)


def test_unknown_fields_are_kept_out_of_the_way_but_not_an_error() -> None:
    parsed = contract.parse(json.dumps({**HELLO, "something_new": 1}))
    assert parsed["app"] == "composes"


# ------------------------------------------------------------------------------------------------ negotiation


def test_a_hello_for_a_supported_version_is_welcomed() -> None:
    hello = contract.parse(json.dumps(HELLO))
    assert contract.negotiate(hello) == 1


def test_a_hello_for_a_newer_version_is_refused_and_the_error_lists_what_the_shell_speaks() -> None:
    hello = contract.parse(text(type="hello", contract=7, app="composes"))
    with pytest.raises(ContractError) as refused:
        contract.negotiate(hello)
    assert refused.value.code == "unsupported_contract"
    assert refused.value.supported == (1,)
    reply = contract.error_for(refused.value)
    assert reply == {
        "type": "error",
        "code": "unsupported_contract",
        "message": str(refused.value),
        "supported": [1],
    }


def test_an_older_page_than_the_shell_supports_is_refused_too() -> None:
    """A future shell that dropped version 1 must say so, not guess."""
    hello = contract.parse(text(type="hello", contract=1, app="composes"))
    with pytest.raises(ContractError) as refused:
        contract.negotiate(hello, supported=(2, 3))
    assert refused.value.code == "unsupported_contract"
    assert refused.value.supported == (2, 3)


def test_the_newest_common_version_wins() -> None:
    hello = contract.parse(text(type="hello", contract=2, app="composes"))
    assert contract.negotiate(hello, supported=(1, 2)) == 2
