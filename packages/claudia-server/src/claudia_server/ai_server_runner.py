"""The local model in an AI server of its own, as the main process holds it (D1970, D1973).

``AiServerRunner`` stands where a ``ModelRunner`` stood on the ``ProviderDesk``: it has a name, it is not remote, it
answers a request and it can be closed. Behind that it starts the AI server (``python -m claudia_ai.server``, or
``claudia-server.exe --ai-server`` in the frozen build), gives it a key, asks it over REST, and watches it:

* a question that runs when the AI server dies fails with a readable sentence, the AI page shows why, and the next
  question starts a new AI server;
* after three deaths in five minutes it stays down until the administrator saves the AI page again;
* a question that runs ``grace`` seconds past its time limit without an answer has the AI server killed, which counts
  as a death: the model's library no longer asks whether to stop.

A question given up here (the caller is cancelled) closes its connection, which stops it there, and is cancelled by
its id as well. The AI server ends when the main process does: its input is the main process's pipe.
"""

from __future__ import annotations

import asyncio
import contextlib
import contextvars
import logging
import secrets
import subprocess
import sys
import threading
import time
import uuid
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

import httpx

from claudia_ai import FailureReason, ModelError, Request, Turn, error_from_json, request_to_json, turn_from_json

from .ai_desk import Failure, ProviderHealth
from .server_settings import LOCAL

log = logging.getLogger("claudia_server")

AI_SERVER_FLAG = "--ai-server"
"""The first argument that makes the frozen ``claudia-server.exe`` an AI server (``packaging/windows/server_entry``)."""
STOPPED = "The model stopped; try again."
HELD = "The model stopped three times in five minutes; the administrator can start it again on the AI page."
DEATHS, DEATH_WINDOW = 3, 300.0
HANG_GRACE = 30.0
"""Seconds past its time limit an answer may take before the AI server is killed (D1973)."""
WATCH_EVERY = 5.0
HEALTH_PATIENCE = 10.0
"""Seconds the AI server may take to say how it is; one that does not say is taken for hung."""
START_PATIENCE = 60.0
LOAD_PATIENCE = 1800.0
"""Seconds a model may take to load before the administrator is told it did not."""


# which document asks the question being answered (``app/doc``), for the AI server's fairness and log (D1971)
_ASKING: contextvars.ContextVar[str] = contextvars.ContextVar("asking_document", default="")


@contextlib.contextmanager
def asking_for(document: str) -> Iterator[None]:
    """Within: the questions asked are ``document``'s."""
    token = _ASKING.set(document)
    try:
        yield
    finally:
        _ASKING.reset(token)


@dataclass(frozen=True)
class AiServerStart:
    """How to start an AI server: the name the AI page shows, how it finds its model (``--model <folder> --device
    <device>``, or ``--model-factory module:function`` in tests), the longest answer and the time limit."""

    name: str
    model: tuple[str, ...]
    max_new_tokens: int
    timeout: float

    @classmethod
    def of_folder(cls, folder: str, device: str, max_new_tokens: int, timeout: float) -> AiServerStart:
        """The AI server of the OpenVINO model in ``folder``, on ``device``."""
        return cls(f"{Path(folder).name} on {device}", ("--model", folder, "--device", device), max_new_tokens, timeout)

    def command(self) -> list[str]:
        """The command line that starts it."""
        if getattr(sys, "frozen", False):
            program = [sys.executable, AI_SERVER_FLAG]
        else:
            program = [sys.executable, "-m", "claudia_ai.server"]
        return [*program, *self.model, "--max-new-tokens", str(self.max_new_tokens), "--timeout", str(self.timeout)]


