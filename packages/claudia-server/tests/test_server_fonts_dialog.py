"""Format ▸ Style ▸ Fonts…: which styles use each font, Replace…, Use this version and "Also keep the fonts this server
has" (E3.13 slice i; D1051–D1054). Called the way the dialog calls them: the document's own connection, with the
server's catalogue and the fonts the document keeps beside it."""

import hashlib

import pytest
from test_server_composes import ANN, BEN, VERA
from test_server_fonts_in_document import Server, call, row, shelf, use

from claudia_composes import TextModel
from claudia_computes import WorkbookModel
from claudia_core import CreateStyle, SetStyleHidden, StyleDef
from claudia_creates import SlideModel
from claudia_fonts import Catalogue
from claudia_server.apps.composes.methods import composes_methods
from claudia_server.apps.computes.methods import computes_methods
from claudia_server.apps.creates.methods import creates_methods
from claudia_server.document_fonts import DocumentFonts
from claudia_server.protocol import RequestError


class KeepingServer(Server):
    """A server whose documents keep the font files they are given, as the sealed store does."""

    def open(self, model):
        doc, _ = super().open(model)
        fonts = DocumentFonts(lambda: self.catalogue, lambda: self.kept, self._keep)
        fonts.attach(doc)
        return doc, fonts

    def _keep(self, files):
        self.kept.update({hashlib.sha256(data).hexdigest(): data for data in files})


@pytest.fixture
def server(tmp_path):
    server = KeepingServer(tmp_path)
    server.catalogue = Catalogue.from_folders(
        [
            shelf(tmp_path / "studio", ("Fraunces", "Regular", 400), ("Inter", "Regular", 400)),
            shelf(tmp_path / "metric", ("Carlito", "Regular", 400)),
        ]
    )
    return server


def style(doc, style_id, name, *, based_on="body", font=None, hidden=False):
    """A style of the document (the dialog only reads styles; making them is another dialog's)."""
    css = {"font-family": font} if font else {}
    doc.execute(CreateStyle(StyleDef(style_id, name, "", based_on, css)), author="ann")
    if hidden:
        doc.execute(SetStyleHidden(style_id, True), author="ann")


def used_by(doc, fonts, family, methods=composes_methods):
    return {use["name"]: use for use in row(doc, fonts, family, methods=methods)["used_by"]}


def refused(doc, fonts, name, params, account=ANN):
    with pytest.raises(RequestError) as caught:
        call(doc, fonts, name, params, account=account)
    return caught.value.code


def summaries(doc, fonts):
    return [entry["summary"] for entry in call(doc, fonts, "log")]


def report(server):
    """The background of the feature: Body text sets Inter, a Footer sets Segoe UI, a Table text sets Calibri."""
    doc, fonts = server.open(TextModel())
    style(doc, "footer", "Footer", font="'Segoe UI', Arial, sans-serif")
    style(doc, "table-text", "Table text", font="Calibri, sans-serif")
    return doc, fonts


# -- Used by -----------------------------------------------------------------------------------------------------------
def test_used_by_names_the_style_that_sets_a_font_and_those_that_only_inherit_it(server):
    doc, fonts = server.open(TextModel())
    style(doc, "list", "List")
    style(doc, "caption", "Caption", based_on="list")
    inter = used_by(doc, fonts, "Inter")
    assert inter["Body text"] == {"style": "body", "name": "Body text", "sets": True, "based_on": None}
    assert inter["List"] == {"style": "list", "name": "List", "sets": False, "based_on": "Body text"}
    assert inter["Caption"] == {"style": "caption", "name": "Caption", "sets": False, "based_on": "List"}
    assert "Title" not in inter, "the title sets Fraunces"


def test_a_hidden_style_and_one_nothing_has_count_too(server):
    doc, fonts = server.open(TextModel())
    style(doc, "spare", "Spare", font="Calibri", hidden=True)
    assert list(used_by(doc, fonts, "Calibri")) == ["Spare"]


@pytest.mark.parametrize(
    ("model", "methods", "body"),
    [(WorkbookModel, computes_methods, "body-text"), (SlideModel, creates_methods, "body-text")],
)
def test_in_a_workbook_and_a_presentation_the_paragraph_styles_of_cells_boxes_and_shapes_count(
    server, model, methods, body
):
    doc, fonts = server.open(model())
    style(doc, "total", "Total", based_on=body, font="'Segoe UI'")
    assert list(used_by(doc, fonts, "Segoe UI", methods=methods)) == ["Total"]


