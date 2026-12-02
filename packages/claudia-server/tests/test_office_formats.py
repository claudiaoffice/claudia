"""The six office formats through their one interface, ``OfficeFormat`` (E3.17, D1820): what a file says it does not
hold, whether the kept original is changed in place or a new file is written (CODE-107, CODE-109, A3 of the
grilling of 2026-12-01)."""

from __future__ import annotations

import hashlib
import io
from pathlib import Path

import pytest
from claudia_computes_io import workbook_to_xlsx
from claudia_office_io import ExportJob, Kept

from claudia_composes import Paragraph, TextModel
from claudia_computes import Sheet, SheetId, WorkbookModel
from claudia_creates import SlideModel
from claudia_opc_io import EmbeddedFont
from claudia_server.office_formats import FORMATS

ROOT = Path(__file__).resolve().parents[3]


def _workbook(cells: dict[tuple[int, int], dict]) -> WorkbookModel:
    model = WorkbookModel()
    sheet = Sheet(SheetId("s1"), "Pricing")
    sheet.cells.update(cells)
    model.add_sheet(sheet, None)
    model.calculate_loaded()
    return model


def _kept(fmt: str, original: bytes) -> tuple[Kept, dict]:
    """The original as an import keeps it, and the state it was read as."""
    baseline = FORMATS[fmt].read(original).model.serialize()
    return Kept(original, baseline, hashlib.sha256(original).hexdigest()), baseline


def test_a_kept_excel_file_says_when_a_formula_was_written_as_its_value():
    original = workbook_to_xlsx(_workbook({(0, 0): {"t": "int", "v": 1}}))
    kept, baseline = _kept("xlsx", original)
    current = WorkbookModel.restore(baseline)
    sheet = next(iter(current.sheets.values()))
    sheet.cells[(1, 0)] = {"t": "formula", "v": '=RANDOM("triangular",1,2,3)'}
    current.calculate_loaded()

    exported = FORMATS["xlsx"].write(ExportJob(state=current.serialize(), kept=kept))

    assert exported.patched is True
    assert ("formula", "random", 1) in {(loss.kind, loss.detail, loss.count) for loss in exported.losses}


def _edited_workbook(baseline: dict) -> WorkbookModel:
    current = WorkbookModel.restore(baseline)
    next(iter(current.sheets.values())).cells[(1, 0)] = {"t": "int", "v": 2}
    current.calculate_loaded()
    return current


def _kinds(exported) -> list[tuple[str, str]]:
    return [(loss.kind, loss.detail) for loss in exported.losses]


def test_a_document_without_a_kept_file_is_written_anew_and_says_nothing_of_patching():
    exported = FORMATS["xlsx"].write(ExportJob(state=_workbook({(0, 0): {"t": "int", "v": 1}}).serialize()))
    assert exported.patched is False and exported.losses == ()


def test_a_kept_file_is_written_anew_with_the_reason_the_caller_gives():
    kept, baseline = _kept("xlsx", workbook_to_xlsx(_workbook({(0, 0): {"t": "int", "v": 1}})))
    job = ExportJob(state=_edited_workbook(baseline).serialize(), kept=kept, not_patched="asked for comments")
    exported = FORMATS["xlsx"].write(job)
    assert exported.patched is False and _kinds(exported) == [("not-patched", "asked for comments")]


def test_a_kept_file_that_is_not_the_imported_one_is_written_anew():
    original = workbook_to_xlsx(_workbook({(0, 0): {"t": "int", "v": 1}}))
    kept, baseline = _kept("xlsx", original)
    changed = Kept(original + b"\0", kept.baseline, kept.sha256)
    exported = FORMATS["xlsx"].write(ExportJob(state=_edited_workbook(baseline).serialize(), kept=changed))
    assert exported.patched is False and _kinds(exported) == [("not-patched", "the kept file is missing")]


def test_an_edit_the_kept_file_cannot_take_is_written_anew_with_the_reason():
    kept, baseline = _kept("xlsx", workbook_to_xlsx(_workbook({(0, 0): {"t": "int", "v": 1}})))
    current = WorkbookModel.restore(baseline)
    current.add_sheet(Sheet(SheetId("s2"), "More"), None)  # adding a sheet is not patched in (xlsx_patch)
    exported = FORMATS["xlsx"].write(ExportJob(state=current.serialize(), kept=kept))
    assert exported.patched is False and [kind for kind, _ in _kinds(exported)] == ["not-patched"]


def test_the_answer_names_the_revision_it_was_made_of():
    job = ExportJob(state=_workbook({(0, 0): {"t": "int", "v": 1}}).serialize(), revision="r41")
    assert FORMATS["xlsx"].write(job).revision == "r41"


# -- A3: a file changed in place and a file written anew say the same of what the edits lost -----------------------


def _text() -> TextModel:
    return TextModel([Paragraph("b1", "body", "Hello")])


def _authored(model: TextModel) -> None:
    model.paragraphs[0] = model.paragraphs[0].written_by("ada")


def _deck() -> SlideModel:
    deck = SlideModel()
    deck.insert_slide("s1")
    return deck


def _timed(deck: SlideModel) -> None:
    deck.set_time("s1", 120)


def _drawn(book: WorkbookModel) -> None:
    next(iter(book.sheets.values())).cells[(1, 0)] = {"t": "formula", "v": '=RANDOM("triangular",1,2,3)'}
    book.calculate_loaded()


