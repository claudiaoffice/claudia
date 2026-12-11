"""An imported file brings the fonts it carries, and an export gives them back (E3.13 slice j; D1048-D1050;
specs/fonts/fonts-imported-with-the-document.feature and the export scenarios of fonts-kept-in-the-document.feature).

Every file is generated here: a document asking for Arial and Source Serif 4 written by Claudia's own writers, with a
font file put in by hand the way LibreOffice (``Fonts/`` and ``svg:font-face-uri``) and Word (``word/fonts/*.odttf``,
obfuscated with the ``w:fontKey`` GUID, ECMA-376 Part 1 17.8.1) put one in."""

import base64
import hashlib
import io
import re
import zipfile
from contextlib import contextmanager

import pytest
from claudia_composes_io import docx_to_text, odt_to_text, text_to_docx, text_to_odt
from claudia_computes_io import workbook_to_ods
from claudia_creates_io import slides_to_odp
from starlette.testclient import TestClient
from test_server_fonts_in_document import shelf
from test_server_import import PASSWORD, hello, hosted, request, upload

from claudia_composes import TextModel
from claudia_computes import WorkbookModel
from claudia_core import MAX_KEPT_FONT_BYTES
from claudia_creates import SlideModel
from claudia_document_file import KdfParams, read_fonts, unlock
from claudia_fonts import Catalogue
from claudia_fonts.testing import make_font
from claudia_odf_io import odf_fonts, problems
from claudia_opc_io import docx_fonts
from claudia_server import Hub, MemoryProvider, ScryptDirectory, create_app, methods_for
from claudia_server.apps.composes.methods import composes_methods
from claudia_server.sealed import SealedDocuments
from claudia_server.suite import Module, Suite

SERIF = "Source Serif 4"
GUID = "{6C9A3F1E-2B4D-4E8A-9F70-1D2C3B4A5968}"


# -- files as other programs write them --------------------------------------------------------------------------------
def font(tmp_path, family=SERIF, *, fs_type=0, padding=0):
    path = make_font(tmp_path / f"{family.replace(' ', '')}-{fs_type}.ttf", family, fs_type=fs_type)
    return path.read_bytes() + b"\0" * padding


def entries(data):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


def zipped(parts):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in parts.items():  # ``mimetype`` stays first, as it came
            archive.writestr(name, data, zipfile.ZIP_STORED if name == "mimetype" else zipfile.ZIP_DEFLATED)
    return buffer.getvalue()


def odf_carrying(data, family, files):
    """An OpenDocument file as LibreOffice embeds fonts: a part in ``Fonts/``, listed in the manifest, which a font
    face in ``styles.xml`` refers to."""
    parts = entries(data)
    uris = "".join(
        f'<svg:font-face-uri xlink:href="Fonts/{family.replace(" ", "")}-{n}.ttf" xlink:type="simple">'
        '<svg:font-face-format svg:string="truetype"/></svg:font-face-uri>'
        for n in range(len(files))
    )
    face = (
        '<office:font-face-decls xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0" '
        'xmlns:xlink="http://www.w3.org/1999/xlink">'
        f'<style:font-face style:name="{family}" svg:font-family="\'{family}\'">'
        f"<svg:font-face-src>{uris}</svg:font-face-src></style:font-face></office:font-face-decls>"
    )
    parts["styles.xml"] = re.sub(
        rb"(<office:document-styles[^>]*>)", lambda m: m.group(1) + face.encode(), parts["styles.xml"], count=1
    )
    listed = "".join(
        f'<manifest:file-entry manifest:full-path="Fonts/{family.replace(" ", "")}-{n}.ttf" '
        'manifest:media-type="application/x-font-ttf"/>'
        for n in range(len(files))
    )
    parts["META-INF/manifest.xml"] = parts["META-INF/manifest.xml"].replace(
        b"</manifest:manifest>", listed.encode() + b"</manifest:manifest>"
    )
    for n, data_ in enumerate(files):
        parts[f"Fonts/{family.replace(' ', '')}-{n}.ttf"] = data_
    return zipped(parts)


def obfuscated(data, guid):
    """ECMA-376 Part 1, 17.8.1: the first 32 bytes XORed with the GUID's bytes, read from its last hex digits."""
    digits = guid.strip("{}").replace("-", "")
    key = [int(digits[i : i + 2], 16) for i in range(30, -1, -2)]
    return bytes(b ^ key[i % 16] for i, b in enumerate(data[:32])) + data[32:]