# -- a missing font says what it is drawn in --------------------------------------------------------------------------
def test_a_missing_font_names_the_font_of_its_list_it_is_drawn_in_and_a_stand_in_its_own(server):
    doc, fonts = report(server)
    segoe, calibri = row(doc, fonts, "Segoe UI"), row(doc, fonts, "Calibri")
    assert (segoe["status"], segoe["stand_in"]) == ("missing", "Inter"), "Arial is not here; sans-serif is Inter"
    assert (calibri["status"], calibri["stand_in"]) == ("stand-in", "Carlito")


# -- Replace… ----------------------------------------------------------------------------------------------------------
def test_replace_changes_the_style_that_sets_the_font_as_one_step_that_undo_takes_back(server):
    doc, fonts = report(server)
    call(doc, fonts, "replace_font", {"family": "Segoe UI", "by": "Inter"}, account=BEN)
    families = [r["family"] for r in call(doc, fonts, "fonts_in_document")["fonts"]]
    assert "Segoe UI" not in families
    assert used_by(doc, fonts, "Inter")["Footer"]["sets"] is True
    assert summaries(doc, fonts)[-1] == "Segoe UI replaced by Inter in 1 style"
    call(doc, fonts, "undo", account=BEN)
    assert row(doc, fonts, "Segoe UI")["status"] == "missing"


def test_replace_changes_only_the_first_family_of_the_list(server):
    doc, fonts = report(server)
    call(doc, fonts, "replace_font", {"family": "Segoe UI", "by": "Inter"})
    assert doc.model.styles.get("footer").css["font-family"] == "Inter, Arial, sans-serif"


def test_styles_based_on_a_replaced_style_follow_it_and_keep_their_own_definition(server):
    doc, fonts = server.open(TextModel())
    style(doc, "base", "Base", font="Calibri")
    style(doc, "list", "List", based_on="base")
    call(doc, fonts, "replace_font", {"family": "Calibri", "by": "Fraunces"})
    assert doc.model.styles.get("list").css == {}
    assert used_by(doc, fonts, "Fraunces")["List"]["sets"] is False
    assert summaries(doc, fonts)[-1] == "Calibri replaced by Fraunces in 1 style"


def test_every_style_that_sets_the_font_is_replaced_and_the_line_counts_them(server):
    doc, fonts = server.open(TextModel())
    style(doc, "a", "A", font="Calibri")
    style(doc, "b", "B", font="calibri, serif")
    call(doc, fonts, "replace_font", {"family": "Calibri", "by": "Source Serif 4"})
    assert summaries(doc, fonts)[-1] == "Calibri replaced by Source Serif 4 in 2 styles"
    assert doc.model.styles.get("b").css["font-family"] == "'Source Serif 4', serif"


def test_a_name_that_is_not_here_can_be_typed_and_is_then_missing(server):
    doc, fonts = report(server)
    call(doc, fonts, "replace_font", {"family": "Segoe UI", "by": "Segoe UI Variable"})
    assert row(doc, fonts, "Segoe UI Variable")["status"] == "missing"


def test_the_new_font_is_pinned_in_the_same_step(server):
    doc, fonts = report(server)
    call(doc, fonts, "replace_font", {"family": "Calibri", "by": "Fraunces"})
    assert "Fraunces" in doc.model.font_pins
    assert summaries(doc, fonts)[-1] == "Calibri replaced by Fraunces in 1 style"


def test_replace_is_refused_to_a_viewer_and_for_a_font_no_style_sets(server):
    doc, fonts = report(server)
    assert refused(doc, fonts, "replace_font", {"family": "Segoe UI", "by": "Inter"}, account=VERA) == "forbidden"
    assert refused(doc, fonts, "replace_font", {"family": "Comic Sans", "by": "Inter"}) == "command_error"
    assert refused(doc, fonts, "replace_font", {"family": "Segoe UI", "by": "Inter; color: red"}) == "command_error"


# -- Use this version --------------------------------------------------------------------------------------------------
def test_use_this_version_pins_the_files_here_as_a_step_of_its_own(server):
    doc, fonts = server.open(TextModel())
    use(doc, fonts, "Fraunces", style="title")
    server.replace_fonts(("Fraunces", "Regular", 400), ("Inter", "Regular", 400), version="2.0")
    assert row(doc, fonts, "Fraunces")["status"] == "other-version"
    call(doc, fonts, "use_this_version", {"family": "Fraunces"}, account=BEN)
    assert row(doc, fonts, "Fraunces")["status"] == "as-written"
    assert summaries(doc, fonts)[-1] == "Fraunces: the version on this server is used"
    call(doc, fonts, "undo", account=BEN)
    assert row(doc, fonts, "Fraunces")["status"] == "other-version"


def test_use_this_version_is_refused_to_a_viewer_and_for_a_font_that_is_not_another_version(server):
    doc, fonts = server.open(TextModel())
    assert refused(doc, fonts, "use_this_version", {"family": "Inter"}, account=VERA) == "forbidden"
    assert refused(doc, fonts, "use_this_version", {"family": "Inter"}) == "command_error"


