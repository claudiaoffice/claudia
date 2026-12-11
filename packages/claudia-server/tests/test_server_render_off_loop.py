"""A container's picture is made in the document's worker, not on its loop (E3.15 S6, #614, D1968).

The whole render (the tool, checking and measuring the SVG, the cache) runs as a *view* of the document's executor:
its picture lands through the "Render" step as before, only if the container's text and settings are still what it
was made of. A render takes one of the server's tokens of heavy jobs; one that finds none free waits and is tried
again, until a token is free or a newer change of the container replaces it: it is never dropped.

Here the render service is real (``claudia-render`` with a fake tool, ``boxer``), built in the worker from a
:class:`~claudia_server.containers.RenderRecipe`; the service of the desk on the loop must never render."""

import asyncio
import json
import sys
import textwrap

import pytest

from claudia_creates import SlideModel
from claudia_server import containers as containers_module
from claudia_server import hub as hub_module
from claudia_server.apps.creates.methods import creates_methods
from claudia_server.auth import Account
from claudia_server.containers import RenderDesk, RenderRecipe
from claudia_server.document_executor import LocalTokens
from claudia_server.hub import Hub, MemoryProvider
from claudia_server.server_settings import JobSettings

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="the fake tool is a POSIX script")

ANN = Account("ann", "owner")
ADD = {"slide": "s1", "x": 10, "y": 10, "w": 300, "h": 120, "type": "boxer", "source": "hello"}
MANIFEST = {
    "api": 1,
    "type": "boxer",
    "version": "1.0",
    "title": "Boxer",
    "requires": [{"tool": "boxer"}],
    "params": [],
    "cli": {"argv": ["${tool.boxer}", "${input}", "${output}"], "output": "out.svg"},
}


def boxer(folder, log):
    """A tool that draws a box as wide as its text, and writes down which process ran it and what it drew."""
    path = folder / "boxer"
    path.write_text(
        f"#!{sys.executable}\n"
        + textwrap.dedent(f"""
            import os, sys
            if "--version" in sys.argv:
                print("boxer 2.5.1")
                raise SystemExit(0)
            text = open(sys.argv[1], encoding="utf-8").read().strip()
            with open({str(log)!r}, "a", encoding="utf-8") as seen:
                seen.write(f"{{os.getppid()}} {{text}}\\n")
            width = len(text) * 10
            svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {{width}} 20">'
            svg += f'<rect width="{{width}}" height="20"/></svg>'
            open(sys.argv[2], "w", encoding="utf-8").write(svg)
        """)
    )
    path.chmod(0o755)
    return path


class NotOnTheLoop:
    """The desk's service, as far as the loop may use it: its plugins (for ``check``), never ``render``."""

    def __init__(self, plugins):
        self.plugins = plugins

    async def render(self, kind, source, params=None):
        raise AssertionError("a picture was made on the document's loop")


class Client:
    def __init__(self, hosted, account):
        self.frames = []
        self.connection = hosted.connect(account, lambda text: self.frames.append(json.loads(text)))
        self._next = 0

    def request(self, method, params=None):
        self._next += 1
        self.connection.handle(json.dumps({"id": self._next, "method": method, "params": params}))
        return self.frames[-1]

    def events(self, name):
        return [f["data"] for f in self.frames if f.get("event") == name]


@pytest.fixture(autouse=True)
def _quick(monkeypatch):
    monkeypatch.setattr(hub_module, "RENDER_DELAY", 0.02)
    monkeypatch.setattr(containers_module, "RENDER_RETRY", 0.05)


@pytest.fixture
def setup(tmp_path):
    from claudia_render import PluginRegistry, parse_manifest

    plugins = tmp_path / "plugins"
    plugins.mkdir()
    (plugins / "boxer.json").write_text(json.dumps(MANIFEST))
    log = tmp_path / "drawn.txt"
    tool = boxer(tmp_path, log)
    recipe = RenderRecipe(tmp_path / "state", plugins, {"boxer": str(tool)})
    registry = PluginRegistry()
    registry.load_directory(plugins, tmp_path / "loop-plugins")
    assert parse_manifest(MANIFEST).type in [p.manifest.type for p in registry.plugins()]
    desk = RenderDesk(NotOnTheLoop(registry), recipe=lambda: recipe)
    return desk, log


