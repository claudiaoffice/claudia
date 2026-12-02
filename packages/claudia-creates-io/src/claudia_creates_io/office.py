"""The deck's two office formats, pptx and odp, as ``OfficeFormat``\\ s (E3.17, D1820): the steps that are their own,
filled into ``claudia_office_io.FormatTemplate``, which holds the rules every format follows."""

from __future__ import annotations

from claudia_office_io import ExportJob, FormatTemplate, Loss, LossLog

from claudia_creates import SlideModel
from claudia_odf_io import odf_fonts, with_odf_fonts
from claudia_opc_io import EmbeddedFont

from .odp import (
    apply_edits_to_odp,
    odp_export_losses,
    odp_import_losses,
    odp_to_slides,
    odp_unwritten_changes,
    slides_to_odp,
)
from .pptx import (
    apply_edits_to_pptx,
    pptx_export_losses,
    pptx_import_losses,
    pptx_to_slides,
    pptx_unwritten_changes,
    slides_to_pptx,
)


class _Decks(FormatTemplate[SlideModel]):
    app = "creates"
    model = SlideModel


class PptxFormat(_Decks):
    """PowerPoint's presentation, ``.pptx``. It carries no fonts (not built, E3.13)."""

    name = "pptx"
    content_type = "application/vnd.openxmlformats-officedocument.presentationml.presentation"

    def _read(self, data: bytes) -> tuple[SlideModel, tuple[Loss, ...]]:
        return pptx_to_slides(data), pptx_import_losses(data)

    def _fresh(self, model: SlideModel, job: ExportJob) -> bytes:
        return slides_to_pptx(model, rasterise=job.rasterise, info=job.info)

    def _export_losses(self, model: SlideModel, job: ExportJob) -> tuple[Loss, ...]:
        return pptx_export_losses(model, rasterised=job.rasterise is not None)

    def _patch(
        self, original: bytes, baseline: SlideModel, current: SlideModel, job: ExportJob, losses: LossLog
    ) -> bytes:
        return apply_edits_to_pptx(original, baseline, current)

    def _unwritten(self, current: SlideModel, baseline: SlideModel) -> tuple[Loss, ...]:
        return pptx_unwritten_changes(current, baseline)


class OdpFormat(_Decks):
    """The OpenDocument presentation, ``.odp``."""

    name = "odp"
    content_type = "application/vnd.oasis.opendocument.presentation"

    def _read(self, data: bytes) -> tuple[SlideModel, tuple[Loss, ...]]:
        return odp_to_slides(data), odp_import_losses(data)

    def _fresh(self, model: SlideModel, job: ExportJob) -> bytes:
        return slides_to_odp(model, info=job.info, rasterise=job.rasterise)

    def _export_losses(self, model: SlideModel, job: ExportJob) -> tuple[Loss, ...]:
        return odp_export_losses(model, rasterised=job.rasterise is not None)

    def _patch(
        self, original: bytes, baseline: SlideModel, current: SlideModel, job: ExportJob, losses: LossLog
    ) -> bytes:
        return apply_edits_to_odp(original, baseline, current, losses=losses, info=job.info)

    def _unwritten(self, current: SlideModel, baseline: SlideModel) -> tuple[Loss, ...]:
        return odp_unwritten_changes(current, baseline)

    def _embed(self, data: bytes, fonts: tuple[EmbeddedFont, ...]) -> bytes:
        return with_odf_fonts(data, list(fonts))

    def fonts_in(self, data: bytes) -> tuple[EmbeddedFont, ...]:
        """The fonts the OpenDocument file ``data`` carries, as it names them (E3.13 slice j)."""
        return tuple(odf_fonts(data))


#: PowerPoint's presentation.
PPTX = PptxFormat()
#: The OpenDocument presentation.
ODP = OdpFormat()
