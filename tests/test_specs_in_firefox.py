"""Which spec scenarios the Firefox run takes (``./run-e2e.sh specs --browser firefox``, CI's Firefox job)."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _collected_in_firefox() -> set[str]:
    # --collect-only with the project's own -q (addopts): one test id a line
    run = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/e2e/specs", "-m", "core or extended", "--collect-only"],
        cwd=ROOT,
        env={**os.environ, "CLAUDIA_E2E_BROWSER": "firefox"},
        capture_output=True,
        text=True,
        check=True,
    )
    return {line.split("::", 1)[1] for line in run.stdout.splitlines() if "::" in line}


def test_every_core_scenario_runs_in_firefox_and_firefox_adds_extended_ones():
    """PROC-80: Firefox is the main browser people use the web app in (PROC-59), and every @core journey must work in
    it, yet 243 of 430 @core scenarios were never run there because nobody had tagged them @firefox (D2020). The
    examples are one @core scenario without @firefox, one @extended scenario with it and one without."""
    collected = _collected_in_firefox()
    assert "test_the_server_says_the_setup_code_where_only_its_operator_looks" in collected  # @core
    assert "test_a_font_that_came_with_the_file_is_moved_to_the_server_from_its_line" in collected  # @extended @firefox
    assert "test_the_code_may_be_typed_in_lower_case_with_spaces_and_with_o_for_zero" not in collected  # @extended


def test_no_step_file_skips_a_scenario_because_of_the_browser():
    """D2020: which scenarios run in Firefox is decided in one place, ``conftest.py``. Two fixtures skipped every
    scenario of their file in Firefox ("these scenarios are not tagged @firefox"), which hid @core ones."""
    asking = [
        path.name
        for path in (ROOT / "tests" / "e2e" / "specs").glob("*.py")
        if path.name != "conftest.py" and re.search(r"\bBROWSER\b", path.read_text(encoding="utf-8"))
    ]
    assert not asking, f"step files that look at the browser: {asking}"
