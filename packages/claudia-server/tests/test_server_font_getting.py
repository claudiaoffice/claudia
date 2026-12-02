"""Get and Get all in Fonts… (E3.13 slice d; D1800, D1802, D1803, D1804), called the way a window calls them: the
document's own connection, with the server's fonts, its Gets (``FontGetter``) and a fake list of font sources whose
files lie in the test's folder. Nothing reaches the internet. ``specs/fonts/fonts-get.feature``: the scenarios tagged
``@unit:packages/claudia-server/tests/test_server_font_getting.py`` are the tests named after them here.

Here, as in the feature's Background, "Studio server" gets open fonts, and the document "report" asks for Lato and Lora
(missing, on Google Fonts), Liberation Serif (drawn in Tinos, on the Liberation fonts) and Calibri (drawn in Carlito,
which no font source has)."""

from __future__ import annotations

import asyncio
import hashlib
import json
import threading

import pytest
from test_server_composes import ANN, BEN, VERA

from claudia_composes import TextModel
from claudia_core import CreateStyle, Document, MemoryStore, StyleDef, encode
from claudia_fonts import COLLECTION_FILE, FontSources
from claudia_fonts.testing import make_font, served_from, write_font_sources
from claudia_server.admin_fonts import ServerFonts
from claudia_server.admin_sessions import AdminSessions
from claudia_server.auth import Account
from claudia_server.composes import composes_methods
from claudia_server.document_fonts import DocumentFonts
from claudia_server.font_getting import FontGetter
from claudia_server.fonts import FontService
from claudia_server.protocol import Context, Later, Limits, RequestError, answered
from claudia_server.server_settings import FontSettings

ASKED_FOR = ("Lato", "Lora", "Liberation Serif", "Calibri")
AI = Account.for_ai()  # no list of methods: what is refused here is refused by get_fonts itself


class Studio:
    """ "Studio server": Fraunces, and the same-widths stand-ins Tinos and Carlito, shipped; a folder its Gets add to;
    its font settings; a fake list of font sources whose downloads it counts."""

    def __init__(self, tmp_path, google=("Lato", "Lora"), change_list=lambda data: data):
        shipped = tmp_path / "shipped"
        shipped.mkdir()
        (shipped / COLLECTION_FILE).write_text(
            json.dumps({"format": 1, "name": "shipped", "licence": "OFL-1.1", "redistributable": True})
        )
        for family in ("Fraunces", "Tinos", "Carlito"):
            make_font(shipped / f"{family}-Regular.ttf", family)
        self.added = tmp_path / "added"
        self.service = FontService.from_folders([], tmp_path / "webfonts", shipped=[shipped], added_root=self.added)
        self.settings = FontSettings()
        self.name: str | None = "Studio server"
        self.served = tmp_path / "served"
        self.sources = FontSources.from_data(change_list(write_font_sources(self.served, google=google)))
        self.downloaded: list[str] = []
        self.gate: threading.Event | None = None  # a download waits for it while it is not set
        self.getter = self.restarted()

    def download(self, url: str) -> bytes:
        if self.gate is not None:
            self.gate.wait(timeout=30)
        self.downloaded.append(url)
        return served_from(self.served)(url)

    def restarted(self) -> FontGetter:
        """The getter a server has after a start: its register is empty."""
        return FontGetter(
            self.service,
            lambda: self.settings,
            sources=lambda: self.sources,
            download=lambda _source: self.download,
        )

    def families(self) -> set[str]:
        return {f.family for f in self.service.catalogue.fonts()}

    def open(self, families=ASKED_FOR, kept: dict[str, bytes] | None = None) -> Window:
        doc = Document(TextModel(), store=MemoryStore())
        fonts = DocumentFonts(lambda: self.service.catalogue, lambda: kept or {})
        fonts.attach(doc)
        window = Window(self, doc, fonts)
        for n, family in enumerate(families, start=1):
            window.add_style(f"asks-{n}", f"'{family}', serif")
        return window


