"""A font that may only stay on this server never leaves with a document (E3.13 slice k, D1059): not in a download,
not in an export of any kind, also when the document holds a copy of it, as a font moved to the server from the file
it was imported from does (D1058). ``specs/fonts/fonts-add-and-move.feature``: a font that was moved to the server is
not given to the people outside it. Every file is generated here (seams 2 and 3)."""

import asyncio
import base64
import hashlib
import json
from contextlib import contextmanager
from pathlib import Path

import pytest
from claudia_composes_io import text_to_docx, text_to_odt
from starlette.testclient import TestClient
from test_server_embedded_fonts import SERIF, docx_carrying, entries, exported, font, imported, odf_carrying, row, text
from test_server_import import PASSWORD, request

from claudia_composes import TextModel
from claudia_document_file import KdfParams, read_fonts, read_original, unlock
from claudia_fonts import COLLECTION_FILE
from claudia_fonts.testing import make_font
from claudia_odf_io import odf_fonts
from claudia_opc_io import docx_fonts
from claudia_server import Hub, create_app
from claudia_server.admin_fonts import ServerFonts
from claudia_server.admin_sessions import AdminSessions
from claudia_server.apps.composes.methods import composes_methods
from claudia_server.fonts import FontService
from claudia_server.sealed import SealedDocuments

CHEAP = KdfParams(iterations=1, memory_kib=64, lanes=1)


class Studio:
    """A server that keeps its documents sealed, with Inter, a folder its settings add to, and an administrator."""

    def __init__(self, tmp_path: Path):
        shipped = tmp_path / "shipped"
        shipped.mkdir()
        (shipped / COLLECTION_FILE).write_text(
            json.dumps({"format": 1, "name": "shipped", "licence": "OFL-1.1", "redistributable": True})
        )
        make_font(shipped / "Inter-Regular.ttf", "Inter")
        self.fonts = FontService.from_folders(
            [], tmp_path / "webfonts", shipped=[shipped], added_root=tmp_path / "added"
        )
        self.store = SealedDocuments(tmp_path / "docs", TextModel, kdf=CHEAP)
        self.sessions = AdminSessions()
        self.token = self.sessions.issue("root")
        self.hub = Hub(self.store, methods=composes_methods, font_catalogue=lambda: self.fonts.catalogue)
        self.hub.server_fonts = ServerFonts(self.sessions, self.fonts, lambda: "Studio server")
        self.docs = tmp_path / "docs"


@pytest.fixture
def studio(tmp_path):
    return Studio(tmp_path)


@contextmanager
def importing(studio, data, name):
    """A window in a new document imported from ``data`` on the studio server."""
    with TestClient(create_app(studio.hub, studio.store)) as client, imported(client, data, name) as ws:
        yield ws


def moved(ws, studio):
    """Add to server… on the line of Source Serif 4, signed in as the administrator."""
    params = {"family": SERIF, "admin": studio.token}
    answer = request(ws, "add_font_to_server", params | {"licence": "Embedded in Letter.docx; licence not stated"})
    assert answer["ok"], answer
    assert row(ws, SERIF)["status"] == "as-written"


def downloaded(ws, tmp_path):
    answer = request(ws, "download_claudia", {"password": PASSWORD})
    assert answer["ok"], answer
    copy = tmp_path / "copy.claudia"
    copy.write_bytes(base64.b64decode(answer["result"]["data"]))
    keys = unlock(copy, "ann", PASSWORD).keys
    return read_fonts(copy, keys), read_original(copy, keys)


@pytest.mark.parametrize("fmt", ["docx", "odt"])
def test_a_font_moved_to_the_server_leaves_with_no_download_and_no_export(studio, tmp_path, fmt):
    serif = font(tmp_path)
    if fmt == "docx":
        data = docx_carrying(text_to_docx(text(title=SERIF)), SERIF, serif)
    else:
        data = odf_carrying(text_to_odt(text(title=SERIF)), SERIF, [serif])
    with importing(studio, data, f"Letter.{fmt}") as ws:
        assert row(ws, SERIF)["came_with"] == f"Letter.{fmt}", "the note of the move can say where it came from"
        fonts, original = downloaded(ws, tmp_path)
        assert hashlib.sha256(serif).hexdigest() in fonts and original == data, "before the move it goes along"
        moved(ws, studio)
        fonts, original = downloaded(ws, tmp_path)
        assert fonts == {} and original is None, "neither as a kept font nor inside the file it came with"
        office = exported(ws, fmt)
        assert (docx_fonts if fmt == "docx" else odf_fonts)(office) == ()
        assert serif not in office
        claudia = request(ws, "export_claudia", {"include_history": True})
        assert claudia["ok"], claudia
        assert not [n for n in entries(base64.b64decode(claudia["result"]["data"])) if n.startswith("fonts/")]


def test_an_export_that_cannot_patch_the_kept_file_says_why(studio, tmp_path):
    serif = font(tmp_path)
    with importing(studio, docx_carrying(text_to_docx(text(title=SERIF)), SERIF, serif), "Letter.docx") as ws:
        moved(ws, studio)
        answer = request(ws, "export_office", {"format": "docx"})
        assert answer["ok"], answer
        assert "patched" not in answer["result"]
        assert [loss["kind"] for loss in answer["result"]["losses"]] == ["not-patched"]


def test_undoing_the_move_lets_the_document_carry_its_font_again(studio, tmp_path):
    serif = font(tmp_path)
    with importing(studio, odf_carrying(text_to_odt(text(title=SERIF)), SERIF, [serif]), "Letter.odt") as ws:
        moved(ws, studio)
        assert request(ws, "undo", {})["ok"]
        assert row(ws, SERIF)["status"] == "kept"
        assert row(ws, SERIF)["stays_on_server"] is True
        fonts, _ = downloaded(ws, tmp_path)
        assert fonts == {}, "a font this server has as This server still stays: what is on it decides"


def test_a_download_reads_the_kept_original_off_the_event_loop(studio, tmp_path, monkeypatch):
    """PERF-25: whether the kept original may leave with a download is read from the original, which the store
    decrypts from the document file for as long as the file is large: beside the event loop, as an export does
    (PERF-17, D2022)."""
    on_the_loop: list[bool] = []
    reading = SealedDocuments.original

    def watched(self, doc_id):
        try:
            asyncio.get_running_loop()
            on_the_loop.append(True)
        except RuntimeError:
            on_the_loop.append(False)
        return reading(self, doc_id)

    data = docx_carrying(text_to_docx(text(title=SERIF)), SERIF, font(tmp_path))
    with importing(studio, data, "Letter.docx") as ws:
        monkeypatch.setattr(SealedDocuments, "original", watched)
        _, original = downloaded(ws, tmp_path)
    assert original == data
    assert on_the_loop and not any(on_the_loop), on_the_loop


def test_a_kept_original_that_cannot_be_read_when_the_download_is_made_stays(monkeypatch):
    """PERF-25: the original is read later than the request; a document let go in between gives none, and an original
    nobody could look at for fonts that stay here does not leave."""
    from types import SimpleNamespace  # noqa: PLC0415

    from claudia_server import imported as imported_module  # noqa: PLC0415

    monkeypatch.setattr(imported_module, "import_of", lambda log, branch: SimpleNamespace(kept=True, fmt="docx"))
    fonts = SimpleNamespace(staying_here=lambda: frozenset())
    ctx = SimpleNamespace(
        document=SimpleNamespace(log=None, branch=None), document_fonts=lambda: fonts, original=lambda: None
    )
    assert imported_module.original_may_go_later(ctx)() is False
