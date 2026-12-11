"""Add font… and Add to server… (E3.13 slice k; D1056–D1059), called the way a window calls them: the document's own
connection, with the server's fonts, the fonts the document keeps and the administrators' sign-ins beside it, wired as
the hub wires them. ``specs/fonts/fonts-add-and-move.feature`` and ``fonts-kept-in-the-document.feature``."""

import base64
import hashlib
import json

import pytest
from test_server_composes import ANN, BEN, VERA

from claudia_composes import TextModel
from claudia_core import Document, MemoryStore
from claudia_fonts import COLLECTION_FILE
from claudia_fonts.testing import make_font
from claudia_server.admin_fonts import ServerFonts
from claudia_server.admin_sessions import AdminSessions
from claudia_server.apps.composes.methods import composes_methods
from claudia_server.document_fonts import DocumentFonts
from claudia_server.fonts import FontService
from claudia_server.protocol import Context, Limits, RequestError

SEGOE = "Segoe UI"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def font(tmp_path, family=SEGOE, style="Regular", **options) -> bytes:
    name = f"{family.replace(' ', '')}-{style}-{len(list(tmp_path.iterdir()))}.ttf"
    return make_font(tmp_path / name, family, style, **options).read_bytes()


class Studio:
    """ "Studio server": the fonts it ships, the folder its settings add to, an administrator's sign-in, and the fonts
    one document keeps."""

    def __init__(self, tmp_path):
        shipped = tmp_path / "shipped"
        shipped.mkdir()
        (shipped / COLLECTION_FILE).write_text(
            json.dumps({"format": 1, "name": "shipped", "licence": "OFL-1.1", "redistributable": True})
        )
        make_font(shipped / "Fraunces-Regular.ttf", "Fraunces")
        self.service = FontService.from_folders(
            [], tmp_path / "webfonts", shipped=[shipped], added_root=tmp_path / "added"
        )
        self.sessions = AdminSessions()
        self.admin_token = self.sessions.issue("root")
        self.name: str | None = "Studio server"
        self.kept: dict[str, bytes] = {}
        self.files = tmp_path / "files"
        self.files.mkdir()

    def keep(self, files: list[bytes]) -> None:
        self.kept.update({digest(data): data for data in files})

    def open(self):
        doc = Document(TextModel(), store=MemoryStore())
        fonts = DocumentFonts(lambda: self.service.catalogue, lambda: self.kept, self.keep)
        fonts.attach(doc)
        return doc, fonts

    def font(self, family=SEGOE, style="Regular", **options) -> bytes:
        return font(self.files, family, style, **options)


@pytest.fixture
def studio(tmp_path):
    return Studio(tmp_path)


def call(studio, doc, fonts, name, params=None, account=BEN):
    ctx = Context(
        doc,
        account,
        Limits(),
        document_fonts=lambda: fonts,
        server_fonts=lambda: ServerFonts(studio.sessions, studio.service, lambda: studio.name),
    )
    return composes_methods.dispatch(ctx, name, params)


def refused(studio, doc, fonts, name, params, account=BEN) -> str:
    with pytest.raises(RequestError) as caught:
        call(studio, doc, fonts, name, params, account)
    return caught.value.code


def row(studio, doc, fonts, family=SEGOE) -> dict:
    answer = call(studio, doc, fonts, "fonts_in_document")
    return next(r for r in answer["fonts"] if r["family"] == family)


def asking_for_segoe(studio):
    """The Background: "Studio server" has no Segoe UI, and the document "report" asks for it."""
    doc, fonts = studio.open()
    call(studio, doc, fonts, "change_style", {"style": "body", "set": {"font-family": SEGOE}}, ANN)
    assert row(studio, doc, fonts)["status"] == "missing"
    return doc, fonts


def check(studio, doc, fonts, data, name="SegoeUI.ttf", family=SEGOE, account=BEN) -> dict:
    params = {"family": family, "name": name, "data": base64.b64encode(data).decode("ascii")}
    return call(studio, doc, fonts, "check_font_file", params, account)


def history(studio, doc, fonts) -> list[dict]:
    return call(studio, doc, fonts, "log")