class Window:
    """The windows of one document: what they are told (``events``) and the requests they send."""

    def __init__(self, studio: Studio, doc: Document, fonts: DocumentFonts):
        self.studio = studio
        self.doc = doc
        self.fonts = fonts
        self.events: list[dict] = []

    def add_style(self, style_id: str, font: str) -> None:
        """A style based on Body text that asks for ``font``, made by Ann."""
        style = StyleDef(style_id, f"Asks for {font}", "", "body", {"font-family": font})
        self.call("apply", {"command": encode(CreateStyle(style))}, ANN)

    def context(self, account: Account) -> Context:
        return Context(
            self.doc,
            account,
            Limits(),
            broadcast=self.events.append,
            document_fonts=lambda: self.fonts,
            server_fonts=lambda: ServerFonts(AdminSessions(), self.studio.service, lambda: self.studio.name),
            font_getter=lambda: self.studio.getter,
        )

    def call(self, name: str, params: dict | None = None, account: Account = BEN):
        return answered(composes_methods.dispatch(self.context(account), name, params))

    def later(self, families: list[str], account: Account = BEN) -> Later:
        """``get_fonts`` sent, its answer still to come."""
        result = composes_methods.dispatch(self.context(account), "get_fonts", {"families": families})
        assert isinstance(result, Later)
        return result

    def get(self, *families: str, account: Account = BEN) -> dict:
        return self.call("get_fonts", {"families": list(families)}, account)

    def refused(self, families: list, account: Account = BEN) -> RequestError:
        with pytest.raises(RequestError) as caught:
            self.call("get_fonts", {"families": families}, account)
        return caught.value

    def answer(self) -> dict:
        return self.call("fonts_in_document")

    def row(self, family: str) -> dict:
        return next(r for r in self.answer()["fonts"] if r["family"] == family)

    def history(self) -> list[dict]:
        return self.call("log")

    def getting(self, family: str) -> list[tuple]:
        """What the windows were told of a Get of ``family``: (state, code) in order."""
        return [
            (e["data"]["state"], e["data"].get("code"))
            for e in self.events
            if e["event"] == "fonts_getting" and e["data"]["family"] == family
        ]


@pytest.fixture
def studio(tmp_path):
    return Studio(tmp_path)


@pytest.fixture
def report(studio):
    return studio.open()


# -- the rows ---------------------------------------------------------------------------------------------------------
def test_only_the_rows_a_font_source_has_offer_get(report):
    rows = {r["family"]: r for r in report.answer()["fonts"]}
    assert {family: rows[family]["status"] for family in ASKED_FOR} == {
        "Lato": "missing",
        "Lora": "missing",
        "Liberation Serif": "stand-in",
        "Calibri": "stand-in",
    }
    assert {family: rows[family]["source"] for family in ASKED_FOR} == {
        "Lato": "Google Fonts",
        "Lora": "Google Fonts",
        "Liberation Serif": "the Liberation fonts",
        "Calibri": None,
    }
    lato = report.studio.sources.find("Lato")
    assert rows["Lato"]["source_size"] == lato.download_size
    assert rows["Calibri"]["source_size"] is None
    assert (rows["Calibri"]["windows_family"], rows["Lato"]["windows_family"]) == (True, False)
    assert report.answer()["getting"] == {"on": True, "limit": 2 * 1024**3, "at_once": 20}


def test_a_row_shown_as_written_offers_no_get(report):
    """D1800: getting cannot bring back the file a document was written with; a font that is here needs none."""
    assert report.row("Lato")["source"] == "Google Fonts"
    report.get("Lato")
    assert report.row("Lato")["status"] == "as-written"
    assert report.row("Lato")["source"] is None


def test_no_row_offers_get_while_the_switch_is_off(studio, report):
    studio.settings.get_open_fonts = False
    assert {r["source"] for r in report.answer()["fonts"]} == {None}
    assert report.answer()["getting"]["on"] is False


