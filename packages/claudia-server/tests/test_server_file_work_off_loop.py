"""PERF-27: what the server does with a file it is brought runs beside the event loop, not on it, so that every other
document is answered while a large upload is looked into (a Claudia file is unpacked to read its manifest, an office
file opened to read its details)."""

import asyncio

import pytest
from starlette.testclient import TestClient
from test_server_formats import made
from test_server_import import upload, workbook_server

from claudia_creates import SlideModel
from claudia_server import Hub, MemoryProvider, ScryptDirectory, create_app, methods_for, uploads
from claudia_server.apps.creates.template_library import TemplateLibrary
from claudia_server.suite import Module, Suite


@pytest.fixture
def on_the_loop(monkeypatch):
    """Whether an event loop ran in the thread that looked into each file."""
    seen: list[bool] = []
    real = uploads.sniff

    def watched(data):
        try:
            asyncio.get_running_loop()
            seen.append(True)
        except RuntimeError:
            seen.append(False)
        return real(data)

    monkeypatch.setattr(uploads, "sniff", watched)
    return seen


def test_an_upload_is_looked_into_beside_the_event_loop(on_the_loop):
    with workbook_server() as client:
        answer = upload(client, made("xlsx"))
    assert answer.status_code == 200 and answer.json()["format"] == "xlsx"
    assert on_the_loop == [False]


def test_a_presentation_from_a_template_is_made_beside_the_event_loop(tmp_path, on_the_loop):
    library = TemplateLibrary(tmp_path / "templates")
    hub = Hub(MemoryProvider(SlideModel), methods=methods_for(SlideModel))
    suite = Suite([Module(hub, ScryptDirectory(cost=2**4))])
    with TestClient(create_app(suite, templates=library)) as client:
        answer = client.post("/api/templates/basic/upload", params={"locale": "en"})
    assert answer.status_code == 200
    assert on_the_loop == [False]
