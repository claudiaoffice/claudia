"""The server reaches an office format only through its ``OfficeFormat`` (E3.17, D1821, A2 of the grilling of
2026-12-01): the readers, writers, patchers and loss functions of the io packages are their own business, and their
own tests', so the rules of patching and of losses cannot drift apart again in the server."""

from __future__ import annotations

import ast
import re
from pathlib import Path

SERVER = Path(__file__).resolve().parents[1] / "src" / "claudia_server"
IO_PACKAGES = {"claudia_composes_io", "claudia_computes_io", "claudia_creates_io"}
#: The loose functions of a format: its reader, writer, patcher and what they lose.
LOOSE = re.compile(
    r"^(\w+_to_(docx|odt|xlsx|ods|pptx|odp|text|workbook|slides)"
    r"|apply_edits_to_\w+|\w+_(import|export)_losses|\w+_unwritten_changes)$"
)


def _loose_imports(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module in IO_PACKAGES:
            found += [f"{node.module}.{alias.name}" for alias in node.names if LOOSE.match(alias.name)]
        if isinstance(node, ast.Attribute) and LOOSE.match(node.attr):
            found.append(node.attr)
    return found


def test_no_server_module_uses_a_format_s_own_functions():
    used = {str(path.relative_to(SERVER)): names for path in SERVER.rglob("*.py") if (names := _loose_imports(path))}
    assert used == {}