# -- Get -------------------------------------------------------------------------------------------------------------
@pytest.mark.must_not_break("E3.13")
def test_get_puts_the_font_on_the_server_and_the_document_shows_it_as_written(studio, report):
    """The key risk of Get in a document: the font comes onto the server but the document does not pin it in one step
    of its person, naming the server, or the other windows are not told how it goes."""
    before = len(report.history())
    answer = report.get("Lato")
    assert answer["got"] == ["Lato"] and answer["failed"] == []
    assert "Lato" in studio.families()
    assert report.row("Lato")["status"] == "as-written"
    steps = report.history()[before:]
    assert [(s["author"], s["summary"]) for s in steps] == [("ben", "got Lato from Google Fonts for Studio server")]
    assert answer["revision"] == steps[-1]["revision"]
    states = report.getting("Lato")
    assert states[0] == ("getting", None) and states[-1] == ("done", None)
    told = [e["data"] for e in report.events if e["event"] == "fonts_getting"]
    assert told[-1]["source"] == "Google Fonts" and told[-1]["done"] == told[-1]["total"]


def test_a_family_sent_twice_is_got_once(studio, report):
    before = len(report.history())
    assert report.get("Lato", "lato")["got"] == ["Lato"]
    [step] = report.history()[before:]
    assert step["summary"] == "got Lato from Google Fonts for Studio server"


def test_the_history_line_says_this_server_while_the_server_has_no_name(studio, report):
    studio.name = None
    report.get("Lato")
    assert report.history()[-1]["summary"] == "got Lato from Google Fonts for this server"


def test_get_all_is_one_history_line_naming_each_font_and_where_it_came_from(studio, report):
    before = len(report.history())
    answer = report.get("Lato", "Lora", "Liberation Serif")
    assert answer["got"] == ["Lato", "Lora", "Liberation Serif"]  # in the order asked for
    assert {report.row(f)["status"] for f in ("Lato", "Lora", "Liberation Serif")} == {"as-written"}
    [step] = report.history()[before:]
    assert step["summary"] == (
        "got 3 fonts for Studio server: Lato and Lora from Google Fonts, Liberation Serif from the Liberation fonts"
    )


def test_get_all_from_one_source_names_it_once(studio, report):
    """D1802: "Ann got 3 fonts from Google Fonts for Studio server: Lato, Roboto and Lora"."""
    before = len(report.history())
    report.get("Lato", "Lora")
    [step] = report.history()[before:]
    assert step["summary"] == "got 2 fonts from Google Fonts for Studio server: Lato and Lora"


def test_a_style_linked_name_is_got_and_pinned(tmp_path):
    """D1800: "Open Sans Light" is Open Sans; the source answers with Open Sans, and the row turns As written."""
    studio = Studio(tmp_path, google=("Open Sans",))
    document = studio.open(("Open Sans Light",))
    assert document.row("Open Sans Light")["source"] == "Google Fonts"
    assert document.get("Open Sans Light")["got"] == ["Open Sans Light"]
    row = document.row("Open Sans Light")
    assert row["status"] == "as-written"
    assert {f["sha256"] for f in row["written_with"]} == {
        f.sha256 for f in studio.service.catalogue.fonts_of("Open Sans")
    }
    assert document.history()[-1]["summary"] == "got Open Sans Light from Google Fonts for Studio server"


def _a_file_over_16_mb(data: dict) -> dict:
    data["sources"][0]["families"][0]["files"][0][1] = 16 * 1024 * 1024 + 1
    return data


def test_a_family_with_a_file_over_16_mb_offers_no_get_and_says_it_is_too_large(tmp_path):
    """Edge case 19 and D1803 (16 MB a file): Noto Color Emoji and the like. Before, every Get of them failed, said to
    be unreachable."""
    studio = Studio(tmp_path, change_list=_a_file_over_16_mb)
    document = studio.open()
    lato = document.row("Lato")
    assert (lato["source"], lato["too_large"]) == (None, studio.sources.find("Lato").download_size)
    assert document.row("Lora")["too_large"] is None
    refused = document.refused(["Lato"])
    assert refused.code == "command_error" and "too large" in refused.message
    assert studio.downloaded == []


