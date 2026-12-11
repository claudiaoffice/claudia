"""The methods of a window's glasses in composes (E17.6, E17.3; D1840, D1841, D1842, D1857).

Each is about the asking window alone: which glasses it wears, the alternatives of one of its glosses, a gloss it
dismissed. Nothing here changes the document or reaches another window; taking an alternative is her ordinary edit
(``edit_text``), not a method of the glasses.

**Where it is kept (D1857).** An owner or editor whose window holds the key to her private notes keeps which glasses
she wears and what she dismissed there (``WornGlasses`` in her scrapbook's record), so they follow her to every
client: ``glasses`` answers them when her window opens, ``glasses_wear`` and ``gloss_dismiss`` keep them. A viewer, a
window without the key, or a server whose store keeps no private notes keeps them in the browser: ``glasses`` says
``"kept": "browser"`` and the window sends what it keeps with ``glasses_wear``. A dismissal whose words changed has
lapsed and is dropped; taking a pair of glasses off drops what was dismissed with it (D1842).

``glasses_wear`` answers the glosses of the whole text for the glasses it puts on; after that the window is sent a
``glosses`` event for every paragraph whose glosses change for it (``glasses.GlassesDesk``).
"""

from __future__ import annotations

import asyncio
from collections.abc import Iterable

from claudia_core import WornGlasses
from claudia_document_file.slots import PrivateNotesKey

from ...glasses import KNOWN_GLASSES, GlassesDesk, dismissal_of
from ...i18n import msg
from ...private_notes import PrivateNotesStore
from ...protocol import Context, Effect, Later, MethodTable, RequestError

__all__ = ["add_glasses_methods"]

Dismissal = tuple[str, str, int, int, str]
_FIELDS = ("glasses", "paragraph", "start", "end", "words")


def _desk(ctx: Context) -> GlassesDesk:
    if not isinstance(ctx.glasses, GlassesDesk) or ctx.window is None:
        raise RequestError("unavailable", msg("no glasses read this document"))
    if ctx.account.is_ai:
        raise RequestError("forbidden", msg("glasses are for people, not the ai"))
    return ctx.glasses


def _names(value: object) -> list[str]:
    names = value if isinstance(value, list) else []
    unknown = [n for n in names if not isinstance(n, str) or n not in KNOWN_GLASSES]
    if unknown:
        said = ", ".join(map(str, unknown))
        raise RequestError("invalid", msg("these glasses are not known here: {names}", names=said))
    return [n for n in names if isinstance(n, str)]


def _kept(ctx: Context) -> tuple[PrivateNotesStore, PrivateNotesKey] | None:
    """Her private notes, when what she wears is kept there (D1857); ``None``: her browser keeps it."""
    if not isinstance(ctx.directory, PrivateNotesStore) or ctx.private is None or not ctx.account.can_write:
        return None
    return ctx.directory, ctx.private


def _as_data(dismissed: Iterable[Dismissal]) -> list[dict]:
    return [dict(zip(_FIELDS, d, strict=True)) for d in dismissed]


async def _keep(ctx: Context, on: list[str], dismissed: list[Dismissal]) -> None:
    """Keep what she wears in her private notes, if they keep it."""
    kept = _kept(ctx)
    if kept is None:
        return
    store, key = kept
    worn = WornGlasses(tuple(sorted(on)), tuple(dismissed))
    await asyncio.to_thread(store.change_scrapbook, ctx.doc_id, key, lambda book: book.wearing(worn))


def add_glasses_methods(table: MethodTable) -> None:
    """Register the glasses methods on ``table``."""

    @table.method("glasses", late=True, effect=Effect.READ)
    def glasses(ctx: Context) -> Later:
        """Which glasses she wears in this document and what she dismissed (D1857), where that is kept
        (``document``: her private notes; ``browser``: the window keeps it), and the glasses the server has. A window
        opening puts on what this answers with ``glasses_wear``."""
        desk = _desk(ctx)

        async def work() -> dict:
            kept = _kept(ctx)
            if kept is None:
                on, dismissed, where = sorted(desk.wearing(ctx.window)), [], "browser"
            else:
                store, key = kept
                worn = (await asyncio.to_thread(store.scrapbook, ctx.doc_id, key)).glasses
                on = [n for n in worn.on if n in KNOWN_GLASSES]
                dismissed, where = desk.standing(d for d in worn.dismissed if d[0] in on), "document"
            return {"on": on, "dismissed": _as_data(dismissed), "kept": where, "known": sorted(KNOWN_GLASSES)}

        return Later(work())

    @table.method("glasses_wear", "on:list dismissed:list?", late=True, effect=Effect.PRIVATE)
    def glasses_wear(ctx: Context, on: list, dismissed: list | None = None) -> Later:
        """Wear the glasses ``on`` from now (an empty list takes them all off), with the glosses already dismissed
        (``glasses``, ``paragraph``, ``start``, ``end``, ``words``). Answers the glosses of the whole text, one entry
        per paragraph with any (``paragraph``, ``text``, ``glosses``); offsets are code points of ``text``. What she
        wears is kept in her private notes when they keep it (D1857); a pair taken off loses its dismissals."""
        desk = _desk(ctx)
        names = _names(on)
        keys = [k for k in (dismissal_of(d) for d in dismissed or []) if k is not None and k[0] in names]

        async def work() -> dict:
            standing = desk.standing(keys)
            paragraphs = await desk.wear(ctx.window, names, standing)
            await _keep(ctx, names, standing)
            return {"on": sorted(desk.wearing(ctx.window)), "paragraphs": paragraphs}

        return Later(work())

    @table.method("gloss_alternatives", "paragraph:str start:int end:int glasses:str?", late=True, effect=Effect.READ)
    def gloss_alternatives(ctx: Context, paragraph: str, start: int, end: int, glasses: str | None = None) -> Later:
        """The alternatives of this window's gloss at ``start``–``end`` (code points) of ``paragraph``, best first,
        worked out now (D1841). A viewer is offered none to take (D1840)."""
        desk = _desk(ctx)

        async def work() -> dict:
            if not ctx.account.can_write:
                return {"alternatives": []}
            return {"alternatives": await desk.alternatives(paragraph, start, end, glasses or "spelling")}

        return Later(work())

    @table.method(
        "gloss_dismiss", "paragraph:str start:int end:int words:text glasses:str?", late=True, effect=Effect.PRIVATE
    )
    def gloss_dismiss(
        ctx: Context, paragraph: str, start: int, end: int, words: str, glasses: str | None = None
    ) -> Later:
        """Dismiss this window's gloss there ("Dismiss here", D1842): it stays away until the words change or she
        takes the glasses off. Kept in her private notes when they keep it; answers the dismissal (``dismissed``) for a
        window whose browser keeps it (D1857)."""
        desk = _desk(ctx)
        key = (glasses or "spelling", paragraph, start, end, words)

        async def work() -> dict:
            desk.dismiss(ctx.window, key)
            if desk.wearing(ctx.window):
                await _keep(ctx, sorted(desk.wearing(ctx.window)), desk.standing(sorted(desk.dismissed(ctx.window))))
            return {"dismissed": _as_data([key])[0]}

        return Later(work())