# -- Add font…: the check --------------------------------------------------------------------------------------------
def test_add_font_checks_each_file_and_changes_nothing(studio):
    doc, fonts = asking_for_segoe(studio)
    regular, bold = studio.font(), studio.font(style="Bold", weight=700)
    before = len(history(studio, doc, fonts))
    lines = [check(studio, doc, fonts, regular), check(studio, doc, fonts, bold, "SegoeUI-Bold.ttf")]
    assert [(line["family"], line["style"], line["size"], line["problem"]) for line in lines] == [
        (SEGOE, "Regular", len(regular), None),
        (SEGOE, "Bold", len(bold), None),
    ]
    assert lines[0]["name"] == "SegoeUI.ttf" and lines[0]["sha256"] == digest(regular)
    assert lines[0]["outlines"] == "truetype"
    assert "embedding" not in lines[0]  # no client reads it (CODE-143)
    assert len(history(studio, doc, fonts)) == before
    assert studio.kept == {} and row(studio, doc, fonts)["status"] == "missing"


@pytest.mark.parametrize(
    ("make", "said"),
    [
        (lambda s: s.font(style="Light", fs_type=0x0002), "forbids-embedding"),
        (lambda s: s.font(style="Light", fs_type=0x0004), "preview-and-print"),
        (lambda s: s.font("Arial"), "other-family"),
        (lambda s: b"not a font at all", "unreadable"),
    ],
)
def test_a_file_that_cannot_be_added_says_why(studio, make, said):
    doc, fonts = asking_for_segoe(studio)
    line = check(studio, doc, fonts, make(studio))
    assert line["problem"] == said


def test_a_file_of_another_family_names_its_family(studio):
    doc, fonts = asking_for_segoe(studio)
    line = check(studio, doc, fonts, studio.font("Arial"), "Arial.ttf")
    assert (line["family"], line["problem"]) == ("Arial", "other-family")


def test_a_file_that_would_fill_the_document_says_so_and_that_it_may_still_go_to_the_server(studio, monkeypatch):
    monkeypatch.setattr("claudia_server.document_fonts.keeping.MAX_KEPT_FONTS_BYTES", 100)
    doc, fonts = asking_for_segoe(studio)
    line = check(studio, doc, fonts, studio.font())
    assert (line["problem"], line["may_go_to"]) == ("document-full", ["server"])


def test_the_check_says_the_weights_a_variable_font_covers(studio):
    """So that Add font… can say which of a family's styles were not chosen: one variable file may cover Bold too."""
    doc, fonts = asking_for_segoe(studio)
    assert check(studio, doc, fonts, studio.font())["axes"] == []
    variable = check(studio, doc, fonts, studio.font(style="Variable", axes=(("wght", 100, 400, 900),)))
    assert variable["axes"] == [{"tag": "wght", "min": 100, "default": 400, "max": 900}]


def test_the_check_says_where_each_file_may_go(studio):
    """The dialog sends what the server says may go where; it keeps no rule of its own (D1057)."""
    doc, fonts = asking_for_segoe(studio)
    assert check(studio, doc, fonts, studio.font())["may_go_to"] == ["document", "server"]
    assert check(studio, doc, fonts, studio.font("Arial"), "Arial.ttf")["may_go_to"] == []
    assert check(studio, doc, fonts, studio.font(style="Light", fs_type=0x0004))["may_go_to"] == []


def test_a_viewer_cannot_check_or_add_a_font(studio):
    doc, fonts = asking_for_segoe(studio)
    data = base64.b64encode(studio.font()).decode("ascii")
    assert refused(studio, doc, fonts, "check_font_file", {"family": SEGOE, "name": "a.ttf", "data": data}, VERA) == (
        "forbidden"
    )
    assert refused(studio, doc, fonts, "add_font", {"family": SEGOE, "files": []}, VERA) == "forbidden"


