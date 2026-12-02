"""The workbook's two office formats, xlsx and ods, as ``OfficeFormat``\\ s (E3.17, D1820): the steps that are their
own, filled into ``claudia_office_io.FormatTemplate``, which holds the rules every format follows."""

from __future__ import annotations

from claudia_office_io import ExportJob, FormatTemplate, Loss, LossLog

from claudia_computes import WorkbookModel
from claudia_odf_io import odf_fonts, with_odf_fonts
from claudia_opc_io import EmbeddedFont

from .ods import (
    apply_edits_to_ods,
    ods_export_losses,
    ods_import_losses,
    ods_to_workbook,
    ods_unwritten_changes,
    workbook_to_ods,
)
from .xlsx import (
    apply_edits_to_xlsx,
    workbook_to_xlsx,
    xlsx_export_losses,
    xlsx_import_losses,
    xlsx_to_workbook,
    xlsx_unwritten_changes,
)


class _Workbooks(FormatTemplate[WorkbookModel]):
    app = "computes"
    model = WorkbookModel


class XlsxFormat(_Workbooks):
    """Excel's workbook, ``.xlsx``. It carries no fonts (not built, E3.13)."""

    name = "xlsx"
    content_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    def _read(self, data: bytes) -> tuple[WorkbookModel, tuple[Loss, ...]]:
        return xlsx_to_workbook(data), xlsx_import_losses(data)

    def _fresh(self, model: WorkbookModel, job: ExportJob) -> bytes:
        return workbook_to_xlsx(model, info=job.info, rasterise=job.rasterise)

    def _export_losses(self, model: WorkbookModel, job: ExportJob) -> tuple[Loss, ...]:
        return xlsx_export_losses(model, rasterised=job.rasterise is not None)

    def _patch(
        self, original: bytes, baseline: WorkbookModel, current: WorkbookModel, job: ExportJob, losses: LossLog
    ) -> bytes:
        return apply_edits_to_xlsx(original, baseline, current, losses=losses)

    def _unwritten(self, current: WorkbookModel, baseline: WorkbookModel) -> tuple[Loss, ...]:
        return xlsx_unwritten_changes(current, baseline)


class OdsFormat(_Workbooks):
    """The OpenDocument spreadsheet, ``.ods``."""

    name = "ods"
    content_type = "application/vnd.oasis.opendocument.spreadsheet"

    def _read(self, data: bytes) -> tuple[WorkbookModel, tuple[Loss, ...]]:
        return ods_to_workbook(data), ods_import_losses(data)

    def _fresh(self, model: WorkbookModel, job: ExportJob) -> bytes:
        return workbook_to_ods(model, info=job.info, rasterise=job.rasterise)

    def _export_losses(self, model: WorkbookModel, job: ExportJob) -> tuple[Loss, ...]:
        return ods_export_losses(model, rasterised=job.rasterise is not None)

    def _patch(
        self, original: bytes, baseline: WorkbookModel, current: WorkbookModel, job: ExportJob, losses: LossLog
    ) -> bytes:
        return apply_edits_to_ods(original, baseline, current, losses=losses, info=job.info)

    def _unwritten(self, current: WorkbookModel, baseline: WorkbookModel) -> tuple[Loss, ...]:
        return ods_unwritten_changes(current, baseline)

    def _embed(self, data: bytes, fonts: tuple[EmbeddedFont, ...]) -> bytes:
        return with_odf_fonts(data, list(fonts))

    def fonts_in(self, data: bytes) -> tuple[EmbeddedFont, ...]:
        """The fonts the OpenDocument file ``data`` carries, as it names them (E3.13 slice j)."""
        return tuple(odf_fonts(data))


#: Excel's workbook.
XLSX = XlsxFormat()
#: The OpenDocument spreadsheet.
ODS = OdsFormat()
