"""The fonts of a document and whether it is shown with the files it was written with (E3.13 slices g and i; D1042,
D1043). Called the way a window calls them: the document's own connection, with the server's catalogue and the fonts
the document keeps beside it, wired as the hub wires them."""

import hashlib
import json

import pytest
from test_server_composes import ANN, BEN, VERA

from claudia_composes import TextModel
from claudia_computes import WorkbookModel
from claudia_core import Document, MemoryStore
from claudia_creates import SlideModel
from claudia_fonts import COLLECTION_FILE, Catalogue
from claudia_fonts.testing import make_font
from claudia_server.apps.composes.methods import composes_methods
from claudia_server.apps.computes.methods import computes_methods
from claudia_server.apps.creates.methods import creates_methods
from claudia_server.document_fonts import DocumentFonts
from claudia_server.protocol import Context, Limits


def shelf(folder, *fonts, version="1.0"):
    """A collection of fonts as the server reads it: ``fonts`` are (family, style, weight)."""
    folder.mkdir(parents=True, exist_ok=True)
    record = {"format": 1, "name": folder.name, "licence": "OFL-1.1", "redistributable": True}
    (folder / COLLECTION_FILE).write_text(json.dumps(record))
    for family, style, weight in fonts:
        make_font(folder / f"{family.replace(' ', '')}-{style}.ttf", family, style, weight=weight, version=version)
    return folder


class Server:
    """What a server has: its catalogue, which an administrator may change, and the fonts each document keeps."""

    def __init__(self, tmp_path):
        self.tmp_path = tmp_path
        self.catalogue = Catalogue.from_folders(
            [shelf(tmp_path / "shipped", ("Fraunces", "Regular", 400), ("Fraunces", "Bold", 700))]
        )
        self.kept: dict[str, bytes] = {}

    def replace_fonts(self, *fonts, version):
        self.catalogue = Catalogue.from_folders([shelf(self.tmp_path / f"v{version}", *fonts, version=version)])

    def open(self, model):
        doc = Document(model, store=MemoryStore())
        fonts = DocumentFonts(lambda: self.catalogue, lambda: self.kept)
        fonts.attach(doc)
        return doc, fonts


@pytest.fixture
def server(tmp_path):
    return Server(tmp_path)


def call(doc, fonts, name, params=None, account=ANN, methods=composes_methods):
    ctx = Context(doc, account, Limits(), document_fonts=lambda: fonts)
    return methods.dispatch(ctx, name, params)


def row(doc, fonts, family, account=ANN, methods=composes_methods):
    answer = call(doc, fonts, "fonts_in_document", account=account, methods=methods)
    assert answer["checked"] is True
    return next(r for r in answer["fonts"] if r["family"] == family)


def use(doc, fonts, family, style="body", methods=composes_methods):
    return call(doc, fonts, "change_style", {"style": style, "set": {"font-family": family}}, methods=methods)


@pytest.mark.must_not_break("E3.13")
def test_the_step_that_first_asks_for_a_font_pins_the_files_it_is_shown_with_in_one_history_line(server):
    """The key risk of pins: a document that cannot say which files it was written with cannot say when it is shown
    with others. The step that asks for the font records them, in the same history line."""
    doc, fonts = server.open(TextModel())
    use(doc, fonts, "Fraunces")
    fraunces = row(doc, fonts, "Fraunces")
    assert fraunces["status"] == "as-written"
    assert sorted(f["style"] for f in fraunces["written_with"]) == ["Bold", "Regular"]
    log = call(doc, fonts, "log")
    assert len(log) == 1 and log[0]["label"] == "Change style"


def test_undoing_the_step_takes_its_pins_away(server):
    doc, fonts = server.open(TextModel())
    use(doc, fonts, "Fraunces")
    call(doc, fonts, "undo")
    assert "Fraunces" not in doc.model.font_pins


def test_a_newer_file_of_a_pinned_family_on_the_server_is_another_version(server):
    doc, fonts = server.open(TextModel())
    use(doc, fonts, "Fraunces")
    server.replace_fonts(("Fraunces", "Regular", 400), ("Fraunces", "Bold", 700), version="2.0")
    fraunces = row(doc, fonts, "Fraunces")
    assert fraunces["status"] == "other-version"
    here = {f["sha256"] for f in fraunces["here"]}
    assert here and here.isdisjoint(f["sha256"] for f in fraunces["written_with"])


