"""Write what the web client and its tests know of the server's protocol, from the server's own description.

``uv run python scripts/generate_protocol.py``          rewrite ``web/tests/support/protocol/<app>.json`` and
                                                        ``web/app/lib/protocol.generated.ts``
``uv run python scripts/generate_protocol.py --check``  fail if a checked-in file is not what this would write

The server describes its protocol (``MethodTable.describe``, served at ``/api/<app>/protocol``): the methods with
their parameters, the events, the errors. The web tests talk to one fake server (``web/tests/support/fake-server.ts``)
that refuses a method, a parameter or an event this description does not have, so a method, parameter or event that
is renamed on the server breaks a web test instead of slipping through. The fake reads these files, and
``tests/test_protocol_generated.py`` sees to it that they are what the server describes today.

The web client's requests are type-checked against the same description (E3.2): ``protocol.generated.ts`` holds,
for each app, every method with the types of its parameters, and the names of the events; and, where the server
declares them (D2161), what a method answers (``result``) and what an event carries (``event_data``).

Only what the fake needs is kept (the names, the types, whether a parameter is required, whether a method changes the
document, what running it does); the long texts of the description stay on the server.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "web" / "tests" / "support" / "protocol"
TYPES = ROOT / "web" / "app" / "lib" / "protocol.generated.ts"
APPS = ("computes", "composes", "creates")

# The TypeScript type of each parameter type of the description (its ``param_types``). An object or an array is not
# described further, so its contents stay unknown.
TS_TYPES = {
    "int": "number",
    "number": "number",
    "bool": "boolean",
    "str": "string",
    "text": "string",
    "dict": "object",
    "list": "readonly unknown[]",
    "any": "unknown",
    "revision": "string",
    "regions": "readonly object[]",
    "font": "string",
    "image": "string",
}


def described() -> dict[str, dict]:
    """What a server that hosts every app says at ``/api/<app>/protocol``, by app."""
    from starlette.testclient import TestClient

    from claudia_server.cli import make_plan

    with tempfile.TemporaryDirectory() as state:
        plan = make_plan(["--no-tls", "--state-dir", state, "--allow-host", "testserver"])
        with TestClient(plan.app) as client:
            answers = {app: client.get(f"/api/{app}/protocol") for app in APPS}
    for app, answer in answers.items():
        if answer.status_code != 200:
            raise SystemExit(f"/api/{app}/protocol answered {answer.status_code}")
    return {app: answer.json() for app, answer in answers.items()}


def render(app: str, description: dict) -> str:
    """The file of one app: one method to a line, in the order of the names, so a change shows as a changed line."""
    methods = {
        name: {
            "write": method["write"],
            "effect": method["effect"],
            "params": [{"name": p["name"], "type": p["type"], "required": p["required"]} for p in method["params"]],
        }
        for name, method in sorted(description["methods"].items())
    }
    lines = [
        "{",
        f'  "protocol": {description["protocol"]},',
        f'  "app": {json.dumps(app)},',
        f'  "events": {json.dumps(sorted(description["events"]))},',
        f'  "errors": {json.dumps(sorted(description["errors"]))},',
        '  "methods": {',
    ]
    entries = [f"    {json.dumps(name)}: {json.dumps(method)}" for name, method in methods.items()]
    lines.append(",\n".join(entries))
    lines += ["  }", "}", ""]
    return "\n".join(lines)


def params_type(method: dict) -> str:
    """The TypeScript type of a method's parameters. One left out takes its default; only one whose default is
    ``null`` may also be sent as ``null``."""
    fields = []
    for param in method["params"]:
        ts = TS_TYPES[param["type"]]
        if param["required"]:
            fields.append(f"{param['name']}: {ts}")
        else:
            fields.append(f"{param['name']}?: {ts}" + (" | null" if param["default"] is None else ""))
    return "{ " + "; ".join(fields) + " }" if fields else "Record<string, never>"


_TS_SCALARS = {"string": "string", "integer": "number", "number": "number", "boolean": "boolean", "null": "null"}


def _resolved(schema: dict, defs: dict) -> dict:
    """The schema itself, or the one in ``defs`` that its ``$ref`` points to."""
    return defs[schema["$ref"].rsplit("/", 1)[-1]] if "$ref" in schema else schema


def ts_of(schema: dict, defs: dict | None = None) -> str:
    """The TypeScript type of the values a JSON Schema allows, for the schemas the server writes (pydantic's, of
    closed ``TypedDict`` shapes): objects, arrays, ``anyOf``, ``const``, ``enum``, ``$ref`` into ``$defs``, scalars."""
    defs = schema.get("$defs", defs or {})
    schema = _resolved(schema, defs)
    if "const" in schema:
        return json.dumps(schema["const"])
    if "enum" in schema:
        return " | ".join(json.dumps(value) for value in schema["enum"])
    if "anyOf" in schema:
        return " | ".join(ts_of(member, defs) for member in schema["anyOf"])
    kind = schema.get("type")
    if kind == "array":
        items = _resolved(schema["items"], defs)
        item = ts_of(items, defs)
        return f"({item})[]" if "anyOf" in items else f"{item}[]"
    if kind == "object" and "properties" in schema:
        required = set(schema.get("required", ()))
        fields = [
            f"{name}{'' if name in required else '?'}: {ts_of(field, defs)}"
            for name, field in schema["properties"].items()
        ]
        return "{ " + "; ".join(fields) + " }"
    if kind == "object":
        return "object"
    return _TS_SCALARS[kind]


def render_types(descriptions: dict[str, dict]) -> str:
    """``protocol.generated.ts``: per app, its methods with their parameters and its events, in the order of the
    names, so a change on the server shows as a changed line."""
    versions = {description["protocol"] for description in descriptions.values()}
    if len(versions) != 1:
        raise SystemExit(f"the apps describe different protocol versions: {sorted(versions)}")
    lines = [
        "// Generated by `uv run python scripts/generate_protocol.py` from what the server describes at",
        "// /api/<app>/protocol (E3.2). Do not edit: tests/test_protocol_generated.py fails when it is not what the",
        "// server says. What a method answers and what an event carries is here where the server declares it (D2161).",
        "",
        "/** The version of the protocol these types describe. */",
        f"export const PROTOCOL = {versions.pop()}",
    ]
    lines += _effects(descriptions)
    for app, description in descriptions.items():
        title = app.capitalize()
        methods = sorted(description["methods"].items())
        lines += ["", f"/** The methods of {app}, each with its parameters. */", f"export interface {title}Methods {{"]
        lines += [f"  {name}: {params_type(method)}" for name, method in methods]
        lines += ["}", "", f"/** What the methods of {app} answer, where the server declares it (D2161). */"]
        lines += [f"export interface {title}Results {{"]
        lines += [f"  {name}: {ts_of(method['result'])}" for name, method in methods if "result" in method]
        lines += ["}", "", f"/** The events {app} sends. */", f"export const {app.upper()}_EVENTS = ["]
        lines += [f"  {json.dumps(name)}," for name in sorted(description["events"])]
        lines += ["] as const"]
    lines += ["", "/** What the events carry, where the server declares it (D2161). */", "export interface EventData {"]
    lines += [f"  {name}: {ts_of(schema)}" for name, schema in sorted(_event_data(descriptions).items())]
    lines += ["}"]
    return "\n".join(lines) + "\n"


def _effects(descriptions: dict[str, dict]) -> list[str]:
    """What running each method does to the document (D2026), one map for every app: a method of the same name does
    the same in each, and the window decides from it what to refuse in the print preview and what a replay asks."""
    from claudia_server.protocol import Effect

    effects: dict[str, str] = {}
    for app, description in descriptions.items():
        for name, method in description["methods"].items():
            if effects.setdefault(name, method["effect"]) != method["effect"]:
                raise SystemExit(f"{name} has the effect {effects[name]} in one app and {method['effect']} in {app}")
    union = " | ".join(json.dumps(effect.value) for effect in Effect)
    lines = ["", "/** What running a method does to the document (D2026). */", f"export type Effect = {union}"]
    lines += ["", "/** The effect of every method of every app (D2026). */"]
    lines += ["export const EFFECTS: Readonly<Record<string, Effect>> = {"]
    lines += [f"  {name}: {json.dumps(effect)}," for name, effect in sorted(effects.items())]
    lines += ["}"]
    return lines


def _event_data(descriptions: dict[str, dict]) -> dict[str, dict]:
    """The declared data of the events, which every app shares (``protocol.EVENT_DATA``)."""
    shared = [description["event_data"] for description in descriptions.values()]
    if any(data != shared[0] for data in shared):
        raise SystemExit("the apps declare different data for the same events")
    return shared[0]


def files() -> dict[Path, str]:
    """Every file this writes, with its text."""
    descriptions = described()
    written = {OUT / f"{app}.json": render(app, description) for app, description in descriptions.items()}
    written[TYPES] = render_types(descriptions)
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="fail if a file is out of date")
    args = parser.parse_args(argv)
    wanted = files()
    if args.check:
        stale = [path for path, text in wanted.items() if not path.exists() or path.read_text(encoding="utf-8") != text]
        for path in stale:
            print(f"{path.relative_to(ROOT)} is out of date: run `uv run python scripts/generate_protocol.py`")
        return 1 if stale else 0
    OUT.mkdir(parents=True, exist_ok=True)
    for path, text in wanted.items():
        path.write_text(text, encoding="utf-8")
        print(f"wrote {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
