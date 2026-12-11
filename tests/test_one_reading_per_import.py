"""An import reads its file once (PERF-18, PERF-24): what ``read`` gives is what the model's reader, the list of losses
and the fonts the file carries give each on their own, for every document of ``test-documents`` in the six office
formats."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest
from claudia_composes_io import DOCX, ODT, docx_import_losses, docx_to_text, odt_import_losses, odt_to_text
from claudia_computes_io import ODS, XLSX, ods_import_losses, ods_to_workbook, xlsx_import_losses, xlsx_to_workbook
from claudia_creates_io import ODP, PPTX, odp_import_losses, odp_to_slides, pptx_import_losses, pptx_to_slides

from claudia_odf_io import with_odf_fonts
from claudia_opc_io import EmbeddedFont, with_docx_fonts

DOCUMENTS = Path(__file__).resolve().parent.parent / "test-documents"

#: Each format, its reader of the model alone, and its list of losses alone.
FORMATS: dict[str, tuple[object, Callable, Callable]] = {
    ".docx": (DOCX, docx_to_text, docx_import_losses),
    ".odt": (ODT, odt_to_text, odt_import_losses),
    ".xlsx": (XLSX, xlsx_to_workbook, xlsx_import_losses),
    ".ods": (ODS, ods_to_workbook, ods_import_losses),
    ".pptx": (PPTX, pptx_to_slides, pptx_import_losses),
    ".odp": (ODP, odp_to_slides, odp_import_losses),
}
FILES = sorted(path for path in DOCUMENTS.rglob("*") if path.suffix in FORMATS)


def test_every_office_format_has_documents_to_read():
    assert {path.suffix for path in FILES} == set(FORMATS)


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.relative_to(DOCUMENTS).as_posix())
def test_reading_a_file_gives_the_model_and_the_losses_each_reading_gives_alone(path: Path):
    office_format, to_model, losses_of = FORMATS[path.suffix]
    data = path.read_bytes()
    try:
        model, losses = to_model(data), losses_of(data)
    except Exception as refused:  # noqa: BLE001 - a file the readers refuse must be refused by ``read`` too
        with pytest.raises(type(refused)):
            office_format.read(data)  # type: ignore[attr-defined]
        return
    reading = office_format.read(data)  # type: ignore[attr-defined]
    assert reading.model.serialize() == model.serialize()
    assert reading.losses == losses
    assert reading.fonts == office_format.fonts_in(data)  # type: ignore[attr-defined]


#: A font file as a package carries it: only its first bytes say what it is, which is all the readers look at.
FONT = EmbeddedFont("Claudia Test", "Regular", 400, False, b"\x00\x01\x00\x00" + bytes(range(256)) * 4)
CARRYING = {".docx": with_docx_fonts, ".odt": with_odf_fonts, ".ods": with_odf_fonts, ".odp": with_odf_fonts}


@pytest.mark.parametrize("suffix", sorted(CARRYING))
def test_reading_a_file_gives_the_fonts_it_carries(suffix: str):
    office_format = FORMATS[suffix][0]
    smallest = min((path for path in FILES if path.suffix == suffix), key=lambda path: path.stat().st_size)
    data = CARRYING[suffix](smallest.read_bytes(), [FONT])
    carried = office_format.fonts_in(data)  # type: ignore[attr-defined]
    assert [(font.family, font.weight, font.data) for font in carried] == [(FONT.family, FONT.weight, FONT.data)]
    assert office_format.read(data).fonts == carried  # type: ignore[attr-defined]
