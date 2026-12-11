"""The test of E3.15 S7 that must not break (#710, #889, D1970, D1973): the AI server is killed while it answers.

The person who asked reads why, another document goes on answering at once, the AI page says what happened, and the
next question starts a new AI server and is answered. Over real sockets, with document processes and a real AI server
(a fake model in it), as ``python -m claudia_server`` runs them.
"""

import asyncio
import json
import os
import signal
import time
from types import SimpleNamespace

import pytest
from test_document_crash import DEADLINE, Running, answer_to, enter

from claudia_server.admin_api import _ai_state
from claudia_server.ai_server_runner import AiServerRunner, AiServerStart
from claudia_server.server_settings import AiSettings

ECHO = AiServerStart("echo model", ("--model-factory", "claudia_ai.testing:echo_model"), 50, 60.0)


async def ai_says(ws):
    """The next thing the ai says in the chat of ``ws``."""
    async with asyncio.timeout(DEADLINE):
        while True:
            frame = json.loads(await ws.recv())
            if frame.get("event") == "chat" and frame["data"].get("author") == "ai":
                return frame["data"]["text"]


async def until_answering(runner):
    """Return once the AI server's model works on a question."""
    async with asyncio.timeout(DEADLINE):
        while await runner.answering() is None:
            pass


def the_ai_page(desk):
    """What the AI page shows of the server's providers (``_ai_state``)."""
    return _ai_state(SimpleNamespace(ai_runtime=SimpleNamespace(desk=desk), settings=SimpleNamespace(ai=AiSettings())))


@pytest.mark.must_not_break("E3.15")
def test_an_ai_server_killed_while_it_answers_takes_no_document_with_it_and_comes_back(tmp_path):
    """The key risk of S7: the model crashes (an out-of-memory kill) and takes documents with it, leaves the person
    waiting for ever, or never answers again."""

    async def scenario(running, runner, desk):
        text = await enter(running, "composes", "notes", create=True)
        other = await enter(running, "computes", "budget", create=True)
        await text.send(json.dumps({"id": 1, "method": "chat", "params": {"text": "@ai wait"}}))
        await until_answering(runner)
        killed = runner.pid
        os.kill(killed, getattr(signal, "SIGKILL", signal.SIGTERM))
        asked = time.perf_counter()
        assert (await answer_to(other, 1, "ping"))["ok"]
        assert time.perf_counter() - asked < 0.1  # the other document did not notice
        assert "The model stopped; try again." in await ai_says(text)
        failure = the_ai_page(desk)["last_error"]
        assert failure["provider"] == "local" and "stopped" in failure["sentence"]
        await text.send(json.dumps({"id": 2, "method": "chat", "params": {"text": "@ai again"}}))
        assert await ai_says(text) == "again"
        assert runner.pid != killed, "a new AI server answered"
        assert the_ai_page(desk)["last_error"] is None
        assert (await answer_to(text, 3, "ping"))["ok"]
        for ws in (text, other):
            await ws.close()

    with Running(tmp_path) as running:
        suite = running.plan.app.state.suite
        desk = suite.first.desk
        runner = AiServerRunner(ECHO, health=desk.health, now=desk.now)
        runner.start()
        desk.install(provider="local", local=runner)
        for module in suite:
            module.use_ai(lambda: None)  # what the AI page does once it installed a model
        try:
            asyncio.run(scenario(running, runner, desk))
        finally:
            runner.close()