#: A document of each format, an edit after the import, and what a file of the edited document cannot hold.
EDITS = [
    ("docx", _text, _authored, ("authorship", "")),
    ("odt", _text, _authored, ("authorship", "")),
    ("xlsx", lambda: _workbook({(0, 0): {"t": "int", "v": 1}}), _drawn, ("formula", "random")),
    ("ods", lambda: _workbook({(0, 0): {"t": "int", "v": 1}}), _drawn, ("formula", "random")),
    ("pptx", _deck, _timed, ("planned-time", "")),
    ("odp", _deck, _timed, ("planned-time", "")),
]


@pytest.mark.parametrize(("fmt", "make", "edit", "lost"), EDITS, ids=[case[0] for case in EDITS])
def test_a_kept_file_and_a_new_one_say_the_same_of_what_the_edit_cannot_be_held(fmt, make, edit, lost):
    fmt_ = FORMATS[fmt]
    kept, baseline = _kept(fmt, fmt_.write(ExportJob(state=make().serialize())).data)
    current = fmt_.model.restore(baseline)
    edit(current)

    patched = fmt_.write(ExportJob(state=current.serialize(), kept=kept))
    fresh = fmt_.write(ExportJob(state=current.serialize()))

    assert patched.patched is True, patched.losses
    assert lost in _kinds(patched) and lost in _kinds(fresh)


def test_a_kept_odt_says_what_went_with_a_paragraph_that_was_deleted():  # CODE-109
    original = (ROOT / "test-documents" / "odt" / "rich-paragraph" / "source.odt").read_bytes()
    kept, baseline = _kept("odt", original)
    current = TextModel.restore(baseline)
    del current.paragraphs[1]  # the one with the footnote

    exported = FORMATS["odt"].write(ExportJob(state=current.serialize(), kept=kept))

    assert exported.patched is True
    assert ("removed-footnote", "") in _kinds(exported)


CALADEA = ROOT / "packages" / "claudia-fonts" / "src" / "claudia_fonts" / "builtin" / "caladea" / "Caladea-Bold.ttf"


@pytest.mark.parametrize("fmt", ["docx", "odt"])
def test_a_file_carries_the_fonts_it_is_given_whether_changed_in_place_or_new(fmt):
    font = EmbeddedFont("Caladea", "normal", 700, False, CALADEA.read_bytes())
    kept, baseline = _kept(fmt, FORMATS[fmt].write(ExportJob(state=_text().serialize())).data)
    current = TextModel.restore(baseline)
    _authored(current)

    for job in (
        ExportJob(state=current.serialize(), fonts=(font,)),
        ExportJob(state=current.serialize(), kept=kept, fonts=(font,)),
    ):
        exported = FORMATS[fmt].write(job)
        assert [carried.family for carried in FORMATS[fmt].fonts_in(exported.data)] == ["Caladea"]


def test_a_kept_file_that_carries_a_font_that_stays_here_is_written_anew():
    font = EmbeddedFont("Caladea", "normal", 700, False, CALADEA.read_bytes())
    original = FORMATS["odt"].write(ExportJob(state=_text().serialize(), fonts=(font,))).data
    kept, baseline = _kept("odt", original)
    here = frozenset({hashlib.sha256(font.data).hexdigest()})

    exported = FORMATS["odt"].write(ExportJob(state=baseline, kept=kept, stays_here=here))

    assert exported.patched is False
    assert ("not-patched", "the kept file carries a font that may only stay on this server") in _kinds(exported)


def test_a_kept_file_whose_edits_cannot_be_weighed_is_written_anew_not_lost():
    from claudia_computes_io import XlsxFormat

    class Broken(XlsxFormat):
        def _unwritten(self, current, baseline):
            raise ValueError("cannot compare")

    kept, baseline = _kept("xlsx", workbook_to_xlsx(_workbook({(0, 0): {"t": "int", "v": 1}})))
    exported = Broken().write(ExportJob(state=_edited_workbook(baseline).serialize(), kept=kept))
    assert exported.patched is False and _kinds(exported) == [("not-patched", "cannot compare")]


def test_a_cell_nobody_changed_keeps_the_original_s_own_formula_and_is_not_counted_as_lost():
    original = workbook_to_xlsx(_workbook({(0, 0): {"t": "int", "v": 2}, (1, 0): {"t": "formula", "v": "=A1*21"}}))
    kept, baseline = _kept("xlsx", original)
    current = WorkbookModel.restore(baseline)
    next(iter(current.sheets.values())).cells[(0, 1)] = {"t": "int", "v": 7}  # another cell
    current.calculate_loaded()

    exported = FORMATS["xlsx"].write(ExportJob(state=current.serialize(), kept=kept))

    import openpyxl

    sheet = openpyxl.load_workbook(io.BytesIO(exported.data)).worksheets[0]
    assert exported.patched is True and sheet["A2"].value == "=A1*21"
    assert not [loss for loss in exported.losses if loss.kind == "formula"]


def test_an_excel_file_given_fonts_carries_none_and_is_written_all_the_same():
    font = EmbeddedFont("Caladea", "normal", 700, False, CALADEA.read_bytes())
    state = _workbook({(0, 0): {"t": "int", "v": 1}}).serialize()
    exported = FORMATS["xlsx"].write(ExportJob(state=state, fonts=(font,)))
    assert FORMATS["xlsx"].fonts_in(exported.data) == ()
    assert exported.data == FORMATS["xlsx"].write(ExportJob(state=state)).data
