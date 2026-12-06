"""``./run-e2e.sh`` (``scripts/run_e2e.py``): the parts that decide whether a run can go on."""

from __future__ import annotations

import argparse
import importlib.util
import os
import re
import socket
from pathlib import Path

import pytest


def _runner(run_e2e):
    return run_e2e.Runner(argparse.Namespace(shots=None, dry_run=True))


def _record(run_e2e, name: str, tests: str) -> bool:
    """Run pytest on ``tests`` as one result of a real runner; whether it passed. The runner keeps its logs in the
    repo's state, so the log goes when the run is done."""
    runner = run_e2e.Runner(argparse.Namespace(shots=None, dry_run=False))
    try:
        return runner._record(name, run_e2e.pytest_command(tests))
    finally:
        (runner.logs / f"{name}.log").unlink(missing_ok=True)


def test_a_port_a_stopped_server_has_just_closed_is_free(run_e2e):
    """A server that closed its connections first leaves them in TIME_WAIT; the next server binds its port anyway
    (SO_REUSEADDR), so the runner must not call the port busy. It did, and every run stopped after the shared servers
    with "port 8766 is in use" (PROC-51)."""
    with socket.socket() as server:
        if os.name != "nt":
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)  # as uvicorn's asyncio server does
        server.bind(("127.0.0.1", 0))
        server.listen()
        port = server.getsockname()[1]
        client = socket.create_connection(("127.0.0.1", port))
        accepted, _ = server.accept()
        accepted.close()  # the server's side closes first: its end of the connection waits in TIME_WAIT
        client.close()
    assert _runner(run_e2e)._free(port)


def test_a_port_someone_listens_on_is_busy(run_e2e):
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        server.listen()
        assert not _runner(run_e2e)._free(server.getsockname()[1])


def test_every_browser_script_starts_its_browser_one_way():
    """Every script starts its browser through ``web/e2e/browser.cjs``, so that one variable, ``$CLAUDIA_CHROMIUM``,
    names a browser already on the computer for the Python tests and the scripts alike (CODE-17, D1453)."""
    scripts = sorted((Path(__file__).parent.parent / "web" / "e2e").glob("*.cjs"))
    own_way = [
        script.name
        for script in scripts
        if script.name != "browser.cjs"
        and re.search(r"\.launch\w*\(|process\.env\.(CHROME|CHROMIUM)\b", script.read_text())
    ]
    assert not own_way, f"these start a browser their own way, not through web/e2e/browser.cjs: {own_way}"


@pytest.mark.skipif(os.name == "nt", reason="the runner is for Linux and macOS; on Windows, WSL (scripts/run_e2e.py)")
def test_a_failed_pytest_run_names_the_tests_that_failed(run_e2e, tmp_path, capsys):
    """CI shows only what the runner prints. A run of the specs that ended "1 failed, 140 passed" printed its last 20
    lines, all of them skipped scenarios, and not which test failed (PROC-52)."""
    specs = tmp_path / "test_some_specs.py"
    specs.write_text(
        "import pytest\n\n"
        "def test_this_one_fails():\n    assert False\n\n"
        + "".join(f"@pytest.mark.skip(reason='not yet {i}')\ndef test_skipped_{i}():\n    pass\n\n" for i in range(30))
    )
    assert not _record(run_e2e, "proc-52-check", str(specs))
    assert "test_some_specs.py::test_this_one_fails" in capsys.readouterr().out


def _only_skips(tmp_path):
    specs = tmp_path / "test_only_skips.py"
    specs.write_text(
        "".join(
            f"import pytest\n\n@pytest.mark.skip(reason='no browser')\ndef test_{i}():\n    pass\n\n" for i in range(3)
        )
    )
    return str(specs)


def test_on_ci_a_pytest_run_in_which_nothing_passed_fails(run_e2e, tmp_path, capsys, monkeypatch):
    """The first Firefox job on CI was green with "71 skipped": the specs looked for Chromium, which that job does not
    install, and skipped every scenario (PROC-59). On CI a run that ran nothing is a broken setup (D1452)."""
    monkeypatch.setenv("CI", "true")
    runner = run_e2e.Runner(argparse.Namespace(shots=None, dry_run=False))
    try:
        assert not runner._record("proc-59-check", run_e2e.pytest_command(_only_skips(tmp_path)))
    finally:
        (runner.logs / "proc-59-check.log").unlink(missing_ok=True)
    assert "nothing passed" in capsys.readouterr().out
    assert not runner.results[-1].ok, "the summary at the end says it failed too"


def test_on_a_computer_a_run_that_only_skipped_is_not_a_failure(run_e2e, tmp_path, monkeypatch):
    """PROC-48: a computer without the browser is not a broken app; the run says what it skipped."""
    monkeypatch.delenv("CI", raising=False)
    assert _record(run_e2e, "proc-59-check", _only_skips(tmp_path))


def test_a_green_run_shows_what_it_skipped_and_why(run_e2e, tmp_path, capsys, monkeypatch):
    """PROC-79: CI's log of a green run said only "some tests were skipped: see its log", and that log is kept only
    when a job fails, so the list of what the specs promise and the tests do not yet check was never seen. A run shows
    every reason it skipped for, with how many tests it skipped for it, most first."""
    monkeypatch.setenv("CI", "true")
    specs = tmp_path / "test_some_skipped.py"
    reasons = ["not automated yet: Given a table", "not automated yet: Given a table", "no TeX"]
    specs.write_text(
        "import pytest\n\ndef test_this_one_runs():\n    pass\n\n"
        + "".join(f"def test_skipped_{i}():\n    pytest.skip({reason!r})\n\n" for i, reason in enumerate(reasons))
    )
    assert _record(run_e2e, "proc-79-check", str(specs))
    shown = [line.split("|", 1)[1].strip() for line in capsys.readouterr().out.splitlines() if "|" in line]
    assert shown == ["2  not automated yet: Given a table", "1  no TeX"]


def test_a_skip_is_counted_whatever_place_pytest_names(run_e2e):
    """pytest's summary names a skip's place without a line number when it has none (a module skipped at import), and
    on Windows the place starts with a drive letter and its colon (PROC-79: CI's Windows job counted nothing)."""
    lines = [
        "SKIPPED [2] tests/e2e/specs/conftest.py:123: no TeX",
        "SKIPPED [1] tests/e2e/test_greeting.py: no TeX",
        r"SKIPPED [4] C:\a\tests\test_some_skipped.py:5: not automated yet: Given a table",
    ]
    assert run_e2e.skip_reasons(lines) == [(4, "not automated yet: Given a table"), (3, "no TeX")]


def _shards():
    """``tests/e2e/conftest.py``, which is a conftest and no package."""
    spec = importlib.util.spec_from_file_location("e2e_shards", Path(__file__).parent / "e2e" / "conftest.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_shards_hold_every_file_once_and_about_as_many_tests_each():
    """PROC-83: the specs run in shards of whole files side by side; each test runs in exactly one."""
    shards = _shards()
    sizes = {"a.py": 40, "b.py": 30, "c.py": 20, "d.py": 10, "e.py": 10}
    found = shards.shards_of(sizes, 2)
    assert set().union(*found) == set(sizes) and not found[0] & found[1]
    assert sorted(sum(sizes[name] for name in shard) for shard in found) == [50, 60]
    assert shards.shards_of(sizes, 2) == found  # (the same every time, on every machine)


@pytest.mark.parametrize("text", ["0/2", "3/2", "a/b", "1"])
def test_a_shard_that_is_none_is_refused(text):
    with pytest.raises(ValueError):
        _shards().shard_spec(text)
