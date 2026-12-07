"""SEC-40: a server that does not list its documents does not tell a hello that brings a file whether its name is
taken, unless it comes from a person of that document. It answered "is here already" before any password was checked
and counted no failed login, so that even someone who may not make documents could try names. A server that lists its
documents shows the names anyway, and still tells everyone.
"""

import pytest
from test_server_formats import made
from test_server_import import hello, upload, workbook_server

from claudia_core.testing import FakeClock
from claudia_server.login_throttle import LoginThrottle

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


def test_a_server_that_lists_its_documents_tells_anyone_the_name_is_taken_and_counts_no_failed_login():
    throttle = LoginThrottle(clock=FakeClock().lock_time)
    with workbook_server(login_throttle=throttle) as client:
        assert first_answer(client, ADDRESS, hello(create=True))["ok"]
        token = upload(client, made("xlsx")).json()["upload"]
        stranger = hello(user="eve", password="a guess", create=True, upload=token)
        answers = [first_answer(client, ADDRESS, stranger)["error"] for _ in range(5)]
    assert all("here already" in answer["message"] for answer in answers)
