"""Get and Get all in Fonts… (D1800, D1802): a document's side of getting open fonts from font sources.

The server's :class:`~claudia_server.font_getting.FontGetter` downloads and adds the fonts; here the document's request
waits for it (``get_fonts`` answers late, D1823), tells every window of the document how each family goes (the event
``fonts_getting``), and pins what was got in one step of the person who asked, with one history line.
"""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

from claudia_fonts import GetRefused, SourceFamily

from ..i18n import listed_in_english

if TYPE_CHECKING:
    from ..font_getting import FontGetter
    from ..protocol import Context
    from .fonts import DocumentFonts

#: The event every window of the document is sent as a Get goes on: ``{family, source, state, done, total, code?}``.
EVENT = "fonts_getting"


# The history lines of a Get (D1802, board panel D), without the person the history names before them. Like every
# step's summary they are English whatever the page's language (D1060), so they are templates, not catalogue entries.
GOT_ONE = "got {font} from {source} for {server}"
GOT_FROM_ONE_SOURCE = "got {n} fonts from {source} for {server}: {fonts}"
GOT_FROM_SOURCES = "got {n} fonts for {server}: {by_source}"
FROM_SOURCE = "{fonts} from {source}"


def got_summary(got: Sequence[tuple[str, str]], server: str) -> str:
    """The history line of a Get, in the order the fonts were asked for: "got Lato from Google Fonts for Studio
    server"; several from one font source, "got 3 fonts from Google Fonts for Studio server: Lato, Roboto and Lora";
    from several, by source: "got 3 fonts for Studio server: Lato and Lora from Google Fonts, Liberation Serif from the
    Liberation fonts"."""
    by_source: dict[str, list[str]] = {}
    for family, source in got:
        by_source.setdefault(source, []).append(family)
    if len(got) == 1:
        ((family, source),) = got
        return GOT_ONE.format(font=family, source=source, server=server)
    if len(by_source) == 1:
        ((source, families),) = by_source.items()
        return GOT_FROM_ONE_SOURCE.format(n=len(got), source=source, server=server, fonts=listed_in_english(families))
    said = ", ".join(FROM_SOURCE.format(fonts=listed_in_english(f), source=s) for s, f in by_source.items())
    return GOT_FROM_SOURCES.format(n=len(got), server=server, by_source=said)


def _tell(ctx: Context, asked: str, family: SourceFamily, state: str, done: int, code: str | None = None) -> None:
    data: dict[str, Any] = {
        "family": asked,
        "source": family.source.name,
        "state": state,
        "done": done,
        "total": family.download_size,
    }
    if code is not None:
        data["code"] = code
    ctx.broadcast({"event": EVENT, "data": data})


async def get_fonts(
    ctx: Context,
    fonts: DocumentFonts,
    getter: FontGetter,
    wanted: Sequence[tuple[str, SourceFamily]],
    server: str,
    base: Any,
) -> dict:
    """Get every family of ``wanted`` (the family as the styles name it, and what a font source has of it) at once,
    then pin those got in one step: ``{revision, got: [family...], failed: [{family, code}]}``. A family that cannot be
    got changes nothing and does not stop the others (edge case 20)."""
    got: list[tuple[str, SourceFamily]] = []
    failed: list[dict] = []

    async def one(asked: str, family: SourceFamily) -> None:
        try:
            await getter.get(family, lambda state, done, _total: _tell(ctx, asked, family, state, done), ctx.document)
        except GetRefused as refused:
            failed.append({"family": asked, "code": refused.code})
            _tell(ctx, asked, family, "failed", 0, refused.code)
        else:
            got.append((asked, family))

    await asyncio.gather(*(one(asked, family) for asked, family in wanted))
    order = [asked for asked, _ in wanted]
    got.sort(key=lambda item: order.index(item[0]))
    failed.sort(key=lambda item: order.index(item["family"]))
    try:
        step = fonts.got_step(ctx.document.model, [(asked, f.source.name) for asked, f in got], server)
        if step is not None:
            ctx.document.execute(step, author=ctx.user, base=base)
    finally:  # the font is on the server whatever became of the step: no row stays "Getting…"
        for asked, family in got:
            _tell(ctx, asked, family, "done", family.download_size)
    revision = ctx.document.revision
    return {
        "revision": None if revision is None else revision.to_data(),
        "got": [asked for asked, _ in got],
        "failed": failed,
    }