def test_a_second_window_of_the_same_document_sees_getting_and_one_step(studio, report):
    """Waiting is for another document's Get; two windows of one document both say Getting…, and the pin is one step."""
    before = len(report.history())
    studio.gate = threading.Event()

    async def both() -> list[dict]:
        first = asyncio.create_task(report.later(["Lato"], ANN).work)
        await asyncio.sleep(0)  # the first Get registers itself
        second = asyncio.create_task(report.later(["Lato"], BEN).work)
        await asyncio.sleep(0)
        assert studio.gate is not None
        studio.gate.set()
        return await asyncio.gather(first, second)

    asyncio.run(both())
    assert ("waiting", None) not in report.getting("Lato")
    assert len(report.history()) == before + 1


def test_a_kept_family_is_not_got(tmp_path):
    """D1800: getting cannot bring back the file the document was written with: a Kept row has no Get."""
    studio = Studio(tmp_path)
    lato = make_font(tmp_path / "kept-lato.ttf", "Lato").read_bytes()
    document = studio.open(("Lato",), kept={hashlib.sha256(lato).hexdigest(): lato})
    assert document.row("Lato")["status"] == "kept"
    assert "not missing" in document.refused(["Lato"]).message


def test_a_get_that_breaks_on_the_server_ends_as_failed_and_says_so(studio, report):
    """Anything the Get's thread raises ends the family as failed, with a code of its own; no row stays Getting…"""
    studio.added.write_text("a file where the folder of added fonts should be")
    answer = report.get("Lato")
    assert answer["failed"] == [{"family": "Lato", "code": "server-error"}]
    assert report.getting("Lato")[-1] == ("failed", "server-error")


def test_undo_takes_back_the_pin_and_the_server_keeps_the_font(studio, report):
    report.get("Lato")
    pinned = report.row("Lato")["written_with"]
    assert pinned
    report.call("undo", {})
    assert report.row("Lato")["written_with"] is None
    assert report.row("Lato")["status"] == "as-written"  # Studio server has it now
    assert "Lato" in studio.families()
    studio.downloaded.clear()
    report.call("redo", {})  # edge case 27: redo pins again, nothing is downloaded
    assert report.row("Lato")["written_with"] == pinned
    assert studio.downloaded == []


def test_a_get_that_fails_says_why_on_the_row_and_changes_nothing(studio, report):
    (studio.served / "raw.githubusercontent.com").rename(studio.served / "unreachable")
    before = len(report.history())
    answer = report.get("Lato")
    assert answer == {"revision": answer["revision"], "got": [], "failed": [{"family": "Lato", "code": "unreachable"}]}
    assert len(report.history()) == before
    assert report.getting("Lato")[-1] == ("failed", "unreachable")
    assert report.row("Lato")["source"] == "Google Fonts"  # Get stays


def test_partial_success_is_normal(studio, report):
    """Edge case 20: what could be got is got, in one line; the others say why."""
    (studio.served / "github.com").rename(studio.served / "unreachable")
    answer = report.get("Lato", "Liberation Serif")
    assert answer["got"] == ["Lato"]
    assert answer["failed"] == [{"family": "Liberation Serif", "code": "unreachable"}]
    assert report.history()[-1]["summary"] == "got Lato from Google Fonts for Studio server"


# -- d2: two at once (the scenarios of the feature) --------------------------------------------------------------------
def test_two_documents_ask_for_the_same_font_at_once_and_it_is_got_once(studio):
    report, letter = studio.open(("Lora",)), studio.open(("Lora",))

    async def both() -> list[dict]:
        return await asyncio.gather(report.later(["Lora"], ANN).work, letter.later(["Lora"], BEN).work)

    first, second = asyncio.run(both())
    assert first["got"] == second["got"] == ["Lora"]
    assert len([url for url in studio.downloaded if "/lora/" in url]) == 3  # two fonts and the licence, once
    assert (report.history()[-1]["author"], letter.history()[-1]["author"]) == ("ann", "ben")
    assert report.history()[-1]["summary"] == letter.history()[-1]["summary"]
    assert ("waiting", None) in letter.getting("Lora")


