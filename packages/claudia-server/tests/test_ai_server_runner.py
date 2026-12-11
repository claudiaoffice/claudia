"""The main process's runner of the AI server: it starts the AI server, asks it, and watches it (D1970, D1973)."""

import argparse
import asyncio
import os
import signal
import sys

import pytest

from claudia_ai import FailureReason, ModelError, ModelRunner, Request
from claudia_ai.testing import FakeModel, FakeTime
from claudia_server.admin_api import AiRuntime
from claudia_server.ai_desk import ProviderHealth
from claudia_server.ai_server_runner import AiServerRunner, AiServerStart
from claudia_server.cli import _build_ai
from claudia_server.server_settings import ServerSettings

ECHO = ("--model-factory", "claudia_ai.testing:echo_model")


def started(*, clock=None, timeout=60.0, grace=30.0, watch_every=5.0, model=ECHO):
    health = ProviderHealth()
    runner = AiServerRunner(
        AiServerStart("echo", model, max_new_tokens=50, timeout=timeout),
        health=health,
        now=lambda: "2026-12-07T12:00:00Z",
        clock=clock or FakeTime(),
        grace=grace,
        watch_every=watch_every,
    )
    runner.start()
    return runner, health


def ask(runner, text="hi"):
    return runner.answer(Request("ann", text))


def kill(runner):
    """End the AI server as an out-of-memory kill would."""
    os.kill(runner.pid, getattr(signal, "SIGKILL", signal.SIGTERM))
    runner.wait_for_end()


async def until_answering(runner):
    """Return once the AI server's model is working on a question (it says so in its health)."""
    while await runner.answering() is None:
        pass


@pytest.fixture
def runner_and_health():
    runner, health = started()
    yield runner, health
    runner.close()


def test_a_question_is_answered_by_the_ai_server(runner_and_health):
    runner, health = runner_and_health
    assert runner.loaded() is None
    turn = asyncio.run(ask(runner, "hello"))
    assert turn.say == "hello"
    assert (runner.name, runner.remote) == ("echo", False)
    assert runner.pid != os.getpid(), "the model runs in a process of its own"
    assert health.last is None


def test_a_model_that_cannot_be_loaded_says_why(tmp_path):
    runner, _ = started(model=("--model", str(tmp_path / "nowhere"), "--device", "CPU"))
    try:
        assert "is not a folder" in runner.loaded()
        with pytest.raises(ModelError, match="is not a folder"):
            asyncio.run(ask(runner))
    finally:
        runner.close()


def test_a_question_stopped_here_stops_the_model_there(runner_and_health):
    """Without the cancel, the next question would wait behind one that nobody waits for."""
    runner, _ = runner_and_health

    async def main():
        waiting = asyncio.create_task(ask(runner, "wait"))
        await until_answering(runner)
        waiting.cancel()
        with pytest.raises(asyncio.CancelledError):
            await waiting
        return await asyncio.wait_for(ask(runner, "next"), 30)

    assert asyncio.run(main()).say == "next"


def test_a_dead_ai_server_fails_the_question_in_words_and_is_started_again(runner_and_health):
    runner, health = runner_and_health
    first = runner.pid

    async def main():
        waiting = asyncio.create_task(ask(runner, "wait"))
        await until_answering(runner)
        kill(runner)
        with pytest.raises(ModelError, match="The model stopped; try again"):
            await waiting
        failure = health.last
        return failure, await ask(runner, "again")

    failure, again = asyncio.run(main())
    assert failure is not None and failure.provider == "local" and failure.reason is FailureReason.OTHER
    assert "stopped" in failure.detail, "the AI page says what happened"
    assert again.say == "again"
    assert runner.pid != first
    assert health.last is None, "the answer after the restart cleared the failure"


def test_three_deaths_in_five_minutes_hold_it_down():
    clock = FakeTime()
    runner, health = started(clock=clock)
    try:
        for _ in range(3):
            asyncio.run(ask(runner))
            kill(runner)
            clock.advance(60)
        with pytest.raises(ModelError, match="stopped three times"):
            asyncio.run(ask(runner))
        assert runner.held and "three times" in health.last.detail
    finally:
        runner.close()


def test_deaths_further_apart_do_not_hold_it_down():
    clock = FakeTime()
    runner, _ = started(clock=clock)
    try:
        for _ in range(3):
            asyncio.run(ask(runner))
            kill(runner)
            clock.advance(200)
        assert asyncio.run(ask(runner, "still")).say == "still"
        assert not runner.held
    finally:
        runner.close()


def test_a_model_that_hangs_past_its_time_limit_is_killed():
    runner, health = started(timeout=0.2, grace=0.3, watch_every=0.05)
    first = runner.pid
    try:
        with pytest.raises(ModelError, match="The model stopped; try again"):
            asyncio.run(asyncio.wait_for(ask(runner, "hang"), 60))
        assert "did not answer" in health.last.detail
        assert asyncio.run(ask(runner, "after")).say == "after"
        assert runner.pid != first
    finally:
        runner.close()