# -- Add font… ▸ Only to this document ---------------------------------------------------------------------------------
def test_a_font_added_only_to_this_document_is_kept_as_one_step_that_can_be_undone(studio):
    doc, fonts = asking_for_segoe(studio)
    regular, bold = studio.font(), studio.font(style="Bold", weight=700)
    hashes = [check(studio, doc, fonts, data)["sha256"] for data in (regular, bold)]
    call(studio, doc, fonts, "add_font", {"family": SEGOE, "files": hashes})
    segoe = row(studio, doc, fonts)
    assert segoe["status"] == "kept"
    assert sorted(f["style"] for f in segoe["written_with"]) == ["Bold", "Regular"]
    assert set(studio.kept) == set(hashes)
    last = history(studio, doc, fonts)[-1]
    assert (last["author"], last["summary"]) == ("ben", "Segoe UI: kept in this document")
    call(studio, doc, fonts, "undo")
    assert row(studio, doc, fonts)["status"] == "missing", "undone, the document no longer keeps it"
    call(studio, doc, fonts, "change_style", {"style": "body", "set": {"color": "@accent"}}, ANN)
    assert row(studio, doc, fonts)["status"] == "missing", "and no later step keeps it by itself"
    call(studio, doc, fonts, "redo")
    assert row(studio, doc, fonts)["status"] == "kept"


def test_nothing_is_added_when_one_of_the_files_may_not_be_kept(studio):
    doc, fonts = asking_for_segoe(studio)
    good = check(studio, doc, fonts, studio.font())["sha256"]
    light = check(studio, doc, fonts, studio.font(style="Light", fs_type=0x0004))["sha256"]
    assert refused(studio, doc, fonts, "add_font", {"family": SEGOE, "files": [good, light]}) == "command_error"
    assert studio.kept == {} and row(studio, doc, fonts)["status"] == "missing"


def test_a_file_that_was_not_checked_cannot_be_added(studio):
    doc, fonts = asking_for_segoe(studio)
    assert refused(studio, doc, fonts, "add_font", {"family": SEGOE, "files": [digest(studio.font())]}) == (
        "command_error"
    )


def test_a_file_checked_for_another_family_cannot_be_added_to_this_one(studio):
    doc, fonts = asking_for_segoe(studio)
    call(studio, doc, fonts, "change_style", {"style": "title", "set": {"font-family": "Arial"}}, ANN)
    arial = check(studio, doc, fonts, studio.font("Arial"), "Arial.ttf", family="Arial")["sha256"]
    assert refused(studio, doc, fonts, "add_font", {"family": SEGOE, "files": [arial]}) == "command_error"


def test_add_font_is_only_for_a_font_that_is_not_here(studio):
    doc, fonts = asking_for_segoe(studio)
    call(studio, doc, fonts, "change_style", {"style": "title", "set": {"font-family": "Fraunces"}}, ANN)
    fraunces = check(studio, doc, fonts, studio.font("Fraunces"), family="Fraunces")["sha256"]
    assert refused(studio, doc, fonts, "add_font", {"family": "Fraunces", "files": [fraunces]}) == "command_error"


def test_a_font_with_cff_outlines_may_be_kept_and_its_line_says_print_uses_a_stand_in(studio):
    """Owner, 2026-11-30 (D1056's notes): an .otf with CFF outlines is accepted; the screen draws it, print cannot lay
    it out yet (``screen_only``)."""
    doc, fonts = asking_for_segoe(studio)
    black = studio.font(style="Black", weight=900, cff=True)
    line = check(studio, doc, fonts, black, "SegoeUI-Black.otf")
    assert (line["outlines"], line["problem"], line["may_go_to"]) == ("cff", None, ["document", "server"])
    call(studio, doc, fonts, "add_font", {"family": SEGOE, "files": [line["sha256"]]})
    assert (row(studio, doc, fonts)["status"], row(studio, doc, fonts)["screen_only"]) == ("kept", True)
    assert row(studio, doc, fonts, "Fraunces")["screen_only"] is False


def test_a_family_with_a_truetype_file_beside_its_cff_ones_is_printed_with_it(studio):
    doc, fonts = asking_for_segoe(studio)
    files = [studio.font(), studio.font(style="Black", weight=900, cff=True)]
    hashes = [check(studio, doc, fonts, data)["sha256"] for data in files]
    call(studio, doc, fonts, "add_font", {"family": SEGOE, "files": hashes})
    assert row(studio, doc, fonts)["screen_only"] is False


