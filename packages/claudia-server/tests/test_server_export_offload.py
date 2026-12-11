"""An export to another office format is made in the worker pool and answered late, while the server answers everybody
else (E3.17, D1822-D1824; PERF-15, PERF-16): one at a time per person and document, a full pool says so at once, a
worker that dies takes only its own export, the file shows the document as it was asked for, and it is recorded when
it reaches the window.

Most tests use a pool that runs the work here, held at a gate until the test lets it go: the pool's own process story
is ``test_server_workers.py``'s. The two budget tests run the real pool."""

from __future__ import annotations

import asyncio
import base64
import threading
import time
from concurrent.futures.process import BrokenProcessPool

import pytest
from claudia_composes_io import text_to_docx
from claudia_computes_io import workbook_to_ods, workbook_to_xlsx
from starlette.testclient import TestClient
from test_server_import import hello, request, upload

from claudia_composes import InsertText, Paragraph, TextModel
from claudia_computes import Sheet, SheetId, WorkbookModel
from claudia_server import Hub, MemoryProvider, ScryptDirectory, create_app, methods_for
from claudia_server.protocol import Context
from claudia_server.suite import Module, Suite
from claudia_server.workers import PoolBusy

BUDGET = 0.050  # seconds: another person's ping is answered within this while a file is made (§14)


class GatedPool:
    """Runs the work here, once the test opens ``gate``; or raises what ``fail`` holds, the first time."""

    def __init__(self) -> None:
        self.gate = threading.Event()
        self.gate.set()
        self.fail: list[BaseException] = []
        self.submitted = threading.Event()
        self.calls = 0
        self.made = 0  # files made: by the pool's work, never by the server itself

    async def submit(self, fn, /, *args, **kwargs):
        import asyncio

        self.calls += 1
        self.submitted.set()
        if self.fail:
            raise self.fail.pop(0)
        await asyncio.to_thread(self.gate.wait)
        self.made += 1
        return fn(*args, **kwargs)

    max_workers = 1

    def kill(self) -> None:
        pass

    def pids(self) -> list[int]:
        return []

    async def stop(self) -> None:
        pass


def _text_server(pool=None):
    hub = Hub(MemoryProvider(TextModel), methods=methods_for(TextModel))
    if pool is not None:
        hub.make_pool = lambda: pool
    return TestClient(create_app(Suite([Module(hub, ScryptDirectory(cost=2**4))])))


def _joined(client, doc_id: str, user: str = "ann", **extra):
    ws = client.websocket_connect(f"/api/composes/docs/{doc_id}/ws")
    socket = ws.__enter__()
    socket.send_json(hello(user, create=True, **extra) if user == "ann" else hello(user))
    assert socket.receive_json()["ok"]
    return ws, socket


def _hosted(client, doc_id: str):
    return client.portal.call(client.app.state.suite.module("composes").hub.open, doc_id)


def _typed(client, doc_id: str, words: str) -> None:
    document = _hosted(client, doc_id).document
    first = document.model.paragraphs[0].id
    document.execute(InsertText(first, len(document.model.paragraphs[0].text), words), author="ann")


def _ask(socket, request_id: int, fmt: str = "docx") -> None:
    socket.send_json({"id": request_id, "method": "export_office", "params": {"format": fmt}})


def _answer(socket, request_id: int) -> dict:
    while True:
        frame = socket.receive_json()
        if frame.get("id") == request_id:
            return frame


@pytest.fixture
def recorded(monkeypatch):
    """What left the documents, as ``(kind, format, parts)`` (the audit chain is ``test_server_audit.py``'s)."""
    found: list[tuple] = []
    monkeypatch.setattr(
        Context, "record_leaving", lambda self, kind, fmt, parts, pages=None: found.append((kind, fmt, parts))
    )
    return found


def test_the_protocol_says_an_export_answers_late():
    with _text_server() as client:
        methods = client.get("/api/composes/protocol").json()["methods"]
    assert methods["export_office"]["late"] is True and methods["ping"]["late"] is False


def test_an_export_is_answered_when_the_file_is_made_and_recorded_then(recorded):
    pool = GatedPool()
    pool.gate.clear()
    with _text_server(pool) as client:
        ws, ann = _joined(client, "plan")
        _ask(ann, 2)
        assert pool.submitted.wait(5)
        assert request(ann, "ping", {}, request_id=3)["ok"], "the window is answered while its file is made"
        assert recorded == []
        pool.gate.set()
        answer = _answer(ann, 2)
        ws.__exit__(None, None, None)
    assert answer["ok"] and answer["result"]["format"] == "docx"
    assert recorded == [("export", "docx", ("content",))]


