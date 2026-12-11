"""The server's templates, seen from a presentation open in its own process (E3.15 #746, E10.4): the templates are the
main process's, and a document process asks it for the one a person chose."""

import base64

import pytest
from starlette.testclient import TestClient

import claudia_server.document_calls as calls
from claudia_core import Document, MemoryStore, SetRole
from claudia_creates import DefineLayout, SlideModel
from claudia_creates.template import TemplateInfo
from claudia_server import create_app
from claudia_server.apps.creates.template_library import TemplateLibrary, read_template_file, template_file
from claudia_server.apps.registry import methods_for
from claudia_server.document_host import DocumentProcesses, ProcessHost
from claudia_server.document_plan import PLAIN, DocumentPlan, model_spec
from claudia_server.filestore import FileDirectory, FileProvider
from claudia_server.hub import Hub
from claudia_server.protocol import PROTOCOL_VERSION
from claudia_server.suite import Suite

PASSWORD = "Correct-Horse-9"
TALK = TemplateInfo("Conference talk", "Talks of twenty minutes", "en")


@pytest.fixture
def library(tmp_path):
    donor = Document(SlideModel.empty(), store=MemoryStore())
    donor.execute(DefineLayout("title", "Title"), author="ana")
    donor.execute(SetRole("accent", "#aa0000"), author="ana")
    library = TemplateLibrary(tmp_path / "templates")
    library.add(template_file(donor.model, TALK, exporter="ana", exported_at="2026-11-23T10:00:00Z"), added_by="ana")
    return library


def call(ws, number, method, **params):
    """The answer to one call, past the events that come before it."""
    ws.send_json({"id": number, "method": method, "params": params})
    while True:
        frame = ws.receive_json()
        if frame.get("id") == number:
            return frame


def test_a_presentation_in_its_own_process_changes_to_a_template_of_the_server(tmp_path, library):
    folder = tmp_path / "documents"
    plan = DocumentPlan("creates", model_spec(SlideModel), PLAIN, folder)
    store = Hub(FileProvider(folder, SlideModel), methods=methods_for(SlideModel), template_library=lambda: library)
    host = ProcessHost(store, FileDirectory(folder), processes=DocumentProcesses([model_spec(SlideModel)]), plan=plan)
    app = create_app(Suite([host]), allowed_hosts={"testserver", "localhost"})
    with TestClient(app) as client, client.websocket_connect("/api/creates/docs/talk/ws") as ws:
        assert call(ws, 1, "hello", user="ann", password=PASSWORD, create=True, protocol=PROTOCOL_VERSION)["ok"]
        preview = call(ws, 2, "template_change_preview", template="conference-talk")
        assert preview["ok"] and preview["result"]["colours_changed"] + preview["result"]["colours_added"] >= 1
        assert call(ws, 3, "change_theme", template="conference-talk")["result"]["changed"] is True
        nobody = call(ws, 4, "change_theme", template="nobody")
        assert nobody["error"]["code"] == "command_error"


class _Link:
    def __init__(self, answer):
        self.answer, self.asked = answer, []

    def call_blocking(self, name, timeout, **args):
        self.asked.append((name, args))
        return self.answer


def test_a_document_process_asks_the_main_process_for_a_template_and_reads_the_file_it_answers(library):
    model = library.get("conference-talk").model
    data = base64.b64encode(template_file(model, TALK, exporter="ana", exported_at="2026-11-23T10:00:00Z"))
    link = _Link(data.decode("ascii"))
    found = calls.LinkedTemplates(link).get("conference-talk")
    assert found is not None and found.info == TALK
    assert link.asked == [("template", {"template": "conference-talk"})]
    assert calls.LinkedTemplates(_Link(None)).get("nobody") is None


def test_the_main_process_answers_with_the_file_of_its_template_or_none(library):
    host = type("Host", (), {"hub": type("Store", (), {"template_library": staticmethod(lambda: library)})()})()
    answered = calls.answer_template(host, {"template": "conference-talk"})
    assert read_template_file(base64.b64decode(answered)).info == TALK
    assert calls.answer_template(host, {"template": "nobody"}) is None
    assert calls.answer_template(host, {"template": 7}) is None
    nothing = type("Host", (), {"hub": type("Store", (), {"template_library": staticmethod(lambda: None)})()})()
    assert calls.answer_template(nothing, {"template": "conference-talk"}) is None
