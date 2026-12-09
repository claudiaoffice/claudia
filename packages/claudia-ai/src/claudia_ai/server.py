"""The AI server: the local model behind a REST API (D1970-D1972).

A program of its own, so that a crash or an out-of-memory kill of the model takes nothing else with it. A claudia
server's main process starts one (``python -m claudia_ai.server --model <folder>``), writes the key on its first line
of input and reads the port from its first line of output; the AI server listens on the loopback address only, answers
nothing without the key, and ends when its input ends (whoever started it is gone).

Version 1 of the API, every call with ``Authorization: Bearer <key>``:

* ``PUT /v1/questions/{id}`` with ``{"document": ..., "request": ...}``: the model's ``{"turn": ...}``, once it is
  done. ``{id}`` is the asker's, so that it can cancel the question while it waits; an asker that goes away (closes
  its connection) cancels it too.
* ``DELETE /v1/questions/{id}``: stop that question; the model stops at its next token (204, or 404 when it is over).
* ``GET /v1/health``: ``{"state": "loading" | "ready" | "failed", "sentence": ..., "answering": seconds | null}``,
  ``answering`` being how long the model has worked on its present answer.
* ``GET /v1/model``: its name, its window in tokens (``null`` if not known), the longest answer and the time limit.
* ``POST /v1/tokens`` with ``{"request": ...}``: ``{"tokens": n}``, the request as the model would read it.

A refusal or an error is ``{"error": {"kind": ..., "sentence": ...}}`` (``claudia_ai.wire``). The AI server keeps no
conversation: every question carries what the model may know (D1971). The document's id is for fairness and the log,
never memory.
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import hmac
import importlib
import json
import logging
import socket
import sys
import threading
import time
from collections.abc import Callable
from typing import Any

from fastapi import FastAPI
from fastapi import Request as HttpRequest
from fastapi.responses import JSONResponse, Response

from .agent import Agent, Request, Turn
from .model import LanguageModel, ModelError
from .openvino_model import DEFAULT_DEVICE, OpenVinoModel
from .runner import ModelRunner
from .wire import error_to_json, request_from_json, turn_to_json

API_VERSION = "1"
MAX_WAITING = 8
"""Questions that may wait for the model, beside the one it answers (D1972); one more is refused at once."""
BUSY = "The ai is busy; try again in a moment."
LOADING, READY, FAILED = "loading", "ready", "failed"
_ERROR_STATUS = {"timeout": 504, "provider": 502, "error": 500}

log = logging.getLogger("claudia_ai.server")


class Refused(Exception):  # noqa: N818 - a refusal, not a failure of the server
    """What the AI server says instead of an answer: an HTTP status, a kind and the sentence for the person."""

    def __init__(self, status: int, kind: str, sentence: str):
        super().__init__(sentence)
        self.status, self.kind, self.sentence = status, kind, sentence

    def response(self) -> JSONResponse:
        """The refusal as the API sends it."""
        return JSONResponse({"error": {"kind": self.kind, "sentence": self.sentence}}, status_code=self.status)


class ModelService:
    """The model of an AI server and its questions: loads the model off the event loop, answers one question at a
    time (``ModelRunner``), refuses past ``max_waiting`` waiting, and stops a question that is cancelled.

    ``load`` makes the model; it may take a long time and may raise ``ModelError``. The other arguments are the
    runner's (``ModelRunner``)."""

    def __init__(
        self,
        load: Callable[[], LanguageModel],
        *,
        max_new_tokens: int = 512,
        timeout: float = 180.0,
        max_waiting: int = MAX_WAITING,
        clock: Callable[[], float] = time.monotonic,
        agent: Agent | None = None,
    ):
        self._load_model = load
        self._options: dict[str, Any] = {"max_new_tokens": max_new_tokens, "timeout": timeout, "clock": clock}
        self._agent = agent or Agent()
        self.max_waiting = max_waiting
        self.state, self.sentence = LOADING, "The model is loading."
        self._runner: ModelRunner | None = None
        self._loaded = asyncio.Event()
        self._questions: dict[str, asyncio.Task[Turn]] = {}
        self._loading: asyncio.Task[None] | None = None

    async def start(self) -> None:
        """Begin loading the model; questions asked meanwhile wait for it."""
        self._loading = asyncio.create_task(self._load())

    async def loaded(self) -> None:
        """Return once the model is loaded, or failed to load."""
        await self._loaded.wait()

    async def _load(self) -> None:
        try:
            model = await asyncio.to_thread(self._load_model)
        except ModelError as error:
            self.state, self.sentence = FAILED, str(error)
        except Exception as exc:  # a model is a plug-in: whatever goes wrong, the administrator is told in words
            log.exception("the model could not be loaded")
            self.state, self.sentence = FAILED, f"The model cannot be loaded: {exc}"
        else:
            self._runner = ModelRunner(model, self._agent, **self._options)
            self.state, self.sentence = READY, f"{model.name} is ready."
        finally:
            self._loaded.set()

    def health(self) -> dict:
        """Whether the model is loading, ready or failed, with a sentence for the administrator, for how many
        seconds the model has been working on its answer (``None`` while it works on none): a watchdog of the AI
        server reads that (D1973); and how many questions it has, the one it answers and those that wait (the AI
        page shows them, E3.15 S8)."""
        answering = None if self._runner is None else self._runner.answering_for()
        return {
            "state": self.state,
            "sentence": self.sentence,
            "answering": answering,
            "questions": len(self._questions),
        }

    def about(self) -> dict:
        """The model's name, its window in tokens (``None`` if it does not say), the longest answer and the time
        limit."""
        runner = self._ready_runner()
        return {
            "name": runner.name,
            "window": getattr(runner.model, "window", None),
            "max_new_tokens": runner.max_new_tokens,
            "timeout": runner.timeout,
        }

    async def count(self, request: Request) -> int:
        """How many tokens ``request`` is, as the model would read it (D1971)."""
        runner = self._ready_runner()
        count = getattr(runner.model, "count_tokens", None)
        if not callable(count):
            raise Refused(501, "not_counted", f"{runner.name} does not count tokens.")
        return int(await asyncio.to_thread(count, self._agent.messages(request)))

    def _ready_runner(self) -> ModelRunner:
        if self._runner is None:
            raise Refused(503, "loading" if self.state == LOADING else "error", self.sentence)
        return self._runner

    async def ask(self, question: str, document: str, request: Request) -> Turn:
        """The model's answer to ``request``, the question ``question`` of ``document``. Raises ``Refused`` (busy, the
        same question twice, cancelled, a model that did not load) or ``ModelError``."""
        if question in self._questions:
            raise Refused(409, "asked", "This question is being answered already.")
        if len(self._questions) > self.max_waiting:
            raise Refused(503, "busy", BUSY)
        answering = asyncio.ensure_future(self._answer(request))
        self._questions[question] = answering
        log.info("question %s of document %s", question, document)
        try:
            return await answering
        except asyncio.CancelledError:
            current = asyncio.current_task()
            if answering.cancelled() and (current is None or current.cancelling() == 0):
                raise Refused(409, "cancelled", "The question was stopped.") from None
            raise
        finally:
            del self._questions[question]

    async def _answer(self, request: Request) -> Turn:
        await self._loaded.wait()
        if self._runner is None:
            raise Refused(503, "error", self.sentence)
        return await self._runner.answer(request)

    def cancel(self, question: str) -> bool:
        """Stop ``question``; the model stops at its next token. ``False`` if no such question is being answered."""
        answering = self._questions.get(question)
        if answering is None:
            return False
        answering.cancel()
        return True

    def close(self) -> None:
        """Stop the model: the running question stops and the waiting ones are dropped."""
        if self._loading is not None:
            self._loading.cancel()  # a load still under way is not waited for; its thread ends with the process
        if self._runner is not None:
            self._runner.close()