def test_a_second_export_of_the_same_person_waits_for_the_first():
    pool = GatedPool()
    pool.gate.clear()
    with _text_server(pool) as client:
        ws, ann = _joined(client, "plan")
        _ask(ann, 2)
        assert pool.submitted.wait(5)
        _ask(ann, 3, "odt")
        second = _answer(ann, 3)
        pool.gate.set()
        first = _answer(ann, 2)
        _ask(ann, 4, "odt")
        third = _answer(ann, 4)
        ws.__exit__(None, None, None)
    assert second["error"]["code"] == "busy" and second["error"]["message"] == "Your export is still being made."
    assert first["ok"] and third["ok"], "once the first is made, she may export again"


def test_a_full_pool_says_so_and_nothing_is_made_here():
    pool = GatedPool()
    pool.fail.append(PoolBusy("full"))
    with _text_server(pool) as client:
        ws, ann = _joined(client, "plan")
        _ask(ann, 2)
        refused = _answer(ann, 2)
        _ask(ann, 3)
        made = _answer(ann, 3)
        ws.__exit__(None, None, None)
    assert refused["error"]["code"] == "busy"
    assert refused["error"]["message"] == "The server is busy, try again in a moment."
    assert made["ok"], "the refusal gave her turn back"
    assert pool.made == 1, "the refused file was made nowhere, not on the server's own loop either"


def test_an_import_a_full_pool_refuses_says_the_server_is_busy_and_the_file_stays_to_try_again():
    """CODE-151: a full pool is not a file that cannot be read; the upload is still held, so the same file goes in at
    the second try."""
    pool = GatedPool()
    pool.fail.append(PoolBusy("full"))
    with _text_server(pool) as client:
        token = upload(client, text_to_docx(TextModel([Paragraph("b1", "body", "kept")])), name="plan.docx")
        token = token.json()["upload"]
        with client.websocket_connect("/api/composes/docs/plan/ws") as ws:
            ws.send_json(hello("ann", create=True, upload=token))
            refused = ws.receive_json()
        with client.websocket_connect("/api/composes/docs/plan/ws") as ws:
            ws.send_json(hello("ann", create=True, upload=token))
            admitted = ws.receive_json()
    assert refused["error"]["message"] == "The server is busy, try again in a moment.", refused
    assert admitted["ok"], admitted


def test_a_worker_that_dies_takes_only_its_own_export():
    pool = GatedPool()
    pool.fail.append(BrokenProcessPool("killed"))
    with _text_server(pool) as client:
        ws, ann = _joined(client, "plan")
        _ask(ann, 2)
        failed = _answer(ann, 2)
        _ask(ann, 3)
        made = _answer(ann, 3)
        ws.__exit__(None, None, None)
    assert (
        failed["error"]["code"] == "internal" and failed["error"]["message"] == "The file could not be made. Try again."
    )
    assert made["ok"]


def test_a_change_made_while_the_file_is_made_is_not_in_it_and_the_answer_says_which_state_it_shows():
    pool = GatedPool()
    pool.gate.clear()
    with _text_server(pool) as client:
        ws, ann = _joined(client, "plan")
        _typed(client, "plan", "before")
        asked_at = _hosted(client, "plan").document.revision.to_data()
        _ask(ann, 2)
        assert pool.submitted.wait(5)
        _typed(client, "plan", " after")
        pool.gate.set()
        answer = _answer(ann, 2)["result"]
        ws.__exit__(None, None, None)
    from claudia_composes_io import docx_to_text

    text = docx_to_text(base64.b64decode(answer["data"])).paragraphs[0].text
    assert text == "before" and answer["revision"] == asked_at


def test_an_export_whose_window_is_gone_is_not_recorded_and_frees_her_turn(recorded):
    pool = GatedPool()
    pool.gate.clear()
    with _text_server(pool) as client:
        first, ann = _joined(client, "plan")
        second, again = _joined(client, "plan")
        _ask(ann, 2)
        assert pool.submitted.wait(5)
        first.__exit__(None, None, None)
        pool.gate.set()
        deadline = time.monotonic() + 5
        while pool.calls == 1 and time.monotonic() < deadline:
            _ask(again, 3)
            made = _answer(again, 3)
            if made["ok"]:
                break
            time.sleep(0.05)
        second.__exit__(None, None, None)
    assert made["ok"], "the export of the window that went is over: she may export again"
    assert recorded == [("export", "docx", ("content",))], "only the file that reached a window"


# -- the budgets (§14): the real pool ---------------------------------------------------------------------------------


