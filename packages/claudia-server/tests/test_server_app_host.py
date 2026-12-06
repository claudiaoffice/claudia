"""The seam between the main process and an app's documents (E3.15 S2, #706, D1887): the gateway and the settings
pages reach a document only through ``enter`` and the session it gives, and an app only through the calls of
``AppHost``. Today a ``Module`` answers them in the same process; S3 puts a process of its own behind them.
"""

import ast
import asyncio
import json
from pathlib import Path

import pytest

from claudia_core.testing import ListModel
from claudia_server.app_host import AppHost, Guards, Hello
from claudia_server.auth import ScryptDirectory
from claudia_server.hub import Hub, MemoryProvider
from claudia_server.suite import Module

PASSWORD = "Correct-Horse-9"
SOURCE = Path(__file__).resolve().parents[1] / "src" / "claudia_server"


def a_module() -> Module:
    return Module(Hub(MemoryProvider(ListModel)), ScryptDirectory(cost=2**4))


def hello(doc_id: str, user: str, password: str, *, create: bool = False) -> Hello:
    params = {"user": user, "password": password, "create": create}
    return Hello(doc_id, params, "en", may_create=True)


def test_a_module_is_what_the_main_process_talks_to():
    assert isinstance(a_module(), AppHost)


def test_entering_makes_a_new_document_for_its_first_person_and_a_session_carries_her_requests():
    async def scenario():
        module, sent = a_module(), []
        entered = await module.enter(hello("plan", "ann", PASSWORD, create=True), Guards())
        session = entered.connect(sent.append, lambda _code: None)
        session.greet(1, {"created": entered.created})
        welcome = json.loads(sent[0])["result"]
        await session.handle(json.dumps({"id": 7, "method": "ping"}))
        session.close()
        return entered, welcome, [json.loads(frame) for frame in sent]

    entered, welcome, frames = asyncio.run(scenario())
    assert (entered.account.user, entered.account.role, entered.created) == ("ann", "owner", True)
    assert welcome["user"] == "ann"
    assert any(frame.get("id") == 7 and frame.get("ok") for frame in frames)


def test_a_wrong_password_enters_nobody():
    async def scenario():
        module = a_module()
        await module.enter(hello("plan", "ann", PASSWORD, create=True), Guards())
        return await module.enter(hello("plan", "ann", "Wrong-Horse-9"), Guards())

    assert asyncio.run(scenario()) is None


def test_without_the_servers_leave_nobody_makes_a_document():
    async def scenario():
        refused = Hello("plan", {"user": "ann", "password": PASSWORD, "create": True}, "en", may_create=False)
        return await a_module().enter(refused, Guards())

    assert asyncio.run(scenario()) is None


@pytest.mark.parametrize("name", ["app.py", "admin_api.py"])
def test_the_gateway_and_the_settings_pages_do_not_reach_into_a_module(name):
    """Through ``hub`` or ``directory`` they would reach what S3 puts in another process. The one exception is
    ``app.state.hub``, the first app's hub for callers that know one app (in-process tests and tools)."""
    tree = ast.parse((SOURCE / name).read_text())
    reaching = [
        node.lineno
        for node in ast.walk(tree)
        if isinstance(node, ast.Attribute)
        and node.attr in {"hub", "directory"}
        and not _is_app_state_hub(node)
        and not (isinstance(node.value, ast.Name) and node.value.id == "self")
    ]
    assert reaching == [], f"{name} reaches into a module on lines {reaching}"


def _is_app_state_hub(node: ast.Attribute) -> bool:
    value = node.value
    return node.attr == "hub" and isinstance(value, ast.Attribute) and value.attr == "state"