def create_app(service: ModelService, key: str) -> FastAPI:
    """The REST API of ``service``, answering only requests that carry ``key``."""
    app = FastAPI(title="claudia AI server", version=API_VERSION, docs_url=None, redoc_url=None)
    expected = f"Bearer {key}".encode()

    @app.middleware("http")
    async def check_key(request: HttpRequest, call_next: Callable) -> Response:
        given = request.headers.get("authorization", "").encode()
        if not hmac.compare_digest(given, expected):
            return Refused(401, "key", "The key is missing or wrong.").response()
        return await call_next(request)

    @app.exception_handler(Refused)
    async def refused(_request: HttpRequest, refusal: Refused) -> JSONResponse:
        return refusal.response()

    @app.put("/v1/questions/{question}")
    async def ask(question: str, request: HttpRequest) -> Response:
        document, asked = _question_of(await _json_of(request))
        answering = asyncio.ensure_future(service.ask(question, document, asked))
        gone = asyncio.ensure_future(_gone(request))
        try:
            await asyncio.wait({answering, gone}, return_when=asyncio.FIRST_COMPLETED)
        finally:
            gone.cancel()
        if not answering.done():  # the asker went away (D1972): the model stops at its next token
            answering.cancel()
            with contextlib.suppress(asyncio.CancelledError, ModelError, Refused):
                await answering
            return Response(status_code=499)
        try:
            turn = answering.result()
        except ModelError as error:
            data = error_to_json(error)
            return JSONResponse({"error": data}, status_code=_ERROR_STATUS.get(data["kind"], 500))
        return JSONResponse({"turn": turn_to_json(turn)})

    @app.delete("/v1/questions/{question}")
    async def cancel(question: str) -> Response:
        if not service.cancel(question):
            raise Refused(404, "unknown", "No such question is being answered.")
        return Response(status_code=204)

    @app.get("/v1/health")
    async def health() -> dict:
        return service.health()

    @app.get("/v1/model")
    async def about() -> dict:
        return service.about()

    @app.post("/v1/tokens")
    async def tokens(request: HttpRequest) -> dict:
        body = await _json_of(request)
        try:
            asked = request_from_json(body.get("request") if isinstance(body, dict) else None)
        except ValueError as exc:
            raise Refused(400, "unreadable", str(exc)) from exc
        return {"tokens": await service.count(asked)}

    return app