def test_a_missing_font_is_not_screen_only(studio):
    doc, fonts = asking_for_segoe(studio)
    assert row(studio, doc, fonts)["screen_only"] is False


# -- Add font… ▸ Add to Studio server ----------------------------------------------------------------------------------
def to_server(studio, doc, fonts, family=SEGOE, files=None, token=None, account=BEN) -> dict:
    params = {"family": family, "admin": studio.admin_token if token is None else token}
    params["licence"] = "Added for the document report; licence not stated"
    if files is not None:
        params["files"] = files
    return call(studio, doc, fonts, "add_font_to_server", params, account)


def test_with_a_sign_in_the_font_goes_to_the_server_and_the_document_pins_it(studio):
    doc, fonts = asking_for_segoe(studio)
    regular = studio.font()
    to_server(studio, doc, fonts, files=[check(studio, doc, fonts, regular)["sha256"]])
    segoe = row(studio, doc, fonts)
    assert segoe["status"] == "as-written"
    assert [f["sha256"] for f in segoe["written_with"]] == [digest(regular)]
    added = studio.service.catalogue.fonts_of(SEGOE)
    assert [f.sha256 for f in added] == [digest(regular)]
    assert not added[0].redistributable, "only this server's people receive it"
    assert studio.kept == {}, "the document does not keep it"
    last = history(studio, doc, fonts)[-1]
    assert (last["author"], last["summary"]) == ("ben", "Segoe UI was added to Studio server")
    assert "root" not in json.dumps(last), "the history names the person, never the administrator account"


def test_a_server_without_a_name_of_its_own_is_this_server_in_the_history(studio):
    """Owner, 2026-11-30 (D1060): never a name made from an account ("root's server", D151)."""
    studio.name = None
    doc, fonts = asking_for_segoe(studio)
    to_server(studio, doc, fonts, files=[check(studio, doc, fonts, studio.font())["sha256"]])
    assert history(studio, doc, fonts)[-1]["summary"] == "Segoe UI was added to this server"


def test_the_history_names_the_server_by_its_own_name_not_by_what_a_page_sends(studio):
    doc, fonts = asking_for_segoe(studio)
    held = check(studio, doc, fonts, studio.font())["sha256"]
    params = {"family": SEGOE, "admin": studio.admin_token, "licence": "", "files": [held], "server": "root's server"}
    with pytest.raises(RequestError) as caught:
        call(studio, doc, fonts, "add_font_to_server", params)
    assert caught.value.code == "bad_request"


@pytest.mark.parametrize("token", ["", "admin", "not-a-token"])
def test_without_a_valid_sign_in_the_server_refuses_and_adds_nothing(studio, token):
    """Whatever the page sends: the name of a person in the document is no administrator (D151)."""
    doc, fonts = asking_for_segoe(studio)
    held = check(studio, doc, fonts, studio.font())["sha256"]
    assert refused_to_server(studio, doc, fonts, files=[held], token=token) == "unauthorized"
    assert studio.service.catalogue.fonts_of(SEGOE) == ()
    assert row(studio, doc, fonts)["status"] == "missing"


def refused_to_server(studio, doc, fonts, **options) -> str:
    with pytest.raises(RequestError) as caught:
        to_server(studio, doc, fonts, **options)
    return caught.value.code


def test_a_sign_in_that_ended_is_refused(studio):
    doc, fonts = asking_for_segoe(studio)
    held = check(studio, doc, fonts, studio.font())["sha256"]
    studio.sessions.revoke(studio.admin_token)
    assert refused_to_server(studio, doc, fonts, files=[held]) == "unauthorized"


def test_a_viewer_cannot_add_to_the_server_even_with_a_sign_in(studio):
    doc, fonts = asking_for_segoe(studio)
    held = check(studio, doc, fonts, studio.font())["sha256"]
    assert refused_to_server(studio, doc, fonts, files=[held], account=VERA) == "forbidden"


