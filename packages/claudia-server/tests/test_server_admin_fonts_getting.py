"""Server settings ▸ Fonts for fonts got from font sources (E3.13 slice d, d3; D1803, D1804, D1805): the switch and
the limit, the space got fonts take, a got collection's card, and removing a collection for real.

The server here is wired as the command line wires it: every app, an administrator, and documents opened through their
own connection, so "documents open now" are real ones. A got collection is made with ``add_collection(..., got=True)``,
as the Get of a font source (d2) makes it."""

from contextlib import ExitStack

import pytest
from starlette.testclient import TestClient
from test_server_admin_fonts import PASSWORD, collection
from test_server_import import hello, request

from claudia_composes import TextModel
from claudia_computes import WorkbookModel
from claudia_core.testing import ListModel
from claudia_creates import SlideModel
from claudia_fonts import Catalogue, add_collection
from claudia_fonts.testing import make_font
from claudia_server import Hub, MemoryProvider, ScryptDirectory, create_app, methods_for
from claudia_server.admin import AdminDirectory
from claudia_server.admin_api import AdminContext, AiRuntime
from claudia_server.admin_sessions import AdminSessions
from claudia_server.fonts import FontService
from claudia_server.server_settings import ServerSettings, load_settings
from claudia_server.suite import Module, Suite

MB = 1024**2
GOOGLE = "https://github.com/google/fonts/tree/3be84ec/ofl"


class Studio:
    """ "Studio server": its shipped fonts, the folder its settings add to, and an administrator signed in."""

    def __init__(self, tmp_path):
        self.tmp_path = tmp_path
        self.state = tmp_path / "state"
        (tmp_path / "made").mkdir()
        collection(tmp_path / "shipped" / "inter", "Inter", fonts=(("Inter", "Regular"),))
        self.fonts = FontService.from_folders(
            [], tmp_path / "webfonts", shipped=[tmp_path / "shipped"], added_root=self.state / "fonts"
        )
        admins = AdminDirectory(cost=2**4)
        admins.add("anna", PASSWORD, added="2026-11-01T00:00:00Z")
        self.settings = ServerSettings(max_documents=20)
        admin = AdminContext(
            admins=admins,
            sessions=AdminSessions(),
            settings=self.settings,
            state_dir=self.state,
            ai_runtime=AiRuntime(models=(ListModel,), enabled=False),
            exposed=True,
            fonts=self.fonts,
        )
        modules = [
            Module(Hub(MemoryProvider(model), methods=methods_for(model)), ScryptDirectory(cost=2**4))
            for model in (TextModel, WorkbookModel, SlideModel)
        ]
        self.client = TestClient(create_app(Suite(modules), admin=admin, fonts=self.fonts))
        token = self.client.post("/api/admin/login", json={"name": "anna", "password": PASSWORD}).json()["token"]
        self.client.headers["authorization"] = f"Bearer {token}"
        self._made = 0

    def got(self, family: str, *styles: str) -> str:
        """``family`` got from Google Fonts (as d2's Get adds it); its card's id."""
        files = []
        for style in styles or ("Regular",):
            self._made += 1
            path = make_font(self.tmp_path / "made" / f"{self._made}.ttf", family, style)
            files.append((f"{family}-{style}.ttf", path.read_bytes()))
        folder = add_collection(
            self.state / "fonts",
            files,
            Catalogue.from_collections([]),
            name=f"{family} · Google Fonts",
            licence="OFL-1.1",
            redistributable=True,
            added_by="",
            added="2026-12-01",
            source=f"{GOOGLE}/{family.lower()}",
            version="google/fonts@3be84ec",
            got=True,
        )
        self.fonts.reload()
        return folder.name

    def added(self, family: str, data: bytes) -> str:
        """``family`` added by an administrator through Add fonts…, from the bytes ``data``; its card's id."""
        folder = add_collection(
            self.state / "fonts",
            [(f"{family}.ttf", data)],
            Catalogue.from_collections([]),
            name=f"{family} house",
            licence="OFL-1.1",
            redistributable=True,
            added_by="anna",
            added="2026-11-20",
        )
        self.fonts.reload()
        return folder.name

    def page(self) -> dict:
        answer = self.client.get("/api/admin/fonts")
        assert answer.status_code == 200, answer.text
        return answer.json()

    def card(self, card_id: str) -> dict:
        return next(c for c in self.page()["collections"] if c["id"] == card_id)

    def open_document(self, stack: ExitStack, app: str, doc: str, family: str):
        """A document of ``app`` whose body text asks for ``family``, open in a window while ``stack`` lasts."""
        ws = stack.enter_context(self.client.websocket_connect(f"/api/{app}/docs/{doc}/ws"))
        ws.send_json(hello(create=True))
        assert ws.receive_json()["ok"]
        style = "body" if app == "composes" else "body-text"
        assert request(ws, "change_style", {"style": style, "set": {"font-family": family}})["ok"]
        return ws


