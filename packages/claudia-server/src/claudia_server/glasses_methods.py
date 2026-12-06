"""The methods of a window's glasses in composes (E17.6, E17.3; D1840, D1841, D1857).

Each is about the asking window alone: which glasses it wears, the alternatives of one of its glosses, a gloss it
dismissed. Nothing here changes the document or reaches another window; taking an alternative is her ordinary edit
(``edit_text``), not a method of the glasses.

``glasses_wear`` answers the glosses of the whole text for the glasses it puts on; after that the window is sent a
``glosses`` event for every paragraph whose glosses change for it (``glasses.GlassesDesk``).
"""

from __future__ import annotations

from .glasses import KNOWN_GLASSES, GlassesDesk, dismissal_of
from .i18n import msg
from .protocol import Context, Later, MethodTable, RequestError

__all__ = ["add_glasses_methods"]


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


def add_glasses_methods(table: MethodTable) -> None:
    """Register the glasses methods on ``table``."""

    @table.method("glasses")
    def glasses(ctx: Context) -> dict:
        """Which glasses this window wears, and which glasses the server has (E17.6)."""
        desk = _desk(ctx)
        return {"on": sorted(desk.wearing(ctx.window)), "known": sorted(KNOWN_GLASSES)}

    @table.method("glasses_wear", "on:list dismissed:list?", late=True)
    def glasses_wear(ctx: Context, on: list, dismissed: list | None = None) -> Later:
        """Wear the glasses ``on`` from now (an empty list takes them all off), with the glosses already dismissed
        (``glasses``, ``paragraph``, ``start``, ``end``, ``words``). Answers the glosses of the whole text, one entry
        per paragraph with any (``paragraph``, ``text``, ``glosses``); offsets are code points of ``text``."""
        desk = _desk(ctx)
        names = _names(on)
        keys = [k for k in (dismissal_of(d) for d in dismissed or []) if k is not None]

        async def work() -> dict:
            paragraphs = await desk.wear(ctx.window, names, keys)
            return {"on": sorted(desk.wearing(ctx.window)), "paragraphs": paragraphs}

        return Later(work())

    @table.method("gloss_alternatives", "paragraph:str start:int end:int glasses:str?", late=True)
    def gloss_alternatives(ctx: Context, paragraph: str, start: int, end: int, glasses: str | None = None) -> Later:
        """The alternatives of this window's gloss at ``start``–``end`` (code points) of ``paragraph``, best first,
        worked out now (D1841). A viewer is offered none to take (D1840)."""
        desk = _desk(ctx)

        async def work() -> dict:
            if not ctx.account.can_write:
                return {"alternatives": []}
            return {"alternatives": await desk.alternatives(paragraph, start, end, glasses or "spelling")}

        return Later(work())

    @table.method("gloss_dismiss", "paragraph:str start:int end:int words:text glasses:str?")
    def gloss_dismiss(
        ctx: Context, paragraph: str, start: int, end: int, words: str, glasses: str | None = None
    ) -> dict:
        """Dismiss this window's gloss there ("Dismiss here", D1842): it stays away until the words change or she
        takes the glasses off. Answers what to keep of it (``dismissed``), for the window to keep where it keeps its
        glasses (D1857)."""
        desk = _desk(ctx)
        key = (glasses or "spelling", paragraph, start, end, words)
        desk.dismiss(ctx.window, key)
        names = ("glasses", "paragraph", "start", "end", "words")
        return {"dismissed": dict(zip(names, key, strict=True))}