def test_a_server_without_its_settings_takes_no_fonts_from_a_document(studio):
    doc, fonts = asking_for_segoe(studio)
    ctx = Context(doc, BEN, Limits(), document_fonts=lambda: fonts)
    params = {"family": SEGOE, "admin": studio.admin_token, "licence": "x", "files": []}
    with pytest.raises(RequestError) as caught:
        composes_methods.dispatch(ctx, "add_font_to_server", params)
    assert caught.value.code == "command_error"


# -- Add to server… on a kept font ---------------------------------------------------------------------------------
def kept_segoe(studio):
    doc, fonts = asking_for_segoe(studio)
    regular = studio.font()
    call(studio, doc, fonts, "add_font", {"family": SEGOE, "files": [check(studio, doc, fonts, regular)["sha256"]]})
    return doc, fonts, regular


def test_a_kept_font_moves_to_the_server_as_this_server_with_its_note(studio):
    doc, fonts, regular = kept_segoe(studio)
    to_server(studio, doc, fonts)
    segoe = row(studio, doc, fonts)
    assert segoe["status"] == "as-written" and segoe["stays_on_server"] is True
    (collection,) = [c for c in studio.service.catalogue.collections if c.record.name == SEGOE]
    assert collection.record.licence == "Added for the document report; licence not stated"
    assert collection.record.redistributable is False and collection.record.added_by == "root"
    assert [f.sha256 for f in studio.service.catalogue.fonts_of(SEGOE)] == [digest(regular)]
    assert history(studio, doc, fonts)[-1]["summary"] == "Segoe UI was added to Studio server"
    call(studio, doc, fonts, "undo")
    assert row(studio, doc, fonts)["status"] == "kept", "undone, the document keeps it again; the server keeps its copy"


def test_moving_needs_the_sign_in_too(studio):
    doc, fonts, _ = kept_segoe(studio)
    assert refused_to_server(studio, doc, fonts, token="nobody") == "unauthorized"
    assert row(studio, doc, fonts)["status"] == "kept"


def test_only_a_kept_font_can_be_moved(studio):
    doc, fonts = asking_for_segoe(studio)
    assert refused_to_server(studio, doc, fonts) == "command_error"
    assert refused_to_server(studio, doc, fonts, family="Fraunces") == "command_error"


def test_the_row_of_a_font_an_import_carried_names_the_file(studio):
    """What the note of a moved font says: "Embedded in report.docx" (the dialog writes it from ``came_with``)."""
    doc, fonts, _ = kept_segoe(studio)
    assert row(studio, doc, fonts)["came_with"] is None, "a person added it"


# -- A font that comes with Windows or Office (D1806, CODE-148) ------------------------------------------------------
CALIBRI = "Calibri"
#: Calibri's notices as Windows has them.
AS_WINDOWS_HAS_IT = {"vendor": "MS  ", "copyright": "© 2014 Microsoft Corporation. All Rights Reserved."}


def asking_for_calibri(studio):
    doc, fonts = studio.open()
    call(studio, doc, fonts, "change_style", {"style": "body", "set": {"font-family": CALIBRI}}, ANN)
    return doc, fonts


def test_a_font_that_comes_with_windows_may_be_kept_but_may_not_go_to_the_server(studio):
    doc, fonts = asking_for_calibri(studio)
    line = check(studio, doc, fonts, studio.font(CALIBRI, **AS_WINDOWS_HAS_IT), "calibri.ttf", CALIBRI)
    assert (line["problem"], line["may_go_to"], line["server_problem"]) == (None, ["document"], "comes-with-windows")
    other = check(studio, doc, fonts, studio.font(CALIBRI), "Calibri-Clone.ttf", CALIBRI)
    assert (other["may_go_to"], other["server_problem"]) == (["document", "server"], None)


@pytest.mark.must_not_break("E3.13")
def test_the_server_refuses_a_windows_font_from_add_font_whatever_the_page_sends(studio):
    doc, fonts = asking_for_calibri(studio)
    held = check(studio, doc, fonts, studio.font(CALIBRI, **AS_WINDOWS_HAS_IT), "calibri.ttf", CALIBRI)["sha256"]
    before = len(history(studio, doc, fonts))
    assert refused_to_server(studio, doc, fonts, family=CALIBRI, files=[held]) == "command_error"
    assert not studio.service.catalogue.fonts_of(CALIBRI)
    assert len(history(studio, doc, fonts)) == before