async def _gone(request: HttpRequest) -> None:
    """Return when the asker has gone away (its connection closed), after the body was read."""
    while (await request.receive())["type"] != "http.disconnect":
        pass


async def _json_of(request: HttpRequest) -> object:
    try:
        return await request.json()
    except ValueError as exc:
        raise Refused(400, "unreadable", "The body is not JSON.") from exc


def _question_of(body: object) -> tuple[str, Request]:
    """The asking document and the request of a question's body."""
    if not isinstance(body, dict) or not isinstance(body.get("document"), str):
        raise Refused(400, "unreadable", "A question names its document and carries a request.")
    try:
        return body["document"], request_from_json(body.get("request"))
    except ValueError as exc:
        raise Refused(400, "unreadable", str(exc)) from exc


# == the program ======================================================================================================
def _arguments(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="python -m claudia_ai.server",
        description="The AI server: the local model behind a REST API. The key is read from the first line of input; "
        'the port is written as {"port": n} on the first line of output. It ends when its input ends.',
    )
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument("--model", help="the folder of a model converted for OpenVINO")
    which.add_argument("--model-factory", help="module:function that makes the model (for tests)")
    parser.add_argument("--device", default=DEFAULT_DEVICE, help="CPU, GPU, NPU or AUTO (default %(default)s)")
    parser.add_argument("--max-new-tokens", type=int, default=512, help="the longest answer (default %(default)s)")
    parser.add_argument("--timeout", type=float, default=180.0, help="seconds an answer may take (default %(default)s)")
    parser.add_argument("--max-waiting", type=int, default=MAX_WAITING, help="questions that may wait (%(default)s)")
    parser.add_argument("--port", type=int, default=0, help="the port on 127.0.0.1 (default: one that is free)")
    return parser.parse_args(argv)


def _loader(args: argparse.Namespace) -> Callable[[], LanguageModel]:
    if args.model is not None:
        return lambda: OpenVinoModel(args.model, args.device)
    module, _, name = str(args.model_factory).partition(":")
    factory: Callable[[], LanguageModel] = getattr(importlib.import_module(module), name)
    return factory


def main(argv: list[str] | None = None) -> int:
    """Run the AI server until its input ends."""
    args = _arguments(argv)
    key = sys.stdin.readline().rstrip("\r\n")
    if not key:
        print("the key is missing: write it on the first line of input", file=sys.stderr)
        return 2
    service = ModelService(
        _loader(args), max_new_tokens=args.max_new_tokens, timeout=args.timeout, max_waiting=args.max_waiting
    )
    listening = socket.create_server(("127.0.0.1", args.port))
    print(json.dumps({"port": listening.getsockname()[1]}), flush=True)
    asyncio.run(_serve(service, create_app(service, key), listening))
    return 0


async def _serve(service: ModelService, app: FastAPI, listening: socket.socket) -> None:
    import uvicorn  # noqa: PLC0415 - only the program needs it

    server = uvicorn.Server(uvicorn.Config(app, log_level="warning", lifespan="off"))
    loop = asyncio.get_running_loop()

    def end_with_input() -> None:
        with contextlib.suppress(OSError, ValueError):
            sys.stdin.read()
        loop.call_soon_threadsafe(setattr, server, "should_exit", True)

    threading.Thread(target=end_with_input, name="claudia-ai-input", daemon=True).start()
    await service.start()
    try:
        await server.serve(sockets=[listening])
    finally:
        service.close()


if __name__ == "__main__":
    sys.exit(main())
