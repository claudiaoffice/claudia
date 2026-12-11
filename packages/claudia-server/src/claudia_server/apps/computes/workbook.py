"""The workbook of a request, and what several of computes' feature modules check of it (CODE-21)."""

from __future__ import annotations

from claudia_computes import (
    WorkbookModel,
)
from claudia_computes.names import PURPOSES, key_of  # noqa: F401

from ...i18n import msg
from ...protocol import Context, RequestError
from ...wire import fresh_id


def workbook_of(ctx: Context) -> WorkbookModel:
    model = ctx.document.model
    if not isinstance(model, WorkbookModel):
        raise RequestError("command_error", msg("this document is not a workbook"))
    return model


def index_in(value, limit: int, what: str):
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value < limit:
        raise RequestError(
            "bad_request", msg("{what} must be a whole number from 0 to {last}", what=what, last=limit - 1)
        )
    return value


def fresh_range_id(workbook: WorkbookModel) -> str:
    """A fresh id for a named range (D552): the id a reference in the chat points at, which a rename of the name leaves
    alone."""
    return fresh_id("r", {thing for _kind, thing, _name in workbook.named_things()})


def known_chart(workbook: WorkbookModel, chart_id: str, what: str) -> None:
    if chart_id not in workbook.charts:
        raise RequestError(
            "command_error",
            msg("{what}: this document does not know the chart {chart_id!r}", what=what, chart_id=chart_id),
        )
