"""``./run-e2e.sh`` (``scripts/run_e2e.py``): the parts that decide whether a run can go on."""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import socket
import subprocess
import sys
import time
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


def test_every_end_to_end_test_file_is_in_exactly_one_block(run_e2e):
    """PROC-92: CI runs tests/e2e block by block; a file in no block would run nowhere, one in two would run twice."""
    here = Path(__file__).parent / "e2e"
    files = sorted(path.relative_to(here).as_posix() for path in here.rglob("test_*.py"))
    named = [file for block in run_e2e.blocks().BLOCKS for file in block.files]
    assert sorted(set(named)) == sorted(named), "a file is in two blocks"
    assert sorted(named) == files, (
        f"in no block: {sorted(set(files) - set(named))}; no such file: {sorted(set(named) - set(files))}"
    )
    assert {block.risk for block in run_e2e.blocks().BLOCKS} <= set(run_e2e.blocks().RISKS)


def test_a_block_keeps_its_files_and_refuses_a_file_in_none(run_e2e, tmp_path):
    """The block is kept after ``-m`` and the Firefox filter; a test file no block names stops the run at once."""
    folder = tmp_path / "e2e"
    folder.mkdir()
    here = Path(__file__).parent / "e2e"
    for name in ("conftest.py", "blocks.py"):
        (folder / name).write_text((here / name).read_text(encoding="utf-8"), encoding="utf-8")
    first = run_e2e.blocks().BLOCKS[0]
    (folder / first.files[0]).parent.mkdir(parents=True, exist_ok=True)
    (folder / first.files[0]).write_text("def test_in_the_block():\n    pass\n", encoding="utf-8")
    other = run_e2e.blocks().BLOCKS[1].files[0]
    (folder / other).parent.mkdir(parents=True, exist_ok=True)
    (folder / other).write_text("def test_elsewhere():\n    pass\n", encoding="utf-8")
    command = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "addopts=", str(folder)]
    env = {**os.environ, "CLAUDIA_E2E_BLOCK": first.name, "CLAUDIA_E2E_CLOCK": "1"}
    ran = subprocess.run(command, cwd=tmp_path, env=env, capture_output=True, text=True, check=False)
    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert "1 passed, 1 deselected" in ran.stdout and "test_in_the_block" in ran.stdout, ran.stdout
    (folder / "test_homeless.py").write_text("def test_nowhere():\n    pass\n", encoding="utf-8")
    ran = subprocess.run(command, cwd=tmp_path, env=env, capture_output=True, text=True, check=False)
    assert ran.returncode != 0 and "test_homeless.py" in ran.stdout + ran.stderr, ran.stdout + ran.stderr


def test_the_clock_names_each_test_with_its_time_and_keeps_the_timings(tmp_path):
    """PROC-92: a line per test as it ends, and a JSON line per test in the timings file, written as it goes."""
    folder = tmp_path / "e2e"
    folder.mkdir()
    here = Path(__file__).parent / "e2e"
    for name in ("conftest.py", "blocks.py"):
        (folder / name).write_text((here / name).read_text(encoding="utf-8"), encoding="utf-8")
    (folder / "test_some.py").write_text(
        "import pytest\n\ndef test_runs():\n    pass\n\ndef test_skips():\n    pytest.skip('later')\n",
        encoding="utf-8",
    )
    timings = tmp_path / "timings.jsonl"
    env = {**os.environ, "CLAUDIA_E2E_CLOCK": "1", "CLAUDIA_E2E_TIMINGS": str(timings)}
    env.pop("GITHUB_ACTIONS", None)
    env.pop("GITHUB_STEP_SUMMARY", None)
    ran = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "addopts=", str(folder)],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert re.search(r"^  \d\d:\d\d:\d\d \+ *0:\d\d +\d+\.\d s  passed   test_runs$", ran.stdout, re.MULTILINE), (
        ran.stdout
    )
    assert "test_skips" not in ran.stdout.split("short test summary")[0].split("clock")[0], "a skip has no line"
    assert re.search(r"^■ .*e2e/test_some\.py: 1 passed, 1 skipped$", ran.stdout, re.MULTILINE), ran.stdout
    entries = [json.loads(line) for line in timings.read_text(encoding="utf-8").splitlines()]
    assert [(entry["test"].rsplit("::", 1)[1], entry["outcome"]) for entry in entries] == [
        ("test_runs", "passed"),
        ("test_skips", "skipped"),
    ]