def docx_carrying(data, family, file, guid=GUID, *, subsetted=False):
    """A Word file as Word embeds a font: an obfuscated part related from the font table, with its key; with
    ``subsetted``, as Word marks a font it embedded only the letters of (``w:subsetted``)."""
    parts = entries(data)
    parts["word/fonts/font1.odttf"] = obfuscated(file, guid)
    parts["word/_rels/fontTable.xml.rels"] = (
        b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        b'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        b'<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/font" '
        b'Target="fonts/font1.odttf"/></Relationships>'
    )
    parts["word/fontTable.xml"] = parts["word/fontTable.xml"].replace(
        b"</w:fonts>",
        f'<w:font w:name="{family}"><w:embedRegular r:id="rId1" w:fontKey="{guid}"'
        f"{' w:subsetted="1"' if subsetted else ''}/></w:font></w:fonts>".encode(),
    )
    parts["[Content_Types].xml"] = parts["[Content_Types].xml"].replace(
        b"<Default ",
        b'<Default Extension="odttf" ContentType="application/vnd.openxmlformats-officedocument.obfuscatedFont"/>'
        b"<Default ",
        1,
    )
    return zipped(parts)


def text(**fonts):
    model = TextModel.empty()
    for style, family in fonts.items():
        model.styles.set_css(style, {"font-family": family})
    return model


def made(fmt, data_of_font, family=SERIF):
    """A text document asking for Arial and ``family``, as ``fmt``, carrying ``data_of_font`` for ``family``."""
    model = text(body="Arial", title=family)
    if fmt == "odt":
        return odf_carrying(text_to_odt(model), family, [data_of_font])
    return docx_carrying(text_to_docx(model), family, data_of_font)


# -- a server ----------------------------------------------------------------------------------------------------------
@pytest.fixture
def client(tmp_path):
    catalogue = Catalogue.from_folders(
        [shelf(tmp_path / "shipped", ("Inter", "Regular", 400), ("Carlito", "Regular", 400))]
    )
    modules = [
        Module(
            Hub(MemoryProvider(model), methods=methods_for(model), font_catalogue=lambda: catalogue),
            ScryptDirectory(cost=2**4),
        )
        for model in (TextModel, WorkbookModel, SlideModel)
    ]
    with TestClient(create_app(Suite(modules))) as client:
        yield client


@contextmanager
def imported(client, data, name, app="composes", doc="imported", **options):
    """Import ``data`` as a new document, in a window that stays in it."""
    token = upload(client, data, name=name).json()["upload"]
    with client.websocket_connect(f"/api/{app}/docs/{doc}/ws") as ws:
        ws.send_json(hello(create=True, upload=token, **options))
        welcome = ws.receive_json()
        assert welcome["ok"], welcome
        yield ws


def row(ws, family):
    answer = request(ws, "fonts_in_document", None)
    assert answer["ok"], answer
    return next(r for r in answer["result"]["fonts"] if r["family"] == family)


def kept(client, app="composes", doc="imported"):
    return client.app.state.suite.module(app).hub.kept_fonts(doc)


# -- import ------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("fmt", ["odt", "docx"])
def test_the_fonts_a_file_carries_are_kept_in_the_document(client, tmp_path, fmt):
    serif = font(tmp_path)
    with imported(client, made(fmt, serif), f"Letter.{fmt}") as ws:
        assert row(ws, SERIF)["status"] == "kept"
        assert set(kept(client)) == {hashlib.sha256(serif).hexdigest()}
        doc = hosted(client, "composes", "imported").document
        assert [e.command.kind for e in doc.log.path(doc.revision)] == ["core.Import"], "one history line"


def test_fonts_in_document_names_the_file_it_was_imported_from_and_what_the_document_keeps(client, tmp_path):
    """What Fonts… says above and below the list (fonts-3-fonts-in-this-document.svg): "imported from Letter.odt", a
    kept font this server does not have, and the size of what the document keeps."""
    serif = font(tmp_path)
    with imported(client, made("odt", serif), "Letter.odt") as ws:
        answer = request(ws, "fonts_in_document", None)["result"]
        assert answer["imported_from"] == "Letter.odt"
        line = next(r for r in answer["fonts"] if r["family"] == SERIF)
        assert (line["status"], line["on_server"], line["came_with"]) == ("kept", False, "Letter.odt")
        assert answer["keep_server"]["kept"] == len(serif)


