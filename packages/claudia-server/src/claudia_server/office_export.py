"""Making a Word, Excel, PowerPoint or OpenDocument file of a document, for all three apps' ``export_office`` (D212,
D401, D411; E3.17, D1820).

The file is made by the format's ``OfficeFormat`` (``office_formats.FORMATS``) from an ``ExportJob``: the document as
plain values, with everything of the server the file needs -- what the document says about itself, the kept fonts it
is to carry (E3.13 slice j, D1048), the hashes of the fonts that may only stay on this server (D1059), the kept
original if the document was imported and its file kept (D441). Whether the original is changed in place, and what the
file says it does not hold, the format decides (D1821). This module knows no app and no format.

The wire protocol is JSON text frames (``protocol.py``), so there is no binary download channel either: the bytes
travel back as base64 text, the mirror image of ``images.py``'s decode."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import logging
from concurrent.futures.process import BrokenProcessPool
from typing import Any

from claudia_office_io import DocumentInfo, Exported, ExportJob, Kept

from claudia_core import CommandLog, Import

from .i18n import msg
from .office_formats import FORMATS, export_file
from .protocol import Later, RequestError
from .workers import PoolBusy

log = logging.getLogger("claudia_server")


def original_may_go(ctx) -> bool:  # noqa: ANN001 - protocol.Context
    """Whether the kept original of an imported document may leave with a copy of it: not when it carries a font that
    may only stay on this server, one moved there from it, say (D1058, D1059)."""
    imported = import_of(ctx.document.log, ctx.document.branch)
    if imported is None or not imported.kept:
        return True
    original, fonts = ctx.original(), ctx.document_fonts()
    if original is None or fonts is None:
        return True
    here = fonts.staying_here()
    return not any(hashlib.sha256(font.data).hexdigest() in here for font in FORMATS[imported.fmt].fonts_in(original))


def document_info(log: CommandLog, branch: str | None = None) -> DocumentInfo:
    """When a document was made and last changed, and by whom, from the log of the line ``branch`` (the active one
    when none): the first entry made it, the last changed it (D411). An empty log knows neither. The text app's
    ``export_info`` also dates its proposals; the others have nothing else to date."""
    path = log.path(log.head(branch if branch is not None else log.active))
    if not path:
        return DocumentInfo()
    first, last = path[0], path[-1]
    return DocumentInfo(None, first.time, first.author, last.time, last.author)


def import_of(log_: CommandLog, branch: str | None = None) -> Import | None:
    """The ``core.Import`` this document was made with, on the line ``branch`` (the active one when none); ``None``
    for a document that was not imported (D438)."""
    for entry in log_.path(log_.head(branch if branch is not None else log_.active)):
        if isinstance(entry.command, Import):
            return entry.command
    return None


def export_job(
    ctx,  # noqa: ANN001 - protocol.Context (imported here it would be circular)
    fmt: str,
    info: DocumentInfo,
    options: Any = None,
    *,
    not_patched: str = "",
) -> ExportJob:
    """Everything a file of format ``fmt`` of the document is made of, read from the server now: the document's state
    and revision, ``info``, the kept fonts and the hashes of those that stay here, what draws an SVG as a PNG (D464),
    and the kept original when the document was imported from a file of ``fmt`` and kept it (D441). ``not_patched`` is
    a reason the original is not to be changed this time (what was asked for cannot be patched in)."""
    document, fonts = ctx.document, ctx.document_fonts()
    imported = import_of(document.log, document.branch)
    kept = None
    if imported is not None and imported.fmt == fmt and imported.kept:
        original = ctx.original()
        if original is None:
            log.warning("the kept original of %s is missing", ctx.doc_id)
        kept = Kept(original or b"", imported.state, imported.sha256 or "")
    return ExportJob(
        state=document.model.serialize(),
        revision=None if document.revision is None else document.revision.to_data(),
        info=info,
        fonts=() if fonts is None else tuple(fonts.to_embed(document.model)),
        stays_here=fonts.staying_here() if fonts is not None and kept is not None else frozenset(),
        rasterise=None if ctx.renderings is None else ctx.renderings.rasteriser,
        kept=kept,
        not_patched=not_patched,
        options=options,
    )


def answer_of(fmt: str, exported: Exported) -> dict:
    """``exported`` as ``export_office`` answers it: `{format, content_type, data, losses, revision}`, `data` base64
    text, `losses` a list of `{kind, detail, count}` for what the file could not hold, and `patched: true` when the
    file is the kept original with the edits changed in place."""
    answer: dict = {
        "format": fmt,
        "content_type": FORMATS[fmt].content_type,
        "data": base64.b64encode(exported.data).decode("ascii"),
        "losses": [{"kind": loss.kind, "detail": loss.detail, "count": loss.count} for loss in exported.losses],
        "revision": exported.revision,
    }
    if exported.patched:
        answer["patched"] = True
    return answer


class Exports:
    """Who is having a file of one document made now: one export at a time each (E3.17, D1824), so that nobody fills
    the worker pool every document on the server shares."""

    def __init__(self) -> None:
        self._making: set[str] = set()

    def take(self, user: str) -> bool:
        """Note that ``user`` has a file made; ``False`` if one is being made for her already."""
        if user in self._making:
            return False
        self._making.add(user)
        return True

    def give_back(self, user: str) -> None:
        """``user``'s file is made, or will not be."""
        self._making.discard(user)


STILL_BEING_MADE = msg("Your export is still being made.")
POOL_BUSY = msg("The server is busy, try again in a moment.")
NOT_MADE = msg("The file could not be made. Try again.")


def export_later(ctx, fmt: str, info: DocumentInfo, options: Any = None, *, not_patched: str = "") -> Later:  # noqa: ANN001
    """The file of format ``fmt`` of the document, as ``export_office`` answers it, made in the worker pool while the
    server answers everybody else (E3.17, D1822, D1823). It shows the document as it is now: the job is taken at once,
    and the answer names its revision. One person has one file of a document made at a time (D1824); a full pool
    refuses at once, and nothing is made on the event loop instead (D1316)."""
    user, slots = ctx.user, ctx.exports if ctx.exports is not None else Exports()  # (a context built by hand has none)
    if not slots.take(user):
        raise RequestError("busy", STILL_BEING_MADE)
    try:
        job = export_job(ctx, fmt, info, options, not_patched=not_patched)
    except BaseException:
        slots.give_back(user)
        raise
    return Later(_made(ctx.workers, fmt, job), settle=lambda: slots.give_back(user))


async def _made(workers, fmt: str, job: ExportJob) -> dict:  # noqa: ANN001 - workers.WorkerPool
    try:
        if workers is None:  # a document hosted without the server's pool (built by hand): a thread, not the loop
            exported = await asyncio.to_thread(export_file, fmt, job)
        else:
            exported = await workers.submit(export_file, fmt, job)
    except PoolBusy as exc:
        raise RequestError("busy", POOL_BUSY) from exc
    except BrokenProcessPool as exc:
        raise RequestError("internal", NOT_MADE) from exc
    return answer_of(fmt, exported)
