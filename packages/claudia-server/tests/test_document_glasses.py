"""The glasses of a text that runs in a process of its own (E17.6 merged into E3.15, D1965): the process reads with the
server's language packages. Where processes are forked, the forkserver has read the packages once and every text
shares them; on Windows a text's process reads them itself when its glasses first read (the owner, 2026-12-06)."""

import multiprocessing
import time

import pytest
from starlette.testclient import TestClient

from claudia_language.testing import write_packages
from claudia_server.cli import make_plan
from claudia_server.protocol import PROTOCOL_VERSION

PASSWORD = "Correct-Horse-9"
DEADLINE = 30


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.delenv("CLAUDIA_SHARED_LANGUAGES_DIR", raising=False)  # put back as it was: the server here sets it
    languages = write_packages(tmp_path / "languages")
    state, documents = tmp_path / "state", tmp_path / "documents"
    plan = make_plan(
        ["--no-tls", "--state-dir", str(state), "--plain-dir", str(documents), "--apps", "composes"]
        + ["--languages", str(languages)]
    )
    with TestClient(plan.app) as client:
        yield client


def request(ws, method, params, request_id):
    ws.send_json({"id": request_id, "method": method, "params": params})
    while True:
        frame = ws.receive_json()
        if frame.get("id") == request_id:
            return frame


def a_text_with_a_wrong_word(ws):
    ws.send_json(
        {
            "id": 1,
            "method": "hello",
            "params": {"protocol": PROTOCOL_VERSION, "user": "ann", "password": PASSWORD, "create": True},
        }
    )
    assert ws.receive_json()["ok"]
    assert request(ws, "set_language", {"language": "de"}, 2)["ok"]
    typed = {"paragraph": "b1", "start": 0, "end_paragraph": "b1", "end": 0, "text": "meine neue Adress ist"}
    assert request(ws, "replace_text", typed, 3)["ok"]


def processes_of(client):
    return client.app.state.suite.module("composes").processes


def test_a_text_in_a_process_of_its_own_wears_spelling_glasses(client):
    with client.websocket_connect("/api/composes/docs/brief/ws") as ws:
        a_text_with_a_wrong_word(ws)
        assert processes_of(client).running("composes", "brief") is not None  # in a process of its own
        deadline = time.monotonic() + DEADLINE
        while True:  # the glasses read once the typing pauses
            answer = request(ws, "glasses_wear", {"on": ["spelling"]}, 4)
            assert answer["ok"], answer
            words = [g["words"] for p in answer["result"]["paragraphs"] for g in p["glosses"]]
            if words:
                break
            assert time.monotonic() < deadline, "no gloss"
            time.sleep(0.1)
        assert words == ["Adress"]


FORKED = "forkserver" in multiprocessing.get_all_start_methods()


def fresh(code: str, env: dict | None = None) -> str:
    """What a fresh interpreter prints: the forkserver of this one started with the first test that needed it, and it
    loads nothing more after that."""
    import os  # noqa: PLC0415
    import subprocess  # noqa: PLC0415
    import sys  # noqa: PLC0415

    clean = {k: v for k, v in os.environ.items() if k != "CLAUDIA_SHARED_LANGUAGES_DIR"}  # a server's here sets it
    done = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
        env={**clean, **(env or {})},
    )
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


@pytest.mark.skipif(not FORKED, reason="only where processes are forked")
def test_a_server_that_has_language_packages_has_its_forkserver_read_them_for_every_text(tmp_path):
    languages = write_packages(tmp_path / "languages")
    code = (
        "from claudia_server.cli import make_plan\n"
        "from starlette.testclient import TestClient\n"
        f"plan = make_plan(['--no-tls', '--state-dir', {str(tmp_path / 'state')!r}, '--plain-dir', "
        f"{str(tmp_path / 'docs')!r}, '--apps', 'composes', '--languages', {str(languages)!r}])\n"
        "with TestClient(plan.app) as client:\n"
        "    print(client.app.state.suite.module('composes').processes.shares_languages)\n"
    )
    assert fresh(code) == "True"


def test_the_forkserver_s_module_reads_the_packages_it_is_named(tmp_path):
    languages = write_packages(tmp_path / "languages")
    code = (
        "from claudia_server import _shared_languages as s\n"
        "print(s.FOLDER, sorted(p.tag for p in s.LANGUAGES.packages), 'claudia' in s.DETECTORS)"
    )
    assert fresh(code, {"CLAUDIA_SHARED_LANGUAGES_DIR": str(languages)}) == f"{languages} ['de', 'en'] True"
    assert fresh("from claudia_server import _shared_languages as s\nprint(s.LANGUAGES)") == "None"


def test_a_change_of_the_detector_reaches_a_text_that_is_open(client):
    """Server settings ▸ Writing tools (D1856) apply to the next text read: a text's process is sent them again."""
    with client.websocket_connect("/api/composes/docs/brief/ws") as ws:
        a_text_with_a_wrong_word(ws)
        suite = client.app.state.suite
        running = processes_of(client).running("composes", "brief")
        told = []
        tell = running.tell
        running.tell = lambda op, **data: (told.append((op, data)), tell(op, **data))
        suite.languages.writing().detector = "stated"
        suite.share_settings()  # what Server settings ▸ Writing tools does after a change
        assert [data["shared"].writing.detector for op, data in told if op == "shared"] == ["stated"]
