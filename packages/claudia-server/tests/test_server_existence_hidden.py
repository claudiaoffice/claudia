"""SEC-40: a server that does not list its documents tells nobody whether a document of a given name is here. Not a
hello that brings a file (which answered "is here already" before any password was checked, and counted no failed
login), and not the answer to an upload of a Claudia file (which said ``exists`` and named the document it is).
"""

import pytest
from starlette.testclient import TestClient
from test_server_formats import made
from test_server_import import app_hub, hello, upload, workbook_server

from claudia_computes import WorkbookModel
from claudia_core.testing import FakeClock
from claudia_server import create_app
from claudia_server.login_throttle import LoginThrottle
from claudia_server.sealed import SealedDocuments
from claudia_server.suite import Module, Suite

ADDRESS = "/api/computes/docs/budget/ws"


def first_answer(client, address, frame):
    with client.websocket_connect(address) as ws:
        ws.send_json(frame)
        return ws.receive_json()


@pytest.fixture
def unlisted():
    """A server that does not list its documents, where ann made ``budget``; failed logins counted on a fake clock."""
    throttle = LoginThrottle(clock=FakeClock().lock_time)
    with workbook_server(list_documents=False, login_throttle=throttle) as client:
        assert first_answer(client, ADDRESS, hello(create=True))["ok"]
        yield client


def test_a_file_brought_for_a_name_that_is_taken_is_refused_like_a_wrong_password(unlisted):
    token = upload(unlisted, made("xlsx")).json()["upload"]
    stranger = hello(user="eve", password="a guess", create=True, upload=token)
    assert first_answer(unlisted, ADDRESS, stranger)["error"]["code"] == "unauthorized"


def test_each_such_try_counts_as_a_failed_login(unlisted):
    token = upload(unlisted, made("xlsx")).json()["upload"]
    stranger = hello(user="eve", password="a guess", create=True, upload=token)
    codes = [first_answer(unlisted, ADDRESS, stranger)["error"]["code"] for _ in range(5)]
    assert codes == ["unauthorized"] * 4 + ["too_many_tries"]  # three are free, the fourth makes the next wait


def test_the_owner_who_brings_a_file_for_her_own_document_is_told_the_name_is_taken(unlisted):
    token = upload(unlisted, made("xlsx")).json()["upload"]
    answer = first_answer(unlisted, ADDRESS, hello(create=True, upload=token))
    assert "here already" in answer["error"]["message"]


@pytest.mark.parametrize("list_documents", [True, False])
def test_the_answer_to_an_upload_says_whether_the_document_is_here_only_where_the_documents_are_listed(
    tmp_path, list_documents
):
    store = SealedDocuments(tmp_path, WorkbookModel)
    with TestClient(create_app(Suite([Module(app_hub(store), store)]), list_documents=list_documents)) as client:
        assert first_answer(client, "/api/computes/docs/plan/ws", hello(create=True))["ok"]
        data = (tmp_path / "docs" / "plan.claudia").read_bytes()
        answer = upload(client, data, name="plan.claudia").json()
        placed = client.post(f"/api/uploads/{answer['upload']}/place")
    told = {key: answer[key] for key in ("exists", "same_document") if key in answer}
    assert told == ({"exists": True, "same_document": "plan"} if list_documents else {})
    assert placed.status_code == 409
    assert ("plan" in placed.json()["detail"]) is list_documents
