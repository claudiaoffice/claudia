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
import functools
import logging
from collections.abc import Callable, Mapping
from concurrent.futures.process import BrokenProcessPool
from dataclasses import dataclass, replace
from typing import Any

from claudia_office_io import DocumentInfo, Exported, ExportJob, Kept

from claudia_core import CommandLog

from .formats import CONTENT_TYPES
from .i18n import msg
from .imported import import_of
from .protocol import Effect, Later, MethodTable, RequestError
from .workers import PoolBusy

log = logging.getLogger("claudia_server")


def document_info(log: CommandLog, branch: str | None = None) -> DocumentInfo:
    """When a document was made and last changed, and by whom, from the log of the line ``branch`` (the active one
    when none): the first entry made it, the last changed it (D411). An empty log knows neither. The text app's
    ``export_info`` also dates its proposals; the others have nothing else to date."""
    path = log.path(log.head(branch if branch is not None else log.active))
    if not path:
        return DocumentInfo()
    first, last = path[0], path[-1]
    return DocumentInfo(None, first.time, first.author, last.time, last.author)


def export_job(
    ctx,  # noqa: ANN001 - protocol.Context (imported here it would be circular)
    fmt: str,
    info: DocumentInfo,
    options: Any = None,
    *,
    not_patched: str = "",
) -> tuple[ExportJob, KeptToRead | None]:
    """Everything a file of format ``fmt`` of the document is made of, read from the server now: the document's state
    and revision, ``info``, the kept fonts and the hashes of those that stay here, what draws an SVG as a PNG (D464).
    And the kept original, when the document was imported from a file of ``fmt`` and kept it (D441), to be read
    off the event loop before the file is made (PERF-17). ``not_patched`` is a reason the original is not to be
    changed this time (what was asked for cannot be patched in)."""
    document, fonts = ctx.document, ctx.document_fonts()
    imported = import_of(document.log, document.branch)
    kept = None
    if imported is not None and imported.fmt == fmt and imported.kept:
        kept = KeptToRead(ctx.original, ctx.doc_id, imported.state, imported.sha256 or "")
    job = ExportJob(
        state=document.model.serialize(),
        revision=None if document.revision is None else document.revision.to_data(),
        info=info,
        fonts=() if fonts is None else tuple(fonts.to_embed(document.model)),
        stays_here=fonts.staying_here() if fonts is not None and kept is not None else frozenset(),
        rasterise=None if ctx.renderings is None else ctx.renderings.rasteriser,
        not_patched=not_patched,
        options=options,
    )
    return job, kept


@dataclass(frozen=True)
class KeptToRead:
    """The kept original of an export, taken with the job but read later: the store reads and decrypts it, which takes
    as long as the file is large, so it is read in a thread, not on the event loop (PERF-17). The state it was read as
    and its hash are the job's, taken at once."""

    read: Callable[[], bytes | None]
    doc_id: str
    baseline: Mapping[str, Any]
    sha256: str

    async def kept(self) -> Kept:
        """The original as the file is made from it; a missing one is empty, so the file is made anew."""
        original = await asyncio.to_thread(self.read)
        if original is None:
            log.warning("the kept original of %s is missing", self.doc_id)
        return Kept(original or b"", self.baseline, self.sha256)


def answer_of(fmt: str, exported: Exported) -> dict:
    """``exported`` as ``export_office`` answers it: `{format, content_type, data, losses, revision}`, `data` base64
    text, `losses` a list of `{kind, detail, count}` for what the file could not hold, and `patched: true` when the
    file is the kept original with the edits changed in place."""
    answer: dict = {
        "format": fmt,
        "content_type": CONTENT_TYPES[fmt],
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


def export_method(table: MethodTable, formats: tuple[str, str], params: str = "") -> Callable[[Callable], Callable]:
    """Decorator: register ``fn(ctx, *, format, **params)`` as an app's ``export_office``, the same way in every app
    (AR-24): a read that answers late and leaves the document in a readable form (D1271, D1823), for one of the two
    ``formats`` its app writes (``AppSpec.formats``) and refused for any other. ``params`` are the app's own
    parameters beside ``format``; ``fn``'s docstring is the method's description."""
    first, second = formats

    def register(fn: Callable) -> Callable:
        @functools.wraps(fn)
        def checked(ctx, *, format, **rest):  # noqa: ANN001, ANN202 - a method of the table
            if format not in formats:
                refused = msg('export_office: format must be "{first}" or "{second}"', first=first, second=second)
                raise RequestError("bad_request", refused)
            return fn(ctx, format=format, **rest)

        signature = f"format:str {params}".strip()
        table.method("export_office", signature, leaves="export", late=True, effect=Effect.READ)(checked)
        return fn

    return register


STILL_BEING_MADE = msg("Your export is still being made.")
POOL_BUSY = msg("The server is busy, try again in a moment.")
NOT_MADE = msg("The file could not be made. Try again.")


def export_later(
    ctx,  # noqa: ANN001 - protocol.Context
    fmt: str,
    info: DocumentInfo,
    options: Any = None,
    *,
    not_patched: str = "",
) -> Later:
    """The file of format ``fmt`` of the document, as ``export_office`` answers it, made in the worker pool while the
    server answers everybody else (E3.17, D1822, D1823). It shows the document as it is now: the job is taken at once,
    and the answer names its revision. One person has one file of a document made at a time (D1824); a full pool
    refuses at once, and nothing is made on the event loop instead (D1316)."""
    user, slots = ctx.user, ctx.exports if ctx.exports is not None else Exports()  # (a context built by hand has none)
    if not slots.take(user):
        raise RequestError("busy", STILL_BEING_MADE)
    try:
        job, kept = export_job(ctx, fmt, info, options, not_patched=not_patched)
    except BaseException:
        slots.give_back(user)
        raise
    return Later(_made(ctx.executor, fmt, job, kept), settle=lambda: slots.give_back(user))


def export_in_worker(fmt: str, job: ExportJob) -> Exported:
    """The file of format ``fmt`` that ``job`` asks for, made where this runs: the worker, which alone loads every
    app's writers (#705). The document process names this function and never loads them itself; it grew by 26-33 MB
    after its first export when it did (#747)."""
    from .office_formats import export_file  # noqa: PLC0415

    return export_file(fmt, job)


async def _made(executor, fmt: str, job: ExportJob, kept: KeptToRead | None) -> dict:  # noqa: ANN001 - DocumentExecutor
    if kept is not None:
        job = replace(job, kept=await kept.kept())
    try:
        if executor is None:  # a document hosted without a hub (built by hand): a thread, not the loop
            exported = await asyncio.to_thread(export_in_worker, fmt, job)
        else:
            exported = await executor.snapshot("export", export_in_worker, fmt, job)
    except PoolBusy as exc:
        raise RequestError("busy", POOL_BUSY) from exc
    except (BrokenProcessPool, TimeoutError) as exc:  # its worker died, or was stopped past its time limit
        raise RequestError("internal", NOT_MADE) from exc
    return await asyncio.to_thread(answer_of, fmt, exported)  # the base64 of a large file, beside the loop (PERF-27)
