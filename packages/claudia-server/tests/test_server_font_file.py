"""The files a document's fonts are drawn with, through the document's own connection (E3.13 slice h; D1041, D1045).

A window asks ``font_file`` for each file ``fonts_in_document`` says a family is shown with, and draws with it; the
print preview lays out with the same bytes. The server answers only for a file the document pins, or one it is shown
with here; everything else is ``not_found``, whoever asks."""

import base64
import hashlib

import pytest
from test_server_composes import ANN, VERA
from test_server_fonts_in_document import Server, call, row, shelf, use

from claudia_composes import TextModel
from claudia_computes import WorkbookModel
from claudia_creates import SlideModel
from claudia_fonts import Catalogue
from claudia_fonts.testing import make_font
from claudia_server.composes import composes_methods
from claudia_server.computes import computes_methods
from claudia_server.creates import creates_methods
from claudia_server.protocol import RequestError


@pytest.fixture
def server(tmp_path):
    return Server(tmp_path)


def font_file(doc, fonts, sha256, account=ANN, methods=composes_methods):
    return call(doc, fonts, "font_file", {"sha256": sha256}, account=account, methods=methods)


def file_bytes(folder, name):
    return (folder / name).read_bytes()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def refused(doc, fonts, sha256, account=ANN):
    with pytest.raises(RequestError) as error:
        font_file(doc, fonts, sha256, account=account)
    return error.value.code


def test_a_pinned_file_comes_whole_with_its_family_style_and_weight_to_a_viewer_too(server, tmp_path):
    doc, fonts = server.open(TextModel())
    use(doc, fonts, "Fraunces")
    bold = file_bytes(tmp_path / "shipped", "Fraunces-Bold.ttf")
    for person in (ANN, VERA):
        answer = font_file(doc, fonts, digest(bold), account=person)
        assert base64.b64decode(answer["data"]) == bold
        said = (answer["family"], answer["style"], answer["weight"], answer["italic"], answer["outlines"])
        assert said == ("Fraunces", "Bold", 700, False, "truetype")


def test_every_row_says_which_files_its_family_is_shown_with(server, tmp_path):
    server.replace_fonts(("Fraunces", "Regular", 400), ("Carlito", "Regular", 400), version="1.0")
    doc, fonts = server.open(TextModel())
    use(doc, fonts, "Fraunces")
    use(doc, fonts, "Calibri", style="title")
    use(doc, fonts, "Segoe UI", style="quote")
    fraunces = file_bytes(tmp_path / "v1.0", "Fraunces-Regular.ttf")
    carlito = file_bytes(tmp_path / "v1.0", "Carlito-Regular.ttf")
    assert [f["sha256"] for f in row(doc, fonts, "Fraunces")["shown_with"]] == [digest(fraunces)]
    assert [f["sha256"] for f in row(doc, fonts, "Calibri")["shown_with"]] == [digest(carlito)]
    assert row(doc, fonts, "Segoe UI")["shown_with"] == []


def test_a_stand_in_file_comes_for_the_family_it_stands_in_for(server, tmp_path):
    server.replace_fonts(("Carlito", "Regular", 400), version="1.0")
    doc, fonts = server.open(TextModel())
    use(doc, fonts, "Calibri")
    carlito = file_bytes(tmp_path / "v1.0", "Carlito-Regular.ttf")
    answer = font_file(doc, fonts, digest(carlito), account=VERA)
    assert base64.b64decode(answer["data"]) == carlito
    assert answer["family"] == "Carlito"


def test_a_kept_file_comes_from_the_document(server, tmp_path):
    kept = make_font(tmp_path / "SourceSerif4-Regular.ttf", "Source Serif 4", "Regular").read_bytes()
    server.kept = {digest(kept): kept}
    doc, fonts = server.open(TextModel())
    use(doc, fonts, "Source Serif 4")
    assert base64.b64decode(font_file(doc, fonts, digest(kept))["data"]) == kept


def test_a_file_this_server_keeps_for_its_own_people_reaches_them_through_the_document(server, tmp_path):
    folder = shelf(tmp_path / "house", ("House Serif", "Regular", 400))
    (folder / "collection.json").write_text(
        '{"format": 1, "name": "house", "licence": "Licensed to us", "redistributable": false}'
    )
    server.catalogue = Catalogue.from_folders([folder])
    doc, fonts = server.open(TextModel())
    use(doc, fonts, "House Serif")
    house = file_bytes(folder, "HouseSerif-Regular.ttf")
    answer = font_file(doc, fonts, digest(house), account=VERA)
    assert base64.b64decode(answer["data"]) == house
    assert answer["stays_on_server"] is True, "a page may draw with it, but never print it into a PDF (D1059)"


def test_a_file_that_may_go_anywhere_says_so(server, tmp_path):
    doc, fonts = server.open(TextModel())
    use(doc, fonts, "Fraunces")
    regular = file_bytes(tmp_path / "shipped", "Fraunces-Regular.ttf")
    assert font_file(doc, fonts, digest(regular))["stays_on_server"] is False


def test_a_newer_file_of_a_pinned_family_comes_as_the_file_it_is_shown_with(server, tmp_path):
    doc, fonts = server.open(TextModel())
    use(doc, fonts, "Fraunces")
    old = digest(file_bytes(tmp_path / "shipped", "Fraunces-Regular.ttf"))
    server.replace_fonts(("Fraunces", "Regular", 400), version="2.0")
    newer = file_bytes(tmp_path / "v2.0", "Fraunces-Regular.ttf")
    assert [f["sha256"] for f in row(doc, fonts, "Fraunces")["shown_with"]] == [digest(newer)]
    assert base64.b64decode(font_file(doc, fonts, digest(newer))["data"]) == newer
    assert refused(doc, fonts, old) == "not_found", "the pinned file is gone from the server"


def test_a_file_the_document_neither_pins_nor_is_shown_with_is_refused(server, tmp_path):
    server.replace_fonts(("Fraunces", "Regular", 400), ("Gelasio", "Regular", 400), version="1.0")
    doc, fonts = server.open(TextModel())
    use(doc, fonts, "Fraunces")
    gelasio = digest(file_bytes(tmp_path / "v1.0", "Gelasio-Regular.ttf"))
    assert refused(doc, fonts, gelasio) == "not_found"
    assert refused(doc, fonts, gelasio, account=VERA) == "not_found"
    assert refused(doc, fonts, "0" * 64) == "not_found"
    assert refused(doc, fonts, "../../etc/passwd") == "not_found"


def test_a_pin_the_styles_no_longer_ask_for_still_gives_its_file(server, tmp_path):
    """Going back in the history shows the document as it was: its pinned files must still come."""
    doc, fonts = server.open(TextModel())
    use(doc, fonts, "Fraunces")
    use(doc, fonts, "Georgia")
    regular = file_bytes(tmp_path / "shipped", "Fraunces-Regular.ttf")
    assert base64.b64decode(font_file(doc, fonts, digest(regular))["data"]) == regular


@pytest.mark.parametrize(
    ("model", "methods"),
    [(WorkbookModel, computes_methods), (SlideModel, creates_methods)],
)
def test_the_other_apps_give_their_files_too(server, tmp_path, model, methods):
    doc, fonts = server.open(model())
    use(doc, fonts, "Fraunces", style=doc.model.styles.ids()[0], methods=methods)
    regular = file_bytes(tmp_path / "shipped", "Fraunces-Regular.ttf")
    answer = font_file(doc, fonts, digest(regular), account=VERA, methods=methods)
    assert base64.b64decode(answer["data"]) == regular
