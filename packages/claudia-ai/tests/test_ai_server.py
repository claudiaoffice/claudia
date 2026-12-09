"""The AI server: the local model behind a REST API, version 1 (D1970, D1971, D1972)."""

import asyncio
import io
import json
import os
import subprocess
import sys
import threading

import httpx
import pytest

from claudia_ai import ModelError, Request, request_to_json
from claudia_ai.server import ModelService, _arguments, _loader, create_app, main
from claudia_ai.testing import FakeModel, FakeTime, Hold

KEY = "the key"
AUTH = {"Authorization": f"Bearer {KEY}"}


def question(text="hi", document="d1"):
    return {"document": document, "request": request_to_json(Request("ann", text))}


def run(coro):
    return asyncio.run(coro)


async def served(model, *, load=None, **options):
    """A started service around ``model`` (or what ``load`` gives) and a client of its app."""
    service = ModelService(load or (lambda: model), **options)
    await service.start()
    transport = httpx.ASGITransport(app=create_app(service, KEY))
    return service, httpx.AsyncClient(transport=transport, base_url="http://ai")


async def ready(service, client):
    await service.loaded()
    return client


def held_load(model):
    """A loader that waits until the test lets it go, and the hold."""
    hold = Hold()
    hold.hold()

    def load():
        hold.wait_until_free()
        return model

    return load, hold


def test_a_question_is_answered():
    async def main():
        service, client = await served(FakeModel(lambda m: "Hello, " + m[-1]["content"]))
        async with client:
            answer = await client.put("/v1/questions/q1", json=question("Ann"), headers=AUTH)
        service.close()
        return answer

    answer = run(main())
    assert answer.status_code == 200 and answer.json()["turn"]["say"] == "Hello, Ann"


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("PUT", "/v1/questions/q1"),
        ("DELETE", "/v1/questions/q1"),
        ("GET", "/v1/health"),
        ("GET", "/v1/model"),
        ("POST", "/v1/tokens"),
    ],
)
@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer another key"}, {"Authorization": KEY}])
def test_nothing_is_answered_without_the_key(method, path, headers):
    model = FakeModel()

    async def main():
        service, client = await served(model)
        async with client:
            answer = await client.request(method, path, json=question(), headers=headers)
        service.close()
        return answer

    assert run(main()).status_code == 401
    assert model.calls == []


def test_health_says_loading_then_ready():
    model = FakeModel()
    load, hold = held_load(model)

    async def main():
        service, client = await served(model, load=load)
        async with client:
            before = (await client.get("/v1/health", headers=AUTH)).json()
            model_before = await client.get("/v1/model", headers=AUTH)
            asked = asyncio.create_task(client.put("/v1/questions/q1", json=question(), headers=AUTH))
            await hold.begun()
            hold.let_go()
            answer = await asked
            after = (await client.get("/v1/health", headers=AUTH)).json()
        service.close()
        return before, model_before, answer, after

    before, model_before, answer, after = run(main())
    assert before == {"state": "loading", "sentence": "The model is loading.", "answering": None, "questions": 0}
    assert model_before.status_code == 503 and model_before.json()["error"]["kind"] == "loading"
    assert answer.status_code == 200, "a question asked while the model loads waits for it"
    assert after == {"state": "ready", "sentence": "fake model is ready.", "answering": None, "questions": 0}


def test_a_model_that_fails_to_load_says_why_to_health_and_to_every_question():
    def load():
        raise ModelError("qwen-ov holds no OpenVINO model")

    async def main():
        service, client = await served(None, load=load)
        async with client:
            await service.loaded()
            health = (await client.get("/v1/health", headers=AUTH)).json()
            answer = await client.put("/v1/questions/q1", json=question(), headers=AUTH)
        service.close()
        return health, answer

    health, answer = run(main())
    assert health == {
        "state": "failed",
        "sentence": "qwen-ov holds no OpenVINO model",
        "answering": None,
        "questions": 0,
    }
    assert answer.status_code == 503
    assert answer.json()["error"] == {"kind": "error", "sentence": "qwen-ov holds no OpenVINO model"}


def test_the_model_tells_its_window_and_counts_a_request():
    model = FakeModel(window=4096)

    async def main():
        service, client = await served(model, max_new_tokens=300, timeout=60)
        async with client:
            await ready(service, client)
            about = (await client.get("/v1/model", headers=AUTH)).json()
            tokens = await client.post(
                "/v1/tokens", json={"request": question("one two three")["request"]}, headers=AUTH
            )
        service.close()
        return about, tokens

    about, tokens = run(main())
    assert about == {"name": "fake model", "window": 4096, "max_new_tokens": 300, "timeout": 60}
    counted = tokens.json()["tokens"]
    assert counted == model.count_tokens(service_messages("one two three")), "what the model would read, all of it"


def service_messages(text):
    from claudia_ai import Agent  # noqa: PLC0415 - only this helper needs it

    return Agent().messages(Request("ann", text))


