"""A workbook written as an office file (``export_office``), with its charts drawn by the client."""

from __future__ import annotations

from claudia_computes.names import PURPOSES, key_of  # noqa: F401

from ...i18n import msg
from ...images import image_bytes
from ...office_export import document_info, export_later
from ...protocol import Effect, Limits, MethodTable, RequestError
from .workbook import workbook_of


def _chart_pictures(workbook, given: dict) -> dict[str, bytes]:
    """The pictures of charts a window sent with an export: each the id of a chart object of the workbook, and a PNG
    no larger than an image may be (D1942)."""
    if len(given) > len(workbook.objects):
        raise RequestError("bad_request", msg("export_office: more chart pictures than there are objects"))
    found: dict[str, bytes] = {}
    for object_id, text in given.items():
        obj = workbook.objects.get(object_id) if isinstance(object_id, str) else None
        if obj is None or obj.body.chart is None:
            raise RequestError("bad_request", msg("export_office: {id!r} is no chart", id=str(object_id)[:40]))
        try:
            data = image_bytes(text, Limits())
        except ValueError as error:
            raise RequestError("bad_request", f"export_office: {error}") from None
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):  # (the signature every PNG starts with)
            raise RequestError("bad_request", msg("export_office: the picture of a chart must be a PNG"))
        found[object_id] = data
    return found


def add_export_methods(table: MethodTable) -> None:
    """Register the methods of ``export_office`` on computes' method table."""

    @table.method("export_office", "format:str chart_pictures:dict?", leaves="export", late=True, effect=Effect.READ)
    def _export_office(ctx, *, format, chart_pictures=None):
        """The document's current content as bytes of an Excel file (`format` `"xlsx"`) or an OpenDocument spreadsheet
        (`"ods"`), wrapped for the wire as `{format, content_type, data}` (`data` base64); the answer also has `losses`,
        what the file could not hold, as `{kind, detail, count}` codes: for both formats since E6.22 (a draw Excel has
        no formula for, `formula`/`random`; alternatives, `alternatives`). No tracked changes, no history, no chat —
        just the workbook as it stands now (D212); an ods says in its metadata when the workbook was made and last
        changed, and by whom, read from the log (D411), and holds every formula with the value it shows (D413).

        `chart_pictures` are what the window drew of charts the format has no chart for (a heatmap; a box in ods), and
        of Excel's newer charts for a program that cannot draw them: `{object id: base64 PNG}` (E6.33 #607, D1942). The
        server draws no chart; a chart of such a kind without one is left out and said (`chart`, `unseen`)."""
        if format not in ("xlsx", "ods"):
            raise RequestError("bad_request", msg('export_office: format must be "xlsx" or "ods"'))
        workbook = workbook_of(ctx)  # a document of this app (else `command_error`, as every method of it says)
        pictures = _chart_pictures(workbook, chart_pictures or {})
        info = document_info(ctx.reader.log(ctx.document), ctx.document.branch)  # none from a history she cannot read
        return export_later(ctx, format, info, {"chart_pictures": pictures} if pictures else None)