def test_a_kept_windows_font_says_it_cannot_go_to_the_server_and_the_server_refuses_to_move_it(studio):
    doc, fonts = asking_for_calibri(studio)
    held = check(studio, doc, fonts, studio.font(CALIBRI, **AS_WINDOWS_HAS_IT), "calibri.ttf", CALIBRI)["sha256"]
    call(studio, doc, fonts, "add_font", {"family": CALIBRI, "files": [held]})
    calibri = row(studio, doc, fonts, CALIBRI)
    assert (calibri["status"], calibri["server_problem"]) == ("kept", "comes-with-windows")
    assert refused_to_server(studio, doc, fonts, family=CALIBRI) == "command_error"
    assert not studio.service.catalogue.fonts_of(CALIBRI)
    assert row(studio, doc, fonts, CALIBRI)["status"] == "kept"
    assert row(studio, doc, fonts, "Fraunces")["server_problem"] is None


def test_a_kept_family_with_one_windows_file_is_not_moved_at_all(studio):
    """D1806: nothing is added, so the document keeps every file, the Windows one too (found in review)."""
    doc, fonts = asking_for_calibri(studio)
    windows = check(studio, doc, fonts, studio.font(CALIBRI, **AS_WINDOWS_HAS_IT), "calibri.ttf", CALIBRI)
    clone = check(studio, doc, fonts, studio.font(CALIBRI, "Bold", weight=700), "Calibri-Bold.ttf", CALIBRI)
    call(studio, doc, fonts, "add_font", {"family": CALIBRI, "files": [windows["sha256"], clone["sha256"]]})
    with pytest.raises(RequestError) as caught:
        to_server(studio, doc, fonts, family=CALIBRI)
    assert caught.value.code == "command_error"
    assert "comes with Windows or Office" in caught.value.message
    assert not studio.service.catalogue.fonts_of(CALIBRI)
    assert row(studio, doc, fonts, CALIBRI)["status"] == "kept"


def test_arial_as_windows_has_it_does_not_go_to_the_server_from_add_font(studio):
    monotype = {
        "vendor": "TMC ",
        "copyright": "© 2017 The Monotype Corporation. All Rights Reserved.",
        "trademark": "Arial is a trademark of The Monotype Corporation in the United States and/or other countries.",
    }
    doc, fonts = studio.open()
    call(studio, doc, fonts, "change_style", {"style": "body", "set": {"font-family": "Arial"}}, ANN)
    line = check(studio, doc, fonts, studio.font("Arial", **monotype), "arial.ttf", "Arial")
    assert (line["may_go_to"], line["server_problem"]) == (["document"], "comes-with-windows")
    assert refused_to_server(studio, doc, fonts, family="Arial", files=[line["sha256"]]) == "command_error"
    assert not studio.service.catalogue.fonts_of("Arial")


def test_a_server_starting_deletes_what_an_add_stopped_halfway_left(tmp_path):
    """CODE-154: an add or a Get writes into a hidden folder that becomes the collection in one move; a server stopped
    in between left the folder behind for good. The server deletes such folders when it starts, and nothing else."""
    added = tmp_path / "added"
    left = added / ".Lato-k3j9x2"
    left.mkdir(parents=True)
    make_font(left / "Lato-Regular.ttf", "Lato")
    kept = added / "Lora"
    kept.mkdir()
    (kept / COLLECTION_FILE).write_text(json.dumps({"format": 1, "name": "Lora", "licence": "OFL-1.1"}))
    make_font(kept / "Lora-Regular.ttf", "Lora")
    (added / ".keep").write_text("not a folder")
    FontService.from_folders([], tmp_path / "webfonts", added_root=added)
    assert sorted(p.name for p in added.iterdir()) == [".keep", "Lora"]
    assert (kept / "Lora-Regular.ttf").is_file()
