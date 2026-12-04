"""An import reads its file once (PERF-18): what ``read`` gives is what the model's reader and the list of losses give
each on their own, for every document of ``test-documents`` in the six office formats."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest
from claudia_composes_io import DOCX, ODT, docx_import_losses, docx_to_text, odt_import_losses, odt_to_text
from claudia_computes_io import ODS, XLSX, ods_import_losses, ods_to_workbook, xlsx_import_losses, xlsx_to_workbook
from claudia_creates_io import ODP, PPTX, odp_import_losses, odp_to_slides, pptx_import_losses, pptx_to_slides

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