def test_a_stuck_test_ends_the_run_and_says_where_it_was(run_e2e, tmp_path, monkeypatch, capsys):
    """PROC-93: a local run that hung waited for good and said nothing; now a test stuck for ``HANG_SECONDS`` ends the
    run as failed, with the stack of where it was waiting."""
    monkeypatch.setattr(run_e2e, "HANG_SECONDS", 2)
    (tmp_path / "test_stuck.py").write_text(
        "import time\n\ndef test_waits_for_an_answer_that_never_comes():\n    time.sleep(60)\n", encoding="utf-8"
    )
    started = time.monotonic()
    assert not _record(run_e2e, "proc-93-stuck", str(tmp_path / "test_stuck.py"))
    assert time.monotonic() - started < 40, "the run waited for the stuck test instead of ending it"
    shown = capsys.readouterr().out
    assert "Timeout" in shown and "test_waits_for_an_answer_that_never_comes" in shown, shown


def test_both_browsers_run_the_specs_once_each(run_e2e, monkeypatch):
    """PROC-93: ``--browser both`` passed "both" to the specs, which took it for Chromium: Firefox never ran."""
    runner = run_e2e.Runner(
        argparse.Namespace(shots=None, dry_run=True, browser="both", feature=None, headed=False, block=None, shard=None)
    )
    ran: list[tuple[str, str]] = []
    monkeypatch.setattr(runner, "_record", lambda name, _command, env: ran.append((name, env["CLAUDIA_E2E_BROWSER"])))
    runner.specs("extended")
    assert ran == [("specs-extended-chromium", "chromium"), ("specs-extended-firefox", "firefox")]


@pytest.mark.skipif(sys.platform != "linux", reason="only Linux lets a process ask to end with its parent")
def test_a_test_server_ends_when_the_run_that_started_it_is_killed(tmp_path):
    """PROC-93: a pytest that was killed, or ended with ``os._exit`` after a stack dump, left its servers running for
    days. A process started through ``tests/e2e/ends_with_parent.py`` ends with the one that started it."""
    guard = Path(__file__).parent / "e2e" / "ends_with_parent.py"
    started = tmp_path / "pid"
    run = (
        "import os, subprocess, sys, time\n"
        f"child = subprocess.Popen([sys.executable, {str(guard)!r}, str(os.getpid()), sys.executable, '-c',"
        " 'import time; time.sleep(120)'], start_new_session=True)\n"
        f"open({str(started)!r}, 'w').write(str(child.pid))\n"
        "time.sleep(1)\n"
        "os._exit(1)  # as faulthandler ends a stuck run: no finally, no clean-up\n"
    )
    subprocess.run([sys.executable, "-c", run], check=False, timeout=60)
    pid = int(started.read_text())
    deadline = time.monotonic() + 10
    while _alive(pid):
        assert time.monotonic() < deadline, f"the process {pid} outlived the run that started it"
        time.sleep(0.1)


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    status = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0]
    return status != "Z"  # ended, waiting only for its new parent to collect it


def test_a_server_log_is_kept_under_the_name_of_its_test(monkeypatch, tmp_path):
    """PROC-93: a server's output was in a temporary folder, gone with the run; ``./run-e2e.sh`` keeps it."""
    monkeypatch.syspath_prepend(str(Path(__file__).parent / "e2e"))
    import live  # noqa: PLC0415 - tests/e2e is on the path only here

    monkeypatch.setenv(live.SERVER_LOGS, str(tmp_path / "servers"))
    monkeypatch.setenv("PYTEST_CURRENT_TEST", "tests/e2e/specs/test_people.py::test_ann_shares[editor] (setup)")
    log = live.server_log(tmp_path / "folder", 4321)
    assert log.parent == tmp_path / "servers"
    assert re.fullmatch(r"\d{6}-4321-specs-test_people--test_ann_shares-editor\.log", log.name), log.name
    monkeypatch.delenv(live.SERVER_LOGS)
    assert live.server_log(tmp_path / "folder", 4321) == tmp_path / "folder" / "server.log"
