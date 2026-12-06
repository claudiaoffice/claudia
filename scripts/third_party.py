"""The published list of the libraries Claudia uses (E17.9, D1852): ``docs/third-party.md``, linked from Help ▸ About.

``uv run python scripts/third_party.py``          write the list
``uv run python scripts/third_party.py --check``  fail when the list is not what the lock files say

Made from the lock files, so it names exactly what a build installs: the Python packages the server and its apps need
(``uv.lock``: everything the workspace's own packages depend on, development tools left out) and the npm packages of
the web app (``web/package-lock.json``, those not marked ``dev``). A Python package's licence is read from its installed
metadata (``License-Expression``, else a short ``License``, else its licence classifiers), an npm package's from the
lock. "not stated" means the package does not say. The language data has its own list, Help ▸ About ▸ Data and
licences, read from the server's packages.
"""

from __future__ import annotations

import json
import sys
import tomllib
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIST = ROOT / "docs" / "third-party.md"
#: A ``License`` field longer than this is the licence's whole text, not its name.
SHORT = 60
#: Packages whose metadata says something other than the licence file they ship, which is what binds.
CORRECTED = {
    "spylls": "MPL-2.0 (its LICENSE file; its classifier says MIT)",
}


def _licence(name: str) -> str:
    if name in CORRECTED:
        return CORRECTED[name]
    try:
        meta = metadata.metadata(name)
    except metadata.PackageNotFoundError:
        return "not installed here"
    expression = meta.get("License-Expression")
    if expression:
        return expression
    plain = (meta.get("License") or "").strip()
    if plain and plain.upper() != "UNKNOWN" and len(plain) <= SHORT and "\n" not in plain:
        return plain
    classifiers = [c.rsplit(" :: ", 1)[-1] for c in meta.get_all("Classifier") or [] if c.startswith("License ::")]
    return ", ".join(c for c in classifiers if c != "OSI Approved") or "not stated"


def python_packages(lock: dict) -> list[tuple[str, str]]:
    """(name, version) of every package the workspace's own packages need at run time, by name."""
    packages = {p["name"]: p for p in lock["package"]}
    ours = {name for name, p in packages.items() if "editable" in p["source"] or "virtual" in p["source"]}
    wanted: set[str] = set()
    todo = [d["name"] for name in ours for d in packages[name].get("dependencies", [])]
    while todo:
        name = todo.pop()
        if name in wanted or name in ours:
            continue
        wanted.add(name)
        todo += [d["name"] for d in packages[name].get("dependencies", [])]
    return sorted((name, packages[name]["version"]) for name in wanted)


def npm_packages(lock: dict) -> list[tuple[str, str, str]]:
    """(name, version, licence) of every package of the web app that is not only for its development."""
    found = {}
    for path, package in lock["packages"].items():
        if not path.startswith("node_modules/") or package.get("dev"):
            continue
        name = path.rsplit("node_modules/", 1)[1]
        found[(name, package.get("version", ""))] = str(package.get("license") or "not stated")
    return sorted((name, version, licence) for (name, version), licence in found.items())


def render() -> str:
    """The text of ``docs/third-party.md``."""
    python = python_packages(tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8")))
    npm = npm_packages(json.loads((ROOT / "web" / "package-lock.json").read_text(encoding="utf-8")))
    lines = [
        "# Libraries Claudia uses",
        "",
        "Made by `scripts/third_party.py` from `uv.lock` and `web/package-lock.json`; do not edit.",
        "The language data the writing tools read (dictionaries, thesauri, word frequencies) is listed in",
        "Help ▸ About ▸ Data and licences.",
        "",
        f"## The server and its apps (Python, {len(python)} packages)",
        "",
        "| Package | Version | Licence |",
        "|---|---|---|",
        *(f"| {name} | {version} | {_licence(name)} |" for name, version in python),
        "",
        f"## The web app (npm, {len(npm)} packages)",
        "",
        "| Package | Version | Licence |",
        "|---|---|---|",
        *(f"| {name} | {version} | {licence} |" for name, version, licence in npm),
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    text = render()
    if "--check" in args:
        if not LIST.is_file() or LIST.read_text(encoding="utf-8") != text:
            print(f"{LIST.relative_to(ROOT)} is out of date: run python scripts/third_party.py", file=sys.stderr)
            return 1
        return 0
    LIST.write_text(text, encoding="utf-8")
    print(f"wrote {LIST.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
