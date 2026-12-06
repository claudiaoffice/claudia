"""What several repository tests share."""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path
from types import ModuleType

import pytest


@pytest.fixture(scope="session")
def run_e2e() -> ModuleType:
    """``scripts/run_e2e.py``, the runner of the end-to-end tests, loaded as a module (it is a script)."""
    spec = importlib.util.spec_from_file_location("run_e2e", Path(__file__).parent.parent / "scripts" / "run_e2e.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # its dataclasses look themselves up there
    spec.loader.exec_module(module)
    return module


@pytest.hookimpl(trylast=True)  # after tests/e2e/specs/conftest.py has marked what skips and what is pending
def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """``CLAUDIA_E2E_PART=K/N`` keeps the K-th of N parts of what was collected, for ``./run-e2e.sh regression --part``,
    with which CI runs the end-to-end tests in two jobs (PROC-83). A file stays whole, so its servers start once; the
    files are dealt to the parts by the tests in them that run (a skipped or pending one costs next to nothing), the
    biggest first, each to the part with the fewest so far."""
    part = os.environ.get("CLAUDIA_E2E_PART")
    if not part:
        return
    which, of = (int(n) for n in part.split("/"))
    files: dict[Path, list[pytest.Item]] = {}
    for item in items:
        files.setdefault(item.path, []).append(item)

    def runs(file: list[pytest.Item]) -> int:
        return sum(1 for item in file if not any(any(item.iter_markers(name)) for name in ("skip", "xfail")))

    loads = [0] * of
    mine: set[Path] = set()
    for path, file in sorted(files.items(), key=lambda entry: (-runs(entry[1]), str(entry[0]))):
        least = loads.index(min(loads))
        loads[least] += runs(file)
        if least == which - 1:
            mine.add(path)
    kept = [item for item in items if item.path in mine]
    config.hook.pytest_deselected(items=[item for item in items if item.path not in mine])
    items[:] = kept