@pytest.fixture
def studio(tmp_path):
    made = Studio(tmp_path)
    with made.client:
        yield made


# -- the switch and the limit (D1803) ---------------------------------------------------------------------------------
def test_the_page_says_getting_is_on_with_2_gb_of_which_nothing_is_used_yet(studio):
    assert studio.page()["getting"] == {"on": True, "limit": 2 * 1024**3, "used": 0}


def test_the_space_counts_only_the_fonts_got_from_font_sources(studio):
    studio.got("Lato", "Regular", "Bold")
    studio.got("Lora")
    studio.added("House Sans", make_font(studio.tmp_path / "house.ttf", "House Sans").read_bytes())
    got = [p for p in (studio.state / "fonts").rglob("*.ttf") if "google-fonts" in p.parent.name]
    assert len(got) == 3
    assert studio.page()["getting"]["used"] == sum(p.stat().st_size for p in got)
    assert studio.fonts.got_bytes() == sum(p.stat().st_size for p in got)


def test_the_administrator_switches_getting_off_and_it_stays_off_after_a_restart(studio):
    answer = studio.client.patch("/api/admin/fonts/getting", json={"on": False})
    assert answer.status_code == 200, answer.text
    assert answer.json()["getting"]["on"] is False
    assert "collections" in answer.json(), "a change answers the whole page"
    assert studio.settings.fonts.get_open_fonts is False
    assert load_settings(studio.state, default_max_documents=1).fonts.get_open_fonts is False
    assert studio.settings.changed["fonts"].by == "anna"


def test_the_administrator_changes_the_limit_to_500_mb(studio):
    answer = studio.client.patch("/api/admin/fonts/getting", json={"limit": 500 * MB})
    assert answer.json()["getting"] == {"on": True, "limit": 500 * MB, "used": 0}
    assert load_settings(studio.state, default_max_documents=1).fonts.got_fonts_limit == 500 * MB


@pytest.mark.parametrize("body", [{"limit": 99 * MB}, {"limit": "2 GB"}, {"on": "no"}, {"limit": None}])
def test_a_limit_below_100_mb_or_a_switch_that_is_no_yes_or_no_is_refused_and_nothing_changes(studio, body):
    answer = studio.client.patch("/api/admin/fonts/getting", json=body)
    assert answer.status_code == 400
    if "limit" in body:
        assert "at least 100 MB" in answer.json()["detail"]
    assert studio.page()["getting"] == {"on": True, "limit": 2 * 1024**3, "used": 0}


def test_only_an_administrator_changes_getting(studio):
    answer = studio.client.patch("/api/admin/fonts/getting", json={"on": False}, headers={"authorization": "Bearer x"})
    assert answer.status_code == 401
    assert studio.settings.fonts.get_open_fonts is True


# -- a got collection's card (D1804) ----------------------------------------------------------------------------------
def test_a_got_collection_says_it_was_got_on_request_from_where_and_names_no_person(studio):
    lato = studio.got("Lato")
    card = studio.card(lato)
    assert {key: card[key] for key in ("name", "licence", "may_go", "got", "version", "added", "added_by")} == {
        "name": "Lato · Google Fonts",
        "licence": "OFL-1.1",
        "may_go": "anywhere",
        "got": True,
        "version": "google/fonts@3be84ec",
        "added": "2026-12-01",
        "added_by": "",
    }
    assert card["source"] == f"{GOOGLE}/lato" and card["families"] == ["Lato"]
    assert studio.card("shipped")["got"] is False


# -- removing for real (D1805) ----------------------------------------------------------------------------------------
@pytest.mark.must_not_break("E3.13")
def test_the_removal_says_what_is_deleted_and_counts_the_documents_open_now_that_ask_for_its_fonts(studio):
    """The key risk of removing a collection for real: the administrator is not told what is lost, or is told which
    documents are on the server (D1804). The answer is counts, of files, bytes and documents open now, in any app."""
    lato = studio.got("Lato", "Regular", "Bold")
    files = sorted((studio.state / "fonts" / lato).glob("*.ttf"))
    with ExitStack() as stack:
        studio.open_document(stack, "composes", "report", "Lato")
        studio.open_document(stack, "creates", "talk", "Lato")
        studio.open_document(stack, "composes", "letter", "Inter")
        with ExitStack() as closed:
            studio.open_document(closed, "composes", "closed-again", "Lato")
        answer = studio.client.get(f"/api/admin/fonts/collections/{lato}/removal")
    assert answer.status_code == 200, answer.text
    assert answer.json() == {"files": 2, "bytes": sum(p.stat().st_size for p in files), "open_documents": 2}