def drawn(log):
    return [line.split(" ", 1) for line in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []


def scenario(desk, body, *, tokens=None):
    async def run():
        hub = Hub(
            MemoryProvider(SlideModel),
            methods=creates_methods,
            renderings=desk,
            tokens=tokens,
            jobs=JobSettings(wait_seconds=0.0),
        )
        hosted = await hub.open("deck", create=True)
        try:
            await body(hosted, Client(hosted, ANN))
        finally:
            await hub.stop()

    asyncio.run(run())


def test_a_containers_picture_is_made_in_the_documents_worker_and_lands_as_before(setup):
    desk, log = setup

    async def body(hosted, ann):
        added = ann.request("add_container", ADD)["result"]
        await hosted.rendered()
        definition = hosted.document.model.containers[added["container"]]
        assert definition.image is not None
        assert hosted.document.model.images[definition.image].width == 50  # measured in the worker, "hello" is 5 wide
        (told,) = ann.events("render_result")
        assert told["ok"] is True
        ((parent, text),) = drawn(log)
        assert text == "hello"
        assert int(parent) in hosted.executor.worker_pids()  # the tool was started by the document's worker

    scenario(desk, body)


def test_a_render_that_finds_no_token_free_waits_and_is_drawn_once_one_is(setup):
    desk, log = setup
    tokens = LocalTokens(0)

    async def body(hosted, ann):
        added = ann.request("add_container", ADD)["result"]
        await asyncio.sleep(0.4)  # work: several tries find no token
        assert hosted.document.model.containers[added["container"]].image is None
        assert ann.events("render_result") == []  # not given up: nothing is said yet
        tokens.count = 1
        await hosted.rendered()
        assert hosted.document.model.containers[added["container"]].image is not None
        assert [text for _, text in drawn(log)] == ["hello"]
        assert tokens.taken == 0

    scenario(desk, body, tokens=tokens)


def test_a_newer_change_replaces_a_render_that_waits_for_a_token(setup):
    desk, log = setup
    tokens = LocalTokens(0)

    async def body(hosted, ann):
        added = ann.request("add_container", ADD)["result"]
        await asyncio.sleep(0.2)  # work: the first render waits for a token
        ann.request("set_container_source", {"id": added["container"], "source": "hello again"})
        await asyncio.sleep(0.2)  # work: and so does the newer one
        tokens.count = 1
        await hosted.rendered()
        assert [text for _, text in drawn(log)] == ["hello again"]
        definition = hosted.document.model.containers[added["container"]]
        assert hosted.document.model.images[definition.image].width == 110

    scenario(desk, body, tokens=tokens)


def test_a_render_past_its_time_limit_stops_its_worker_and_says_so(setup, monkeypatch):
    desk, log = setup

    async def body(hosted, ann):
        hosted.executor.settings = JobSettings(wait_seconds=0.0, limits={"render": 0.001})
        added = ann.request("add_container", ADD)["result"]
        await hosted.rendered()
        assert hosted.document.model.containers[added["container"]].image is None
        (told,) = ann.events("render_result")
        assert told["ok"] is False and "too long" in told["message"]

    scenario(desk, body)


@pytest.mark.parametrize("keep", [True, False])
def test_a_worker_keeps_pictures_on_disk_only_where_the_server_may(tmp_path, monkeypatch, keep):
    """A server of sealed documents keeps no picture on disk (SEC-42): the recipe carries that to the worker."""
    plugins = tmp_path / "plugins"
    plugins.mkdir()
    (plugins / "boxer.json").write_text(json.dumps(MANIFEST))
    tool = boxer(tmp_path, tmp_path / "drawn.txt")
    monkeypatch.setattr(containers_module, "_RENDERS", None)
    recipe = RenderRecipe(tmp_path / "state", plugins, {"boxer": str(tool)}, keep_results=keep)
    containers_module.render_in_worker(recipe, "boxer", "hello", {})
    results = tmp_path / "state" / "render" / "results"
    kept = [p for p in results.rglob("*") if p.is_file()] if results.exists() else []
    assert bool(kept) is keep