def test_a_model_that_cannot_count_says_so():
    model = FakeModel()
    model.count_tokens = None  # a model of a kind that does not count

    async def main():
        service, client = await served(model)
        async with client:
            await ready(service, client)
            about = (await client.get("/v1/model", headers=AUTH)).json()
            tokens = await client.post("/v1/tokens", json={"request": question()["request"]}, headers=AUTH)
        service.close()
        return about, tokens

    about, tokens = run(main())
    assert about["window"] is None
    assert tokens.status_code == 501 and tokens.json()["error"]["kind"] == "not_counted"


def test_past_the_waiting_questions_one_more_is_refused_at_once():
    model = FakeModel()
    model.hold()

    async def main():
        service, client = await served(model, max_waiting=0)
        async with client:
            running = asyncio.create_task(client.put("/v1/questions/q1", json=question(), headers=AUTH))
            await model.begun()
            health = (await client.get("/v1/health", headers=AUTH)).json()
            refused = await client.put("/v1/questions/q2", json=question(), headers=AUTH)
            model.let_go()
            answer = await running
        service.close()
        return refused, answer, health

    refused, answer, health = run(main())
    assert health["questions"] == 1 and health["answering"] is not None, "the AI page reads what it answers"
    assert refused.status_code == 503
    assert refused.json()["error"] == {"kind": "busy", "sentence": "The ai is busy; try again in a moment."}
    assert answer.status_code == 200, "the question that was running is answered"


def test_a_cancelled_question_stops_the_model():
    model = FakeModel()
    model.hold()

    async def main():
        service, client = await served(model)
        async with client:
            asked = asyncio.create_task(client.put("/v1/questions/q1", json=question(), headers=AUTH))
            await model.begun()
            cancelled = await client.delete("/v1/questions/q1", headers=AUTH)
            answer = await asked
            unknown = await client.delete("/v1/questions/q1", headers=AUTH)
        service.close()
        return cancelled, answer, unknown

    cancelled, answer, unknown = run(main())
    assert cancelled.status_code == 204
    assert answer.status_code == 409 and answer.json()["error"]["kind"] == "cancelled"
    assert model.stopped_early, "the model stopped at its next token"
    assert unknown.status_code == 404, "a question that is over cannot be cancelled"


def test_a_question_id_is_asked_only_once_at_a_time():
    model = FakeModel()
    model.hold()

    async def main():
        service, client = await served(model)
        async with client:
            asked = asyncio.create_task(client.put("/v1/questions/q1", json=question(), headers=AUTH))
            await model.begun()
            again = await client.put("/v1/questions/q1", json=question(), headers=AUTH)
            model.let_go()
            await asked
        service.close()
        return again

    again = run(main())
    assert again.status_code == 409 and again.json()["error"]["kind"] == "asked"


def test_errors_of_the_model_keep_their_kind():
    clock = FakeTime()
    failing = FakeModel(lambda m: RuntimeError("out of memory"))
    slow = FakeModel(delay=5, clock=clock)

    async def ask(model, **options):
        service, client = await served(model, **options)
        async with client:
            answer = await client.put("/v1/questions/q1", json=question(), headers=AUTH)
        service.close()
        return answer

    failed = run(ask(failing))
    timed_out = run(ask(slow, timeout=1, clock=clock))
    assert failed.status_code == 500
    assert failed.json()["error"] == {"kind": "error", "sentence": "the model failed: out of memory"}
    assert timed_out.status_code == 504 and timed_out.json()["error"]["kind"] == "timeout"


@pytest.mark.parametrize("body", [{"request": {"text": "no asker"}}, {"document": "d1"}, ["not", "an", "object"]])
def test_a_question_that_cannot_be_read_is_refused(body):
    model = FakeModel()

    async def main():
        service, client = await served(model)
        async with client:
            answer = await client.put("/v1/questions/q1", json=body, headers=AUTH)
        service.close()
        return answer

    answer = run(main())
    assert answer.status_code == 400 and answer.json()["error"]["kind"] == "unreadable"
    assert model.calls == []