class ReadWhere(MemoryProvider):
    """Remembers, for each read of a kept original, whether it was read on the server's event loop."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.on_the_loop: list[bool] = []

    def original(self, doc_id: str) -> bytes | None:
        try:
            asyncio.get_running_loop()
            self.on_the_loop.append(True)
        except RuntimeError:
            self.on_the_loop.append(False)
        return super().original(doc_id)


def test_the_kept_original_is_read_off_the_event_loop_when_it_is_exported():
    """PERF-17: the store reads (and decrypts) the original while nobody else is answered, for as long as it takes."""
    provider = ReadWhere(TextModel)
    hub = Hub(provider, methods=methods_for(TextModel))
    hub.make_pool = GatedPool
    with TestClient(create_app(Suite([Module(hub, ScryptDirectory(cost=2**4))]))) as client:
        token = upload(client, text_to_docx(TextModel([Paragraph("b1", "body", "kept")])), name="plan.docx")
        ws, ann = _joined(client, "plan", upload=token.json()["upload"])
        provider.on_the_loop.clear()
        _ask(ann, 2)
        answer = _answer(ann, 2)
        ws.__exit__(None, None, None)
    assert answer["ok"] and answer["result"]["patched"] is True, answer
    assert provider.on_the_loop == [False]


@pytest.mark.must_not_break("E3.17")
def test_another_document_is_answered_within_50_ms_while_a_long_text_is_exported_to_word():
    text = TextModel(
        [Paragraph(f"p{i}", "body", f"Paragraph {i} of a long report, with some words in it.") for i in range(5000)]
    )
    original = text_to_docx(text)
    with _text_server() as client:
        token = upload(client, original, name="report.docx").json()["upload"]
        ws, ann = _joined(client, "report", upload=token, keep_original=False)
        notes, other = _joined(client, "notes")
        request(other, "ping", {}, request_id=800)  # the pool's processes start before the clock does
        _ask(ann, 2)
        done = threading.Event()
        answer: dict = {}

        def wait() -> None:
            answer.update(_answer(ann, 2))
            done.set()

        threading.Thread(target=wait, daemon=True).start()
        times = []
        while not done.is_set():
            start = time.perf_counter()
            assert request(other, "ping", {}, request_id=900 + len(times))["ok"]
            times.append(time.perf_counter() - start)
            time.sleep(0.01)
        notes.__exit__(None, None, None)
        ws.__exit__(None, None, None)
    assert answer["ok"], answer
    assert len(times) >= 3, "the file was made before anybody could notice"
    assert max(times) < BUDGET, f"a ping took {max(times) * 1000:.0f} ms while the file was made"


@pytest.mark.parametrize("fmt", ["xlsx", "ods"])
def test_another_document_is_answered_within_50_ms_while_a_kept_workbook_of_10000_formulas_is_exported(fmt):  # PERF-15
    book = WorkbookModel()
    sheet = Sheet(SheetId("s1"), "Sheet1")
    sheet.cells.update({(row, 0): {"t": "int", "v": row} for row in range(10_000)})
    sheet.cells.update({(row, 1): {"t": "formula", "v": f"=A{row + 1}*2"} for row in range(10_000)})
    book.add_sheet(sheet, None)
    book.calculate_loaded()
    hub = Hub(MemoryProvider(WorkbookModel), methods=methods_for(WorkbookModel))
    with TestClient(create_app(Suite([Module(hub, ScryptDirectory(cost=2**4))]))) as client:
        data = workbook_to_xlsx(book) if fmt == "xlsx" else workbook_to_ods(book)
        token = upload(client, data, name=f"model.{fmt}").json()["upload"]
        sockets = []
        for doc_id, extra in (("model", {"upload": token}), ("notes", {})):
            ws = client.websocket_connect(f"/api/computes/docs/{doc_id}/ws")
            sockets.append((ws, ws.__enter__()))
            sockets[-1][1].send_json(hello(create=True, **extra))
            assert sockets[-1][1].receive_json()["ok"]
        (_, ann), (_, other) = sockets
        assert request(ann, "set_cells", {"sheet": "s1", "cells": [{"row": 0, "col": 2, "input": "42"}]}, request_id=3)[
            "ok"
        ]
        _ask(ann, 2, fmt)
        done = threading.Event()
        answer: dict = {}

        def wait() -> None:
            answer.update(_answer(ann, 2))
            done.set()

        threading.Thread(target=wait, daemon=True).start()
        times = []
        while not done.is_set():
            start = time.perf_counter()
            assert request(other, "ping", {}, request_id=900 + len(times))["ok"]
            times.append(time.perf_counter() - start)
            time.sleep(0.01)
        for ws, _ in sockets:
            ws.__exit__(None, None, None)
    assert answer["ok"] and answer["result"]["patched"] is True, answer
    assert len(times) >= 3, "the file was made before anybody could notice"
    assert max(times) < BUDGET, f"a ping took {max(times) * 1000:.0f} ms while the file was made"