# -- Also keep the fonts this server has -------------------------------------------------------------------------------
def test_the_checkbox_is_off_and_says_what_keeping_would_cost(server, tmp_path):
    doc, fonts = server.open(TextModel())
    answer = call(doc, fonts, "fonts_in_document")
    studio = tmp_path / "studio"
    cost = sum((studio / name).stat().st_size for name in ("Fraunces-Regular.ttf", "Inter-Regular.ttf"))
    assert answer["keep_server"] == {"on": False, "cost": cost, "kept": 0}


def test_turning_it_on_keeps_the_servers_files_of_the_fonts_asked_for_and_says_who(server):
    doc, fonts = server.open(TextModel())
    call(doc, fonts, "keep_server_fonts", {"on": True}, account=BEN)
    assert row(doc, fonts, "Fraunces")["status"] == "kept"
    assert row(doc, fonts, "Inter")["status"] == "kept"
    assert doc.model.font_pins.get("Inter").kept is True
    last = call(doc, fonts, "log")[-1]
    assert (last["author"], last["summary"]) == ("ben", "turned on: also keep the fonts this server has")
    kept = sum(len(data) for data in server.kept.values())
    assert call(doc, fonts, "fonts_in_document")["keep_server"] == {"on": True, "cost": 0, "kept": kept}
    assert row(doc, fonts, "Inter")["on_server"] is True, "kept, and this server has it too"


def test_while_it_is_on_a_font_a_step_first_asks_for_is_kept_and_after_it_is_off_not(server):
    doc, fonts = server.open(TextModel())
    call(doc, fonts, "keep_server_fonts", {"on": True})
    style(doc, "carlito", "Carlito text", font="Carlito")
    assert row(doc, fonts, "Carlito")["status"] == "kept"
    call(doc, fonts, "keep_server_fonts", {"on": False})
    assert row(doc, fonts, "Inter")["status"] == "kept", "what is kept stays kept"
    more = shelf(server.tmp_path / "more", ("Arimo", "Regular", 400))
    server.catalogue = Catalogue.from_folders([server.tmp_path / "studio", server.tmp_path / "metric", more])
    style(doc, "arimo", "Arimo text", font="Arimo")
    assert row(doc, fonts, "Arimo")["status"] == "as-written"


def test_a_font_that_may_only_stay_on_this_server_is_never_kept(server, tmp_path):
    house = shelf(tmp_path / "house", ("House Serif", "Regular", 400))
    (house / "collection.json").write_text(
        '{"format": 1, "name": "house", "licence": "Licensed to us", "redistributable": false}'
    )
    server.catalogue = Catalogue.from_folders([house])
    doc, fonts = server.open(TextModel())
    use(doc, fonts, "House Serif", style="title")
    assert row(doc, fonts, "House Serif")["stays_on_server"] is True
    call(doc, fonts, "keep_server_fonts", {"on": True})
    assert row(doc, fonts, "House Serif")["status"] == "as-written"
    assert not server.kept


def test_undo_turns_it_off_again_and_takes_the_kept_pins_back(server):
    doc, fonts = server.open(TextModel())
    use(doc, fonts, "Fraunces", style="title")
    call(doc, fonts, "keep_server_fonts", {"on": True})
    call(doc, fonts, "undo")
    assert call(doc, fonts, "fonts_in_document")["keep_server"]["on"] is False
    assert doc.model.font_pins.get("Inter").kept is False
    assert row(doc, fonts, "Inter")["status"] == "as-written", "the copies the step kept are no longer what is shown"


def test_the_checkbox_is_part_of_the_state(server):
    doc, fonts = server.open(TextModel())
    call(doc, fonts, "keep_server_fonts", {"on": True})
    again = TextModel.restore(doc.model.serialize())
    assert again.font_pins.keep_server is True


def test_a_viewer_cannot_turn_it_on(server):
    doc, fonts = server.open(TextModel())
    assert refused(doc, fonts, "keep_server_fonts", {"on": True}, account=VERA) == "forbidden"


# -- what the dialog says around the list ----------------------------------------------------------------------------
def test_a_line_says_whether_this_server_has_the_family(server):
    doc, fonts = server.open(TextModel())
    use(doc, fonts, "Segoe UI", style="title")
    assert row(doc, fonts, "Fraunces")["on_server"] is True
    assert row(doc, fonts, "Segoe UI")["on_server"] is False


def test_the_answer_says_how_much_a_document_may_keep_and_that_it_was_not_imported(server):
    doc, fonts = server.open(TextModel())
    answer = call(doc, fonts, "fonts_in_document")
    assert answer["limits"] == {"font": 8 * 1024 * 1024, "document": 24 * 1024 * 1024}
    assert answer["imported_from"] is None