@pytest.mark.parametrize(
    ("app", "fmt", "model", "write"),
    [("creates", "odp", SlideModel, slides_to_odp), ("computes", "ods", WorkbookModel, workbook_to_ods)],
)
def test_a_presentation_and_a_workbook_bring_their_fonts_too_and_give_them_back(
    client, tmp_path, app, fmt, model, write
):
    deck, serif = model.empty(), font(tmp_path)
    deck.styles.set_css(deck.styles.ids()[0], {"font-family": SERIF})
    with imported(client, odf_carrying(write(deck), SERIF, [serif]), f"Talk.{fmt}", app=app, keep_original=False) as ws:
        assert row(ws, SERIF)["status"] == "kept"
        data = exported(ws, fmt)
        assert [(f.family, f.data) for f in odf_fonts(data)] == [(SERIF, serif)] and problems(data) == []


@pytest.mark.parametrize(("fs_type", "problem"), [(0x0004, "preview-and-print"), (0x0002, "forbids-embedding")])
def test_a_font_whose_rules_do_not_let_a_document_people_edit_keep_it_is_missing_with_the_reason(
    client, tmp_path, fs_type, problem
):
    with imported(client, made("docx", font(tmp_path, fs_type=fs_type)), "Letter.docx") as ws:
        serif = row(ws, SERIF)
        assert (serif["status"], serif["problem"]) == ("missing", problem)
        assert kept(client) == {}


def test_a_font_word_carried_only_the_used_letters_of_is_not_kept_and_says_why(client, tmp_path):
    """The owner's decision of 2026-11-30: a subset has no shapes for letters typed later, so keeping it would show
    the document as written while new words fall back to another font."""
    data = docx_carrying(text_to_docx(text(body="Arial", title=SERIF)), SERIF, font(tmp_path), subsetted=True)
    with imported(client, data, "Letter.docx") as ws:
        serif = row(ws, SERIF)
        assert (serif["status"], serif["problem"]) == ("missing", "subsetted")
        assert kept(client) == {}


def test_a_font_the_server_already_has_is_not_kept_from_the_file(client, tmp_path):
    with imported(client, made("odt", font(tmp_path, "Inter"), family="Inter"), "Letter.odt") as ws:
        inter = row(ws, "Inter")
        assert (inter["status"], inter["problem"]) == ("as-written", None)
        assert kept(client) == {}


def test_a_file_with_a_damaged_font_still_opens_and_says_the_font_could_not_be_read(client):
    with imported(client, made("docx", b"\x00\x01\x00\x00 not really a font" * 4), "Letter.docx") as ws:
        serif = row(ws, SERIF)
        assert (serif["status"], serif["problem"]) == ("missing", "unreadable")


def test_an_oversized_font_is_kept_out_and_says_why(client, tmp_path):
    with imported(client, made("odt", font(tmp_path, padding=10 * 1024 * 1024)), "Letter.odt") as ws:
        serif = row(ws, SERIF)
        assert (serif["status"], serif["problem"]) == ("missing", "too-large")


def test_fonts_past_what_a_document_keeps_in_all_are_kept_out_and_say_why(client, tmp_path):
    """24 MB a document (D1044): three fonts of 7 MB fit, a fourth does not."""
    model = text(body="Arial", **{f"heading-{n}": f"Big {n}" for n in range(1, 5)})
    data = text_to_odt(model)
    for n in range(1, 5):
        data = odf_carrying(data, f"Big {n}", [font(tmp_path, f"Big {n}", padding=7 * 1024 * 1024)])
    with imported(client, data, "Letter.odt") as ws:
        found = {n: row(ws, f"Big {n}") for n in range(1, 5)}
        assert sorted(r["status"] for r in found.values()) == ["kept", "kept", "kept", "missing"]
        assert [r["problem"] for r in found.values() if r["status"] == "missing"] == ["document-full"]


def test_a_font_just_under_the_limit_of_a_file_is_kept(client, tmp_path):
    serif = font(tmp_path)
    with imported(client, made("odt", serif + b"\0" * (MAX_KEPT_FONT_BYTES - len(serif))), "Letter.odt") as ws:
        assert row(ws, SERIF)["status"] == "kept"


# -- export ------------------------------------------------------------------------------------------------------------
def exported(ws, fmt):
    answer = request(ws, "export_office", {"format": fmt})
    assert answer["ok"], answer
    return base64.b64decode(answer["result"]["data"])


