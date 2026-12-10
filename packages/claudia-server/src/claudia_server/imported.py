"""The import a document was made with, and whether its kept original may leave with a copy of the document (D438,
D441, D1059). Apart from ``office_export`` so that ``protocol`` can ask without importing what answers late (E3.17)."""

from __future__ import annotations

import hashlib
from collections.abc import Callable

from claudia_core import CommandLog, Import


def import_of(log_: CommandLog, branch: str | None = None) -> Import | None:
    """The ``core.Import`` this document was made with, on the line ``branch`` (the active one when none); ``None``
    for a document that was not imported (D438)."""
    for entry in log_.path(log_.head(branch if branch is not None else log_.active)):
        if isinstance(entry.command, Import):
            return entry.command
    return None


def original_may_go_later(ctx) -> Callable[[], bool]:  # noqa: ANN001 - protocol.Context
    """Whether the kept original of an imported document may leave with a copy of it: not when it carries a font that
    may only stay on this server, one moved there from it, say (D1058, D1059), nor when it cannot be read by then.
    What decides it is taken now; the original is read when the answer is called for, which the caller does in a
    thread: the store decrypts it from the document file, for as long as the file is large (PERF-25, as an export does
    by D2022)."""
    imported = import_of(ctx.document.log, ctx.document.branch)
    fonts = ctx.document_fonts()
    if imported is None or not imported.kept or fonts is None:
        return lambda: True
    here, fmt, read = fonts.staying_here(), imported.fmt, ctx.original

    def may_go() -> bool:
        original = read()
        if original is None:  # not kept, or the document let go since: nothing is known of it, so it stays (D1059)
            return False
        from .office_formats import FORMATS  # every app's readers: loaded for an imported document only (#705)

        return not any(hashlib.sha256(font.data).hexdigest() in here for font in FORMATS[fmt].fonts_in(original))

    return may_go
