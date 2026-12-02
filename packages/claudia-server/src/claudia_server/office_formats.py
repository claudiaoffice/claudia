"""The office formats the server reads and writes, by name (E3.17, D1820). Each is an ``OfficeFormat`` of its app's
io package; nothing in the server reaches past that interface into a format's own functions (D1821)."""

from __future__ import annotations

from claudia_composes_io import DOCX, ODT
from claudia_computes_io import ODS, XLSX
from claudia_creates_io import ODP, PPTX
from claudia_office_io import Exported, ExportJob, OfficeFormat

#: Every format, by its short name.
FORMATS: dict[str, OfficeFormat] = {fmt.name: fmt for fmt in (DOCX, ODT, XLSX, ODS, PPTX, ODP)}


def export_file(fmt: str, job: ExportJob) -> Exported:
    """The file of format ``fmt`` that ``job`` asks for: what a worker process runs (D1822)."""
    return FORMATS[fmt].write(job)