def test_a_font_the_server_already_has_is_not_downloaded_again(studio):
    report = studio.open()  # asks for Lato while it is missing: no pin
    studio.open(("Lato",)).get("Lato")
    studio.downloaded.clear()
    before = len(report.history())
    assert report.get("Lato")["got"] == ["Lato"]
    assert studio.downloaded == []
    [step] = report.history()[before:]
    assert step["summary"] == "got Lato from Google Fonts for Studio server"
    assert report.row("Lato")["written_with"]


def test_the_server_restarts_during_a_get(studio):
    """The download runs while the server stops: the server restarted (its register empty) has nothing of it, the
    document nothing either, and the row offers Get again."""
    report = studio.open()
    before = len(report.history())
    studio.gate = threading.Event()

    async def stopped_while_getting() -> None:
        running = asyncio.create_task(report.later(["Lato"]).work)
        await asyncio.sleep(0)  # the Get registers itself and waits for its download
        studio.getter = studio.restarted()
        assert "Lato" not in studio.families()
        assert len(report.history()) == before
        assert report.row("Lato")["source"] == "Google Fonts"
        running.cancel()
        assert studio.gate is not None
        studio.gate.set()  # the old thread ends; the process it belonged to is gone

    asyncio.run(stopped_while_getting())


# -- d2: failures and refusals ---------------------------------------------------------------------------------------
def test_the_servers_space_for_got_fonts_is_full(studio, report):
    studio.settings.got_fonts_limit = 1
    answer = report.get("Lato")
    assert answer["failed"] == [{"family": "Lato", "code": "space-full"}]
    assert studio.downloaded == []
    assert report.answer()["getting"]["limit"] == 1  # the row says the limit in words


def test_a_page_asks_for_a_family_the_document_does_not_ask_for(studio, report):
    refused = report.refused(["Roboto"])
    assert refused.code == "command_error"
    assert "Roboto" in refused.message
    assert studio.downloaded == [] and "Roboto" not in studio.families()


def test_at_most_20_fonts_at_a_time(tmp_path):
    names = tuple(f"Family {chr(ord('A') + n)}" for n in range(25))
    studio = Studio(tmp_path, google=names)
    document = studio.open(names)
    assert document.refused(list(names[:21])).code == "command_error"
    assert sorted(document.get(*names[:20])["got"]) == sorted(names[:20])
    offered = [r["family"] for r in document.answer()["fonts"] if r["source"]]
    assert offered == list(names[20:])


@pytest.mark.parametrize(
    ("families", "why"),
    [
        (["Calibri"], "no font source has"),  # D1806: a Microsoft font
        (["Fraunces"], "not missing"),  # D1800: pinned, as written; getting cannot bring back another file
        ([], "choose"),
    ],
)
def test_get_is_refused_for_what_it_is_not_for(report, families, why):
    report.add_style("pull-quote", "Fraunces")
    refused = report.refused(families)
    assert refused.code == "command_error"
    assert why in refused.message


def test_get_is_refused_while_the_switch_is_off_or_there_is_no_folder(studio, report):
    studio.settings.get_open_fonts = False
    assert report.refused(["Lato"]).code == "command_error"
    studio.settings.get_open_fonts = True
    studio.service.added_root = None
    assert report.refused(["Lato"]).code == "command_error"
    assert studio.downloaded == []


def test_a_viewer_and_the_ai_never_get_fonts(studio, report):
    """A viewer sees what is missing but has no Get; the ai never gets fonts (edge case 23)."""
    assert report.refused(["Lato"], VERA).code == "forbidden"
    assert report.refused(["Lato"], AI).code == "forbidden"
    assert studio.downloaded == []
    assert report.row("Lato")["source"] == "Google Fonts"  # a person still may
