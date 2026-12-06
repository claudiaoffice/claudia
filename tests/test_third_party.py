"""The published list of the libraries Claudia uses (E17.9, D1852), linked from Help ▸ About, is what the lock files
say: ``scripts/third_party.py --check``."""

from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _script():
    spec = importlib.util.spec_from_file_location("third_party", ROOT / "scripts" / "third_party.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_list_of_libraries_is_what_the_lock_files_say():
    assert _script().main(["--check"]) == 0, "docs/third-party.md is out of date: run python scripts/third_party.py"


def test_the_list_names_the_servers_libraries_with_their_licences_and_leaves_out_development_tools():
    text = (ROOT / "docs" / "third-party.md").read_text(encoding="utf-8")
    assert "| fastapi | " in text
    assert "| spylls | 0.1.7 | MPL-2.0" in text
    assert "| pytest | " not in text  # a development tool, not shipped
    assert "| claudia-server | " not in text  # Claudia's own packages are not third-party


def test_a_package_that_states_no_licence_says_so():
    third_party = _script()
    assert third_party.npm_packages({"packages": {"node_modules/x": {"version": "1"}}}) == [("x", "1", "not stated")]
    assert third_party.npm_packages({"packages": {"node_modules/y": {"version": "1", "dev": True}}}) == []
