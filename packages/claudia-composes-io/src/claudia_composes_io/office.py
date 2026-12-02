"""The text's two office formats, docx and odt, as ``OfficeFormat``\\ s (E3.17, D1820): the steps that are their own,
filled into ``claudia_office_io.FormatTemplate``, which holds the rules every format follows."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from claudia_office_io import ExportJob, FormatTemplate, Loss, LossLog

from claudia_composes import TextModel
from claudia_odf_io import odf_fonts, with_odf_fonts
from claudia_opc_io import EmbeddedFont, docx_fonts, with_docx_fonts

from ._annotations import Annotations
from .docx import (
    apply_edits_to_docx,
    docx_export_losses,
    docx_import_losses,
    docx_to_text,
    docx_unwritten_changes,
    text_to_docx,
)
from .odt import (
    apply_edits_to_odt,
    odt_export_losses,
    odt_import_losses,
    odt_to_text,
    odt_unwritten_changes,
    text_to_odt,
)


@dataclass(frozen=True)
class TextOptions:
    """What a text's export is asked for besides the text: its open proposals as tracked changes, dated with
    ``change_times`` (D411), and the names and descriptions written as bookmarks and comments (``annotations``)."""

    track_proposals: bool = False
    change_times: Mapping[str, str] = field(default_factory=dict)
    annotations: Annotations | None = None


def _options(job: ExportJob) -> TextOptions:
    return job.options if isinstance(job.options, TextOptions) else TextOptions()


class _Texts(FormatTemplate[TextModel]):
    app = "composes"
    model = TextModel


class DocxFormat(_Texts):
    """Word's document, ``.docx``."""

    name = "docx"
    content_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

    def _read(self, data: bytes) -> tuple[TextModel, tuple[Loss, ...]]:
        return docx_to_text(data), docx_import_losses(data)

    def _fresh(self, model: TextModel, job: ExportJob) -> bytes:
        options = _options(job)
        return text_to_docx(
            model,
            track_proposals=options.track_proposals,
            change_times=options.change_times,
            rasterise=job.rasterise,
            info=job.info,
            annotations=options.annotations,
        )

    def _export_losses(self, model: TextModel, job: ExportJob) -> tuple[Loss, ...]:
        track = _options(job).track_proposals
        return docx_export_losses(model, track_proposals=track, rasterised=job.rasterise is not None)

    def _patch(
        self, original: bytes, baseline: TextModel, current: TextModel, job: ExportJob, losses: LossLog
    ) -> bytes:
        options = _options(job)
        return apply_edits_to_docx(
            original,
            baseline,
            current,
            track_proposals=options.track_proposals,
            change_times=options.change_times,
            losses=losses,
            rasterise=job.rasterise,
        )

    def _unwritten(self, current: TextModel, baseline: TextModel) -> tuple[Loss, ...]:
        return docx_unwritten_changes(current, baseline)

    def _embed(self, data: bytes, fonts: tuple[EmbeddedFont, ...]) -> bytes:
        return with_docx_fonts(data, list(fonts))

    def fonts_in(self, data: bytes) -> tuple[EmbeddedFont, ...]:
        """The fonts the Word file ``data`` carries, as it names them (E3.13 slice j)."""
        return tuple(docx_fonts(data))


class OdtFormat(_Texts):
    """The OpenDocument text, ``.odt``."""

    name = "odt"
    content_type = "application/vnd.oasis.opendocument.text"

    def _read(self, data: bytes) -> tuple[TextModel, tuple[Loss, ...]]:
        return odt_to_text(data), odt_import_losses(data)

    def _fresh(self, model: TextModel, job: ExportJob) -> bytes:
        options = _options(job)
        return text_to_odt(
            model,
            track_proposals=options.track_proposals,
            info=job.info,
            change_times=options.change_times,
            rasterise=job.rasterise,
            annotations=options.annotations,
        )

    def _export_losses(self, model: TextModel, job: ExportJob) -> tuple[Loss, ...]:
        track = _options(job).track_proposals
        return odt_export_losses(model, track_proposals=track, rasterised=job.rasterise is not None)

    def _patch(
        self, original: bytes, baseline: TextModel, current: TextModel, job: ExportJob, losses: LossLog
    ) -> bytes:
        options = _options(job)
        return apply_edits_to_odt(
            original,
            baseline,
            current,
            track_proposals=options.track_proposals,
            losses=losses,
            info=job.info,
            change_times=options.change_times,
            rasterise=job.rasterise,
        )

    def _unwritten(self, current: TextModel, baseline: TextModel) -> tuple[Loss, ...]:
        return odt_unwritten_changes(current, baseline)

    def _embed(self, data: bytes, fonts: tuple[EmbeddedFont, ...]) -> bytes:
        return with_odf_fonts(data, list(fonts))

    def fonts_in(self, data: bytes) -> tuple[EmbeddedFont, ...]:
        """The fonts the OpenDocument file ``data`` carries, as it names them (E3.13 slice j)."""
        return tuple(odf_fonts(data))


#: Word's document.
DOCX = DocxFormat()
#: The OpenDocument text.
ODT = OdtFormat()