class _Process:
    """One AI server that runs: its process, its address and its key."""

    def __init__(self, start: AiServerStart):
        key = secrets.token_urlsafe(32)
        self.popen = subprocess.Popen(  # noqa: S603 - our own interpreter or program, with our own arguments
            start.command(), stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True
        )
        self.counted = False  # its death was counted
        self.headers = {"Authorization": f"Bearer {key}"}
        assert self.popen.stdin is not None
        self.popen.stdin.write(key + "\n")
        self.popen.stdin.flush()
        self.base = f"http://127.0.0.1:{self._port()}"

    def _port(self) -> int:
        """The port the AI server tells on its first line; ``ModelError`` if it does not start."""
        told: list[str] = []
        assert self.popen.stdout is not None
        reader = threading.Thread(target=lambda: told.append(self.popen.stdout.readline()), daemon=True)  # type: ignore[union-attr]
        reader.start()
        reader.join(START_PATIENCE)
        try:
            return int(_json_port(told[0]))
        except (IndexError, ValueError) as exc:
            self.kill()
            raise ModelError(f"the AI server did not start (exit code {self.popen.returncode})") from exc

    def alive(self) -> bool:
        """Does it still run?"""
        return self.popen.poll() is None

    def kill(self) -> None:
        """End it now."""
        with contextlib.suppress(OSError):
            self.popen.kill()
        self.popen.wait()
        self._close_pipes()

    def end(self, patience: float = 5.0) -> None:
        """Let it end (its input ends), and kill it if it does not within ``patience`` seconds."""
        with contextlib.suppress(OSError):
            self.popen.stdin.close()  # type: ignore[union-attr]
        try:
            self.popen.wait(patience)
        except subprocess.TimeoutExpired:
            self.kill()
        self._close_pipes()

    def _close_pipes(self) -> None:
        for pipe in (self.popen.stdin, self.popen.stdout):
            with contextlib.suppress(OSError):
                if pipe is not None:
                    pipe.close()


def _json_port(line: str) -> int:
    """The port of the AI server's first line, ``{"port": n}``. ``ValueError`` if it is not that."""
    import json  # noqa: PLC0415 - one small use

    port = json.loads(line).get("port")
    if not isinstance(port, int):
        raise ValueError("no port")  # noqa: TRY004 - one error for whatever is not a port
    return port


