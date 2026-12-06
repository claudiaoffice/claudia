"""The workbook's two office formats, xlsx and ods, as ``OfficeFormat``\\ s (E3.17, D1820): the steps that are their
own, filled into ``claudia_office_io.FormatTemplate``, which holds the rules every format follows."""

from __future__ import annotations

from claudia_office_io import ExportJob, FormatTemplate, Loss, LossLog

from claudia_computes import WorkbookModel
from claudia_odf_io import OdfFonts

from .ods import (
    apply_edits_to_ods,
    ods_export_losses,
    ods_unwritten_changes,
    read_ods,
    workbook_to_ods,
)
from .xlsx import (
    apply_edits_to_xlsx,
    read_xlsx,
    workbook_to_xlsx,
    xlsx_export_losses,
    xlsx_unwritten_changes,
)


def chart_pictures(job: ExportJob) -> dict[str, bytes]:
    """The pictures the window drew of charts a format holds as pictures, by the object's id (D1942): the export's
    ``options``, ``{"chart_pictures": {...}}``."""
    options = job.options if isinstance(job.options, dict) else {}
    found = options.get("chart_pictures") or {}
    return {key: value for key, value in found.items() if isinstance(key, str) and isinstance(value, bytes)}


class XlsxFormat(FormatTemplate[WorkbookModel]):
    """Excel's workbook, ``.xlsx``. It carries no fonts (not built, E3.13)."""

    name = "xlsx"
    app = "computes"
    model = WorkbookModel
    content_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    def _read(self, data: bytes) -> tuple[WorkbookModel, tuple[Loss, ...]]:
        return read_xlsx(data)

    def _fresh(self, model: WorkbookModel, job: ExportJob) -> bytes:
        return workbook_to_xlsx(model, info=job.info, rasterise=job.rasterise, chart_pictures=chart_pictures(job))

    def _export_losses(self, model: WorkbookModel, job: ExportJob) -> tuple[Loss, ...]:
        return xlsx_export_losses(model, rasterised=job.rasterise is not None, chart_pictures=chart_pictures(job))

    def _patch(
        self, original: bytes, baseline: WorkbookModel, current: WorkbookModel, job: ExportJob, losses: LossLog
    ) -> bytes:
        return apply_edits_to_xlsx(original, baseline, current, losses=losses)

    def _unwritten(self, current: WorkbookModel, baseline: WorkbookModel) -> tuple[Loss, ...]:
        return xlsx_unwritten_changes(current, baseline)


class OdsFormat(OdfFonts, FormatTemplate[WorkbookModel]):
    """The OpenDocument spreadsheet, ``.ods``."""

    name = "ods"
    app = "computes"
    model = WorkbookModel
    content_type = "application/vnd.oasis.opendocument.spreadsheet"

    def _read(self, data: bytes) -> tuple[WorkbookModel, tuple[Loss, ...]]:
        return read_ods(data)

    def _fresh(self, model: WorkbookModel, job: ExportJob) -> bytes:
        return workbook_to_ods(model, info=job.info, rasterise=job.rasterise, chart_pictures=chart_pictures(job))

    def _export_losses(self, model: WorkbookModel, job: ExportJob) -> tuple[Loss, ...]:
        return ods_export_losses(model, rasterised=job.rasterise is not None, chart_pictures=chart_pictures(job))

    def _patch(
        self, original: bytes, baseline: WorkbookModel, current: WorkbookModel, job: ExportJob, losses: LossLog
    ) -> bytes:
        return apply_edits_to_ods(original, baseline, current, losses=losses, info=job.info)

    def _unwritten(self, current: WorkbookModel, baseline: WorkbookModel) -> tuple[Loss, ...]:
        return ods_unwritten_changes(current, baseline)


#: Excel's workbook.
XLSX = XlsxFormat()
#: The OpenDocument spreadsheet.
ODS = OdsFormat()