def test_the_removal_of_a_collection_not_added_here_is_refused(studio):
    assert studio.client.get("/api/admin/fonts/collections/shipped/removal").status_code == 409
    assert studio.client.get("/api/admin/fonts/collections/nothing/removal").status_code == 404


def test_removing_a_collection_deletes_the_copies_for_browsers_but_not_one_another_collection_still_needs(studio):
    shared = make_font(studio.tmp_path / "shared.ttf", "Lato", "Italic").read_bytes()
    lato = studio.got("Lato")
    house = studio.added("Lato", shared)  # the same file as a font of the collection removed below
    lato_folder = studio.state / "fonts" / lato
    (lato_folder / "Lato-Italic.ttf").write_bytes(shared)
    studio.fonts.reload()
    hashes = {font.sha256 for font in studio.fonts.catalogue.fonts() if font.family == "Lato"}
    assert len(hashes) == 2
    for sha256 in hashes:
        assert studio.client.get(f"/api/fonts/{sha256}.woff2").status_code == 200
    copies = {sha256: studio.tmp_path / "webfonts" / f"{sha256}.woff2" for sha256 in hashes}
    assert all(path.is_file() for path in copies.values())

    answer = studio.client.delete(f"/api/admin/fonts/collections/{lato}")

    assert answer.status_code == 200, answer.text
    assert not lato_folder.exists()
    still = {font.sha256 for font in studio.fonts.catalogue.fonts()}
    assert {sha256: path.is_file() for sha256, path in copies.items()} == {s: s in still for s in hashes}
    assert any(path.is_file() for path in copies.values()) and house in {c["id"] for c in answer.json()["collections"]}


def test_removing_a_collection_not_got_deletes_its_copies_for_browsers_too(studio):
    house = studio.added("House Sans", make_font(studio.tmp_path / "house.ttf", "House Sans").read_bytes())
    [font] = studio.fonts.catalogue.fonts_of("House Sans")
    assert studio.client.get(f"/api/fonts/{font.sha256}.woff2").status_code == 200
    assert studio.client.delete(f"/api/admin/fonts/collections/{house}").status_code == 200
    assert not (studio.tmp_path / "webfonts" / f"{font.sha256}.woff2").exists()


# -- the server's fonts changed: every open document hears it ---------------------------------------------------------
def _hears_server_fonts_changed(ws) -> None:
    for _ in range(50):
        frame = ws.receive_json()
        if frame.get("event") == "ephemeral" and frame["data"].get("kind") == "server_fonts_changed":
            return
    raise AssertionError("the window was not told that the server's fonts changed")


def test_an_open_document_hears_when_getting_is_switched_off_or_a_collection_is_removed(studio):
    """Edge case 21 and the removal: Fonts… and the notice on opening ask for their rows again at once."""
    lato = studio.got("Lato")
    with ExitStack() as stack:
        ws = studio.open_document(stack, "composes", "report", "Lato")
        assert studio.client.patch("/api/admin/fonts/getting", json={"on": False}).status_code == 200
        _hears_server_fonts_changed(ws)
        assert studio.client.delete(f"/api/admin/fonts/collections/{lato}").status_code == 200
        _hears_server_fonts_changed(ws)


def test_a_removal_whose_counts_changed_since_the_page_showed_them_removes_nothing_and_says_the_new_ones(studio):
    """Edge case 22: the page sends the counts it showed; when they changed (a Get ran meanwhile), it asks again."""
    lato = studio.got("Lato")
    shown = studio.client.get(f"/api/admin/fonts/collections/{lato}/removal").json()
    with ExitStack() as stack:
        studio.open_document(stack, "composes", "report", "Lato")
        answer = studio.client.request("DELETE", f"/api/admin/fonts/collections/{lato}", json={"removal": shown})
        assert answer.status_code == 409, answer.text
        assert answer.json()["removal"] == shown | {"open_documents": 1}
        assert (studio.state / "fonts" / lato).is_dir()
        again = studio.client.request(
            "DELETE", f"/api/admin/fonts/collections/{lato}", json={"removal": answer.json()["removal"]}
        )
    assert again.status_code == 200, again.text
    assert not (studio.state / "fonts" / lato).exists()
