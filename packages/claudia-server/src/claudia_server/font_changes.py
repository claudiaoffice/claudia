"""Changes of the server's fonts, one at a time (D1804): from the settings page (``admin_fonts``) and from a Get of a
font source (``font_getting``). Apart from both so that a document process, which may get fonts, does not load the web
server with the settings page's routes (E3.15, #705)."""

from __future__ import annotations

import threading
from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING

from claudia_core.clock import utc_now
from claudia_fonts import AddRefused, SourceFamily, add_collection

if TYPE_CHECKING:
    from .fonts import FontService

_CHANGING = threading.Lock()


def change_fonts(service: FontService, change: Callable[[], object]) -> None:
    """Make one change of the server's fonts, while no other is made, and read the catalogue again."""
    with _CHANGING:
        change()
        service.reload()


def add_got(
    service: FontService,
    family: SourceFamily,
    files: Sequence[tuple[str, bytes]],
    licence_file: tuple[str, bytes] | None,
) -> None:
    """Add ``files`` of ``family``, got from its font source, as a font collection of its own (D1804): "Lato · Google
    Fonts", its licence from the list, *Anywhere*, the source and its pinned version, got on request today; it names no
    person and no document. One change of the catalogue at a time, as the settings' own.
    :class:`~claudia_fonts.AddRefused` when the catalogue takes none of the files, or the server has no folder to add
    fonts to."""
    root = service.added_root
    if root is None:
        raise AddRefused("this server has no folder to add fonts to")
    change_fonts(
        service,
        lambda: add_collection(
            root,
            files,
            service.catalogue,
            name=f"{family.family} · {family.source.name}",
            licence=family.licence,
            redistributable=True,
            added_by="",
            added=utc_now()[:10],
            source=family.source.url,
            version=family.source.version,
            got=True,
            licence_file=licence_file,
        ),
    )