def test_the_program_listens_on_loopback_and_tells_its_port():
    """``python -m claudia_ai.server``: the key on its first line of input, the port on its first line of output."""
    process = subprocess.Popen(  # noqa: S603 - our own interpreter and module
        [sys.executable, "-m", "claudia_ai.server", "--model-factory", "claudia_ai.testing:echo_model"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        process.stdin.write(KEY + "\n")
        process.stdin.flush()
        told = json.loads(process.stdout.readline())
        base = f"http://127.0.0.1:{told['port']}"
        answer = httpx.put(f"{base}/v1/questions/q1", json=question("ping"), headers=AUTH, timeout=30)
        refused = httpx.get(f"{base}/v1/health", timeout=30)
    finally:
        process.stdin.close()  # the end of its input ends it: its parent is gone
        process.wait(timeout=30)
    assert answer.json()["turn"]["say"] == "ping"
    assert refused.status_code == 401
    assert process.returncode == 0


def test_a_question_whose_asker_gives_up_stops_the_model():
    """When the connection that asked goes away (the main process cancels its call), the model stops too."""
    model = FakeModel()
    model.hold()

    async def main():
        service = ModelService(lambda: model)
        await service.start()
        asked = asyncio.create_task(service.ask("q1", "d1", Request("ann", "hi")))
        await model.begun()
        asked.cancel()
        with pytest.raises(asyncio.CancelledError):
            await asked
        gone = service.cancel("q1")
        service.close()
        return gone

    assert run(main()) is False, "the question is over"
    assert model.stopped_early


def test_a_model_that_breaks_while_loading_is_told_in_words():
    def load():
        raise RuntimeError("no GPU")

    async def main():
        service, client = await served(None, load=load)
        async with client:
            await service.loaded()
            health = (await client.get("/v1/health", headers=AUTH)).json()
            about = await client.get("/v1/model", headers=AUTH)
        service.close()
        return health, about

    health, about = run(main())
    assert health == {
        "state": "failed",
        "sentence": "The model cannot be loaded: no GPU",
        "answering": None,
        "questions": 0,
    }
    assert about.status_code == 503 and about.json()["error"]["kind"] == "error"


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("PUT", "/v1/questions/q1", b"not json"),
        ("POST", "/v1/tokens", b"not json"),
        ("POST", "/v1/tokens", b'{"request": {"text": "no asker"}}'),
        ("POST", "/v1/tokens", b"[1]"),
    ],
)
def test_a_body_that_cannot_be_read_is_refused(method, path, body):
    async def main():
        service, client = await served(FakeModel())
        async with client:
            answer = await client.request(method, path, content=body, headers=AUTH)
        service.close()
        return answer

    answer = run(main())
    assert answer.status_code == 400 and answer.json()["error"]["kind"] == "unreadable"


def test_the_program_runs_until_its_input_ends(monkeypatch):
    """``main`` in this process: the key read, the port told, answers given, and the end when the input ends."""
    key_in, key_out = os.pipe()
    port_in, port_out = os.pipe()
    monkeypatch.setattr(sys, "stdin", os.fdopen(key_in, "r"))
    monkeypatch.setattr(sys, "stdout", os.fdopen(port_out, "w"))
    ended = []
    running = threading.Thread(
        target=lambda: ended.append(main(["--model-factory", "claudia_ai.testing:echo_model", "--max-waiting", "2"]))
    )
    running.start()
    with os.fdopen(key_out, "w") as feed, os.fdopen(port_in, "r") as told:
        feed.write(KEY + "\n")
        feed.flush()
        port = json.loads(told.readline())["port"]
        answer = httpx.put(f"http://127.0.0.1:{port}/v1/questions/q1", json=question("pong"), headers=AUTH, timeout=30)
    running.join(timeout=30)
    assert answer.json()["turn"]["say"] == "pong"
    assert ended == [0]


def test_the_program_wants_its_key(monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO(""))
    assert main(["--model-factory", "claudia_ai.testing:echo_model"]) == 2
    assert "the key is missing" in capsys.readouterr().err


def test_the_program_loads_an_openvino_model_from_its_folder(tmp_path):
    load = _loader(_arguments(["--model", str(tmp_path / "nowhere"), "--device", "CPU"]))
    with pytest.raises(ModelError, match="is not a folder"):
        load()


def test_an_asker_that_goes_away_stops_its_question(monkeypatch):
    """The asker's connection closes (the main process gave the question up): the model stops, and the next question
    is not stuck behind it."""
    key_in, key_out = os.pipe()
    port_in, port_out = os.pipe()
    monkeypatch.setattr(sys, "stdin", os.fdopen(key_in, "r"))
    monkeypatch.setattr(sys, "stdout", os.fdopen(port_out, "w"))
    running = threading.Thread(target=lambda: main(["--model-factory", "claudia_ai.testing:echo_model"]))
    running.start()
    with os.fdopen(key_out, "w") as feed, os.fdopen(port_in, "r") as told:
        feed.write(KEY + "\n")
        feed.flush()
        base = f"http://127.0.0.1:{json.loads(told.readline())['port']}"

        async def ask_and_go():
            async with httpx.AsyncClient(base_url=base, headers=AUTH, timeout=30) as client:
                waiting = asyncio.create_task(client.put("/v1/questions/q1", json=question("wait")))
                while (await client.get("/v1/health")).json()["answering"] is None:
                    pass
                waiting.cancel()
                with pytest.raises(asyncio.CancelledError):
                    await waiting
            async with httpx.AsyncClient(base_url=base, headers=AUTH, timeout=30) as client:
                return await client.put("/v1/questions/q2", json=question("next"))

        answer = run(ask_and_go())
    running.join(timeout=30)
    assert answer.json()["turn"]["say"] == "next"