def test_closing_ends_the_ai_server():
    runner, _ = started()
    asyncio.run(ask(runner))
    runner.close()
    assert runner.ended()
    with pytest.raises(ModelError, match="switched off"):
        asyncio.run(ask(runner))


def test_with_document_processes_the_ai_page_starts_an_ai_server(tmp_path):
    """``AiRuntime.local_runner``: in an AI server of its own when documents run in processes (D1970); a model that
    cannot be loaded there says why, as it did in this process."""
    runtime = AiRuntime(models=(), enabled=True, ai_server=True)
    with pytest.raises(ModelError, match="is not a folder"):
        runtime.local_runner(str(tmp_path / "nowhere"), "CPU", 50, 30.0)


def test_the_frozen_server_is_started_as_an_ai_server_by_its_flag(monkeypatch):
    start = AiServerStart.of_folder("/models/qwen-ov", "NPU", 64, 9.0)
    assert start.name == "qwen-ov on NPU"
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert start.command() == [
        sys.executable,
        "--ai-server",
        "--model",
        "/models/qwen-ov",
        "--device",
        "NPU",
        "--max-new-tokens",
        "64",
        "--timeout",
        "9.0",
    ]


def test_an_ai_server_that_does_not_start_says_so():
    runner = AiServerRunner(
        AiServerStart("broken", ("--model-factory", "no_such_module:nothing"), 50, 30.0),
        health=ProviderHealth(),
        now=lambda: "2026-12-07T12:00:00Z",
    )
    with pytest.raises(ModelError, match="the AI server did not start"):
        runner.start()
    assert runner.ended()


def test_a_runner_not_yet_started_has_nothing_to_tell():
    runner = AiServerRunner(
        AiServerStart("echo", ECHO, 50, 30.0), health=ProviderHealth(), now=lambda: "2026-12-07T12:00:00Z"
    )
    assert runner.loaded() == "the AI server was not started"
    assert asyncio.run(runner.answering()) is None
    assert runner.ended()
    runner.close()


def test_in_one_process_the_model_stays_in_the_servers_process(monkeypatch):
    """``--in-process-documents`` (tests, development): the model is loaded here, as before S7 (D1970)."""
    monkeypatch.setattr("claudia_server.admin_api.OpenVinoModel", lambda folder, device: FakeModel())
    runner = AiRuntime(models=(), enabled=True, ai_server=False).local_runner("/models/qwen-ov", "CPU", 50, 30.0)
    try:
        assert isinstance(runner, ModelRunner)
    finally:
        runner.close()


@pytest.mark.parametrize("document_processes", [True, False])
def test_the_ai_server_follows_the_document_processes(monkeypatch, document_processes):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    args = argparse.Namespace(
        no_ai=False,
        anthropic_key_file=None,
        anthropic_base_url=None,
        ai_model_dir=None,
        document_processes=document_processes,
    )
    _factories, runtime = _build_ai(args, [], ServerSettings(max_documents=10))
    assert runtime.ai_server is document_processes


# ---------------------------------------------------------------------------------------- what the AI page reads (S8.3)
def test_the_ai_page_reads_the_ai_server_ready_with_what_it_answers(runner_and_health):
    runner, _ = runner_and_health
    assert runner.loaded() is None
    status = runner.status()
    assert (status["state"], status["pid"], status["ends"]) == ("ready", runner.pid, 0)
    assert status["questions"] == 0 and status["answering"] is None and status["since"]

    async def main():
        waiting = asyncio.create_task(ask(runner, "wait"))
        await until_answering(runner)
        busy = await asyncio.to_thread(runner.status)
        waiting.cancel()
        return busy

    busy = asyncio.run(main())
    assert busy["questions"] == 1 and busy["answering"] is not None


def test_a_runner_not_yet_started_reads_as_not_started():
    runner = AiServerRunner(
        AiServerStart("echo", ECHO, max_new_tokens=50, timeout=60.0), health=ProviderHealth(), now=lambda: "now"
    )
    assert runner.status()["state"] == "not_started"


def test_an_ai_server_that_ended_reads_as_stopped_and_starts_with_the_next_question(runner_and_health):
    runner, _ = runner_and_health
    asyncio.run(ask(runner))
    kill(runner)
    assert runner.status()["state"] == "stopped"
    assert asyncio.run(ask(runner, "again")).say == "again"
    status = runner.status()
    assert (status["state"], status["ends"]) == ("ready", 1)


@pytest.mark.must_not_break("E3.15")
def test_an_ai_server_held_down_is_started_again_from_the_ai_page():
    """The key risk of the AI page's states: a model held down after three ends stays down until the whole AI page is
    saved again, and the administrator, told to press Start again, finds that it does nothing."""
    clock = FakeTime()
    runner, health = started(clock=clock)
    try:
        for _ in range(3):
            asyncio.run(ask(runner))
            kill(runner)
            clock.advance(60)
        with pytest.raises(ModelError, match="stopped three times"):
            asyncio.run(ask(runner))
        assert runner.status()["state"] == "held"
        runner.start_again()
        assert runner.status()["ends"] == 0
        assert asyncio.run(ask(runner, "back")).say == "back"
        assert runner.status()["state"] == "ready"
    finally:
        runner.close()
