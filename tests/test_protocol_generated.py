"""The protocol files of the web tests are what the server describes today (E11.7).

The web tests talk to one fake server (``web/tests/support/fake-server.ts``) that refuses a method, a parameter or an
event the server's own description does not have. It reads the files this checks, so a test of the web page fails
when the page and the server do not agree, and this one fails when the files are not what the server says.
"""

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location("generate_protocol", ROOT / "scripts" / "generate_protocol.py")
assert SPEC and SPEC.loader
generate_protocol = importlib.util.module_from_spec(SPEC)
sys.modules["generate_protocol"] = generate_protocol
SPEC.loader.exec_module(generate_protocol)


def test_the_checked_in_files_are_what_the_server_describes():
    stale = [
        path.name
        for path, text in generate_protocol.files().items()
        if not path.exists() or path.read_text(encoding="utf-8") != text
    ]
    assert stale == [], "run `uv run python scripts/generate_protocol.py`"
    assert generate_protocol.main(["--check"]) == 0


def test_every_app_has_its_file_and_each_file_is_json():
    for app in generate_protocol.APPS:
        data = json.loads((generate_protocol.OUT / f"{app}.json").read_text(encoding="utf-8"))
        assert data["app"] == app and data["methods"] and data["events"] and data["errors"]


def test_the_files_say_which_methods_take_a_revision():
    """`base` is the revision a change is made against; a method that does not name it must not be sent one (the
    server answers `bad_request` to a parameter it does not know), so the files say which methods take it."""
    data = json.loads((generate_protocol.OUT / "computes.json").read_text(encoding="utf-8"))
    takes = {name for name, m in data["methods"].items() if any(p["name"] == "base" for p in m["params"])}
    assert {"set_cells", "add_sheet"} <= takes and not {"undo", "redo", "lock", "chat"} & takes


def test_the_web_client_has_the_methods_and_events_as_typescript_types():
    """E3.2: the web client's requests are type-checked against the server's own description, so a method or a
    parameter renamed on the server fails `nuxt typecheck` instead of a request at run time."""
    text = generate_protocol.TYPES.read_text(encoding="utf-8")
    assert "export const PROTOCOL = 3\n" in text
    assert "export interface ComputesMethods {" in text and "export interface CreatesMethods {" in text
    assert "  set_cells: { sheet: string; cells: readonly unknown[]; base?: string | null }\n" in text
    assert "  undo: Record<string, never>\n" in text
    assert "export const COMPOSES_EVENTS = [" in text and '"command"' in text


def test_a_parameter_with_a_default_other_than_null_may_be_left_out_but_not_sent_as_null():
    method = {"params": [{"name": "limit", "type": "int", "required": False, "default": 200}]}
    assert generate_protocol.params_type(method) == "{ limit?: number }"


def test_the_web_client_has_the_declared_answers_and_event_data_as_typescript_types():
    """D1960: what a method answers and what an event carries, where the server declares it, is typed in the client."""
    text = generate_protocol.TYPES.read_text(encoding="utf-8")
    assert "export interface ComputesResults {" in text
    assert "  ping: { revision: string | null; branch: string }\n" in text
    assert "export interface EventData {" in text
    assert '  history: { type: "history"; author: string | null; can_undo: boolean;' in text


def test_a_json_schema_becomes_the_typescript_type_of_the_same_values():
    schema = {
        "type": "object",
        "properties": {
            "n": {"type": "integer"},
            "at": {"anyOf": [{"type": "string"}, {"type": "null"}]},
            "kind": {"const": "command", "type": "string"},
            "lines": {"type": "array", "items": {"$ref": "#/$defs/Line"}},
        },
        "required": ["n", "at", "kind"],
        "additionalProperties": False,
        "$defs": {"Line": {"type": "object", "properties": {"ok": {"type": "boolean"}}, "required": ["ok"]}},
    }
    assert generate_protocol.ts_of(schema) == (
        '{ n: number; at: string | null; kind: "command"; lines?: { ok: boolean }[] }'
    )


def test_an_array_of_a_union_keeps_its_brackets_and_one_of_objects_needs_none():
    union = {"type": "array", "items": {"anyOf": [{"type": "string"}, {"type": "null"}]}}
    objects = {
        "type": "array",
        "items": {
            "type": "object",
            "properties": {"a": {"anyOf": [{"type": "string"}, {"type": "null"}]}},
            "required": ["a"],
        },
    }
    assert generate_protocol.ts_of(union) == "(string | null)[]"
    assert generate_protocol.ts_of(objects) == "{ a: string | null }[]"


def test_a_choice_of_values_becomes_a_union_of_literals():
    assert generate_protocol.ts_of({"enum": ["do", "undo", "redo"], "type": "string"}) == '"do" | "undo" | "redo"'