def test_a_font_the_server_lacks_is_missing_or_shown_in_a_stand_in_of_its_widths(server):
    server.replace_fonts(("Carlito", "Regular", 400), version="1.0")
    doc, fonts = server.open(TextModel())
    use(doc, fonts, "Calibri")
    use(doc, fonts, "Segoe UI", style="title")
    calibri = row(doc, fonts, "Calibri")
    assert (calibri["status"], calibri["stand_in"]) == ("stand-in", "Carlito")
    assert row(doc, fonts, "Segoe UI")["status"] == "missing"
    assert "Calibri" not in doc.model.font_pins, "nothing is pinned for a font that has no file here"


def test_a_font_that_arrives_later_is_pinned_by_the_next_step(server):
    doc, fonts = server.open(TextModel())
    use(doc, fonts, "Segoe UI")
    server.replace_fonts(("Segoe UI", "Regular", 400), version="1.0")
    call(doc, fonts, "change_style", {"style": "body", "set": {"color": "@accent"}})
    assert row(doc, fonts, "Segoe UI")["status"] == "as-written"
    assert "Segoe UI" in doc.model.font_pins
    assert len(call(doc, fonts, "log")) == 2


def test_a_font_the_document_keeps_is_pinned_as_kept_and_a_newer_server_file_does_not_change_that(server, tmp_path):
    kept = make_font(tmp_path / "SourceSerif4-Regular.ttf", "Source Serif 4", "Regular").read_bytes()
    server.kept = {hashlib.sha256(kept).hexdigest(): kept}
    doc, fonts = server.open(TextModel())
    use(doc, fonts, "Source Serif 4")
    assert row(doc, fonts, "Source Serif 4")["status"] == "kept"
    server.replace_fonts(("Source Serif 4", "Regular", 400), version="9.0")
    assert row(doc, fonts, "Source Serif 4")["status"] == "kept"


def test_a_kept_font_the_document_no_longer_holds_is_no_longer_kept(server, tmp_path):
    kept = make_font(tmp_path / "SourceSerif4-Regular.ttf", "Source Serif 4", "Regular").read_bytes()
    server.kept = {hashlib.sha256(kept).hexdigest(): kept}
    doc, fonts = server.open(TextModel())
    use(doc, fonts, "Source Serif 4")
    server.kept = {}  # a downloaded copy that left it out
    assert row(doc, fonts, "Source Serif 4")["status"] == "missing"


def test_every_role_may_see_the_fonts(server):
    doc, fonts = server.open(TextModel())
    use(doc, fonts, "Fraunces")
    for person in (ANN, BEN, VERA):
        assert row(doc, fonts, "Fraunces", account=person)["status"] == "as-written"


@pytest.mark.parametrize(
    ("model", "methods"),
    [(WorkbookModel, computes_methods), (SlideModel, creates_methods)],
)
def test_the_other_apps_pin_their_fonts_too(server, model, methods):
    doc, fonts = server.open(model())
    style = doc.model.styles.ids()[0]
    use(doc, fonts, "Fraunces", style=style, methods=methods)
    assert row(doc, fonts, "Fraunces", methods=methods)["status"] == "as-written"
    assert "Fraunces" in doc.model.font_pins


def test_pins_are_part_of_the_state_and_come_back_with_it(server):
    doc, fonts = server.open(TextModel())
    use(doc, fonts, "Fraunces")
    again = TextModel.restore(json.loads(json.dumps(doc.model.serialize())))
    assert again.font_pins.get("Fraunces") == doc.model.font_pins.get("Fraunces")


def test_a_server_that_cannot_say_what_it_has_checks_nothing(server):
    doc = Document(TextModel(), store=MemoryStore())
    ctx = Context(doc, ANN, Limits())
    assert composes_methods.dispatch(ctx, "fonts_in_document", {})["checked"] is False


def test_a_server_that_stops_saying_what_it_has_while_it_answers_lists_the_fonts_as_missing(server):
    """The catalogue may go away between two looks (an administrator's change, a reload that fails): a missing font is
    then drawn in nothing the server could name, and the answer still comes."""
    doc, fonts = server.open(TextModel())
    use(doc, fonts, "Segoe UI")
    answers = iter([server.catalogue])
    gone = DocumentFonts(lambda: next(answers, None), lambda: server.kept)
    segoe = row(doc, gone, "Segoe UI")
    assert (segoe["status"], segoe["stand_in"]) == ("missing", None)