class AiServerRunner:
    """The local model behind an AI server the main process starts and watches (see the module).

    ``health`` and ``now`` are the desk's: what went wrong is noted there for the AI page. ``clock`` measures the five
    minutes of three deaths; ``grace`` and ``watch_every`` are the watchdog's (tests make them short)."""

    remote = False

    def __init__(
        self,
        start: AiServerStart,
        *,
        health: ProviderHealth,
        now: Callable[[], str],
        clock: Callable[[], float] = time.monotonic,
        grace: float = HANG_GRACE,
        watch_every: float = WATCH_EVERY,
    ):
        self.start_with = start
        self.name = start.name
        self._health, self._now, self._clock = health, now, clock
        self._grace, self._watch_every = grace, watch_every
        self._process: _Process | None = None
        self._since: str | None = None  # when the AI server that runs now was started (UTC, ISO 8601)
        self._started = 0.0  # the same, on ``clock``
        self._deaths: list[float] = []
        self.held = False
        self._closed = False
        self._lock = threading.RLock()
        self._background: set[asyncio.Task] = set()

    # -- starting and ending ------------------------------------------------------------------------------------------
    def start(self) -> None:
        """Start the AI server. It loads its model meanwhile (:meth:`loaded`). ``ModelError`` if it does not start."""
        with self._lock:
            self._process = self._new_process()

    def _new_process(self) -> _Process:
        process = _Process(self.start_with)
        self._since, self._started = self._now(), self._clock()
        return process

    def start_again(self) -> None:
        """An administrator starts the model again (Start again on the AI page, D1973): its ends are forgotten, and a
        new AI server takes the place of one that ended. ``ModelError`` if it does not start."""
        with self._lock:
            if self._closed:
                raise ModelError("this model was switched off")
            self.held = False
            self._deaths = []
            if self._process is None or not self._process.alive():
                self._process = self._new_process()

    def status(self) -> dict:
        """How the AI server is, for the AI page (E3.15 S8): ``state`` is ``not_started`` (the first question starts
        it), ``starting`` (it loads the model), ``ready``, ``failed`` (the model cannot be loaded: ``sentence`` says
        why), ``stopped`` (it ended; the next question starts it) or ``held`` (three ends in five minutes, D1973).
        With it the process id, since when it runs, the seconds it has run, its ends in the last five minutes, the
        questions it has, for how long it has been answering, and the model's window. Blocks for the health read."""
        with self._lock:
            process, held, since = self._process, self.held, self._since
            now = self._clock()
            ends = sum(1 for at in self._deaths if now - at < DEATH_WINDOW)
            seconds = now - self._started
        found: dict = {
            "state": "not_started",
            "ends": ends,
            "pid": None,
            "since": None,
            "seconds": None,
            "sentence": None,
            "questions": 0,
            "answering": None,
            "window": None,
        }
        if held:
            return found | {"state": "held"}
        if process is None:
            return found
        if not process.alive():
            return found | {"state": "stopped"}
        found |= {"state": "starting", "pid": process.popen.pid, "since": since, "seconds": round(seconds)}
        with (
            contextlib.suppress(httpx.HTTPError, ValueError),
            httpx.Client(base_url=process.base, headers=process.headers, timeout=HEALTH_PATIENCE) as client,
        ):
            health = client.get("/v1/health").json()
            state = {"loading": "starting", "ready": "ready", "failed": "failed"}.get(health.get("state"), "starting")
            found |= {"state": state, "questions": health.get("questions", 0), "answering": health.get("answering")}
            if state == "failed":
                found["sentence"] = health.get("sentence")
            if state == "ready":
                found["window"] = client.get("/v1/model").json().get("window")
        return found

    def loaded(self) -> str | None:
        """Wait until the model is loaded: ``None``, or the sentence that says why it is not. Blocks."""
        process = self._process
        if process is None:
            return "the AI server was not started"
        deadline = time.monotonic() + LOAD_PATIENCE
        with httpx.Client(base_url=process.base, headers=process.headers, timeout=HEALTH_PATIENCE) as client:
            while time.monotonic() < deadline:
                if not process.alive():
                    return f"the AI server stopped while it loaded the model (exit code {process.popen.returncode})"
                try:
                    health = client.get("/v1/health").json()
                except (httpx.HTTPError, ValueError):
                    health = {"state": "loading"}
                if health.get("state") == "ready":
                    return None
                if health.get("state") == "failed":
                    return str(health.get("sentence"))
                time.sleep(0.1)
        return f"the model did not load within {LOAD_PATIENCE:g} seconds"

    @property
    def pid(self) -> int:
        """The process id of the AI server that runs now."""
        assert self._process is not None
        return self._process.popen.pid

    def wait_for_end(self) -> None:
        """Wait until the AI server that runs now has ended."""
        if self._process is not None:
            self._process.popen.wait()

    def ended(self) -> bool:
        """Has the AI server ended (or was none started)?"""
        return self._process is None or not self._process.alive()

    def close(self) -> None:
        """End the AI server: a question running there stops. Returns when it has ended."""
        with self._lock:
            self._closed = True
            process = self._process
        if process is not None:
            process.end()

    # -- asking -------------------------------------------------------------------------------------------------------
    async def answer(self, request: Request) -> Turn:
        """The model's answer to ``request``. Raises ``ModelError`` (a sentence for the person who asked)."""
        process = await asyncio.to_thread(self._running)
        question = uuid.uuid4().hex
        watchdog = asyncio.create_task(self._watch(process))
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(None, connect=HEALTH_PATIENCE)) as client:
                response = await client.put(
                    f"{process.base}/v1/questions/{question}",
                    json={"document": _ASKING.get(), "request": request_to_json(request)},
                    headers=process.headers,
                )
        except asyncio.CancelledError:
            self._cancel_there(process, question)
            raise
        except httpx.TransportError as exc:
            raise self._died(process, "The local model stopped; it is started again for the next question.") from exc
        finally:
            watchdog.cancel()
        return self._read(response)

    async def answering(self) -> float | None:
        """For how many seconds the model has been working on its present answer (``None``: on none)."""
        process = self._process
        if process is None:
            return None
        async with httpx.AsyncClient(timeout=HEALTH_PATIENCE) as client:
            health = (await client.get(f"{process.base}/v1/health", headers=process.headers)).json()
        answering = health.get("answering")
        return None if answering is None else float(answering)

    def _running(self) -> _Process:
        """The AI server to ask: the one that runs, or a new one in place of one that died."""
        with self._lock:
            if self._closed:
                raise ModelError("this model was switched off")
            process = self._process
            if process is not None and not process.alive():
                self._died(process, f"The local model stopped (exit code {process.popen.returncode}).")
            if self.held:
                raise ModelError(HELD)
            if process is None or not process.alive():
                process = self._process = self._new_process()
            return process

    def _read(self, response: httpx.Response) -> Turn:
        try:
            data = response.json()
            if response.status_code == 200:  # noqa: PLR2004 - HTTP's OK
                turn = turn_from_json(data["turn"])
                self._health.answered(LOCAL)
                return turn
            error = error_from_json(data["error"])
        except (ValueError, KeyError, TypeError) as exc:
            raise ModelError("the AI server's answer could not be read") from exc
        raise error

    def _cancel_there(self, process: _Process, question: str) -> None:
        """Cancel ``question`` in the AI server too, without waiting (its closed connection stops it already)."""

        async def cancel() -> None:
            with contextlib.suppress(httpx.HTTPError):
                async with httpx.AsyncClient(timeout=HEALTH_PATIENCE) as client:
                    await client.delete(f"{process.base}/v1/questions/{question}", headers=process.headers)

        task = asyncio.get_running_loop().create_task(cancel())
        self._background.add(task)
        task.add_done_callback(self._background.discard)

    # -- watching -----------------------------------------------------------------------------------------------------
    async def _watch(self, process: _Process) -> None:
        """While a question waits for ``process``: kill it if its answer runs ``grace`` past the time limit, or if it
        does not say how it is."""
        most = self.start_with.timeout + self._grace
        async with httpx.AsyncClient(timeout=HEALTH_PATIENCE) as client:
            while True:
                await asyncio.sleep(self._watch_every)
                try:
                    health = (await client.get(f"{process.base}/v1/health", headers=process.headers)).json()
                except httpx.TimeoutException:
                    health = {"answering": float("inf")}
                except (httpx.HTTPError, ValueError):
                    return  # it is gone: the question finds out
                answering = health.get("answering")
                if answering is not None and answering > most:
                    log.warning("the local model did not answer within %g seconds: its AI server is stopped", most)
                    self._died(process, f"The local model did not answer within {most:g} seconds and was stopped.")
                    return

    def _died(self, process: _Process, detail: str) -> ModelError:
        """Note that ``process`` died (once, however many questions find out), kill what is left of it, and hold the
        model down after three deaths in five minutes. The error for the question that found out."""
        with self._lock:
            if not process.counted:
                process.counted = True
                process.kill()
                now = self._clock()
                self._deaths = [*(t for t in self._deaths if now - t < DEATH_WINDOW), now]
                if len(self._deaths) >= DEATHS:
                    self.held = True
                    detail = (
                        "The local model stopped three times in five minutes; press Start again or save the AI page "
                        "to start it again."
                    )
                self._health.failed(Failure(LOCAL, FailureReason.OTHER, detail, self._now()))
            return ModelError(HELD if self.held else STOPPED)