@pytest.mark.parametrize("keep_original", [False, True])
@pytest.mark.parametrize("fmt", ["odt", "docx"])
def test_a_round_trip_keeps_the_fonts_and_the_original_names(client, tmp_path, fmt, keep_original):
    serif = font(tmp_path)
    with imported(client, made(fmt, serif), f"Letter.{fmt}", keep_original=keep_original) as ws:
        data = exported(ws, fmt)
        asked = {need.family for need in (odt_to_text if fmt == "odt" else docx_to_text)(data).requirements().fonts}
        assert {"Arial", SERIF} <= asked
        carried = (odf_fonts if fmt == "odt" else docx_fonts)(data)
        assert [(f.family, f.data) for f in carried] == [(SERIF, serif)]
        assert fmt == "docx" or problems(data) == [], "a sound OpenDocument package"


@pytest.mark.parametrize("fmt", ["odt", "docx"])
def test_an_export_embeds_a_kept_font_that_was_never_in_a_file_and_never_a_stand_in(client, tmp_path, fmt):
    """A font a person keeps (slice k) goes into the export too: here kept beside a new document by hand. Calibri is
    shown in Carlito on this server: the file names Calibri, and neither carries nor names Carlito."""
    serif = font(tmp_path)
    with client.websocket_connect("/api/composes/docs/fresh/ws") as ws:
        ws.send_json(hello(create=True))
        assert ws.receive_json()["ok"]
        client.app.state.suite.module("composes").hub.provider.keep_fonts("fresh", [serif])
        assert request(ws, "change_style", {"style": "title", "set": {"font-family": SERIF}})["ok"]
        assert request(ws, "change_style", {"style": "body", "set": {"font-family": "Calibri"}})["ok"]
        assert row(ws, "Calibri")["stand_in"] == "Carlito"
        data = exported(ws, fmt)
        carried = (odf_fonts if fmt == "odt" else docx_fonts)(data)
        assert [(f.family, f.data) for f in carried] == [(SERIF, serif)]
        written = b"".join(entries(data).values())
        assert b"Calibri" in written and b"Carlito" not in written


def test_a_font_no_style_asks_for_any_more_is_not_exported(client, tmp_path):
    with imported(client, made("odt", font(tmp_path)), "Letter.odt", keep_original=False) as ws:
        assert request(ws, "change_style", {"style": "title", "set": {"font-family": "Inter"}})["ok"]
        assert odf_fonts(exported(ws, "odt")) == ()


# -- the unencrypted Claudia export (D1270) ----------------------------------------------------------------------------
def test_a_claudia_export_carries_the_kept_fonts_and_importing_it_keeps_them_again(client, tmp_path):
    serif = font(tmp_path)
    with imported(client, made("odt", serif), "Letter.odt") as ws:
        answer = request(ws, "export_claudia", {})
        assert answer["ok"], answer
    with imported(
        client, base64.b64decode(answer["result"]["data"]), "Letter.claudia-export.zip", doc="again"
    ) as again:
        assert row(again, SERIF)["status"] == "kept"
        assert set(kept(client, doc="again")) == {hashlib.sha256(serif).hexdigest()}


def test_a_claudia_export_with_history_carries_the_fonts_of_its_checkpoints(client, tmp_path):
    serif = font(tmp_path)
    with imported(client, made("odt", serif), "Letter.odt") as ws:
        assert request(ws, "save_checkpoint", {"label": "Draft 1"})["ok"]
        assert request(ws, "change_style", {"style": "title", "set": {"font-family": "Inter"}})["ok"]
        without = request(ws, "export_claudia", {})["result"]["data"]
        with_history = request(ws, "export_claudia", {"include_history": True})["result"]["data"]
        font_parts = lambda data: [n for n in entries(base64.b64decode(data)) if n.startswith("fonts/")]  # noqa: E731
        assert font_parts(without) == []
        assert font_parts(with_history) == [f"fonts/{hashlib.sha256(serif).hexdigest()}"]


def test_a_sealed_document_keeps_the_fonts_of_its_file_in_its_own_file(tmp_path):
    """The store a server runs with: the fonts are sealed into the new document's file (D1044) as it is made."""
    store = SealedDocuments(tmp_path / "docs", TextModel, kdf=KdfParams(iterations=1, memory_kib=64, lanes=1))
    serif = font(tmp_path)
    nothing = Catalogue.from_folders([])
    with TestClient(create_app(Hub(store, methods=composes_methods, font_catalogue=lambda: nothing), store)) as sealed:
        with imported(sealed, made("docx", serif), "Letter.docx", app="composes") as ws:
            assert row(ws, SERIF)["status"] == "kept"
        path = next((tmp_path / "docs").rglob("imported.claudia"))
        assert read_fonts(path, unlock(path, "ann", PASSWORD).keys) == {hashlib.sha256(serif).hexdigest(): serif}
