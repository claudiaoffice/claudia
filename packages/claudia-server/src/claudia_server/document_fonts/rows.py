"""The lines of Format ▸ Style ▸ Fonts… (D1042, D1051, D1055): one per family the document's styles ask for, what it
is shown with here, and the styles that use it."""

from __future__ import annotations

from collections.abc import Callable

from claudia_core import DocumentModel, FontPin, FontPins, FontUse, Import, StyleBook
from claudia_core.stand_ins import fall_backs
from claudia_fonts import SourceFamily, windows_family

from .adding import server_problem_of_file
from .here import Here, file_view
from .words import FontStatus


def rows(here: Here, model: DocumentModel) -> list[dict]:
    """A row for every family the document's styles ask for, by name (:func:`_row`), with the styles that use it
    (``used_by``, :meth:`~claudia_core.StyleBook.font_usage`), whether this server has the family (``on_server``),
    whether it stays on this server (``stays_on_server``: a font of a *This server* collection, which the document
    never keeps, D1041), why the files the document keeps of it may not go to the server (``server_problem``: one
    Windows or Office supplies, D1806; ``null`` if they may) and, for a missing font, the font of its style's list that
    it is drawn in (``stand_in``; its widths differ)."""
    pins = model.font_pins
    book: StyleBook = model.styles  # type: ignore[attr-defined]  # every app's model has styles
    usage = book.font_usage()
    found = []
    for need in model.requirements().fonts:
        row = _row(here, need.family, pins.get(need.family))
        uses = usage.get(need.family, ())
        row["used_by"] = [_use_view(book, use) for use in uses]
        server = here.server_of(need.family).files
        row["on_server"] = bool(server)
        row["stays_on_server"] = bool(server) and not any(here.may_go(f) for f in server)
        kept, _ = here.of(need.family, pins.get(need.family))
        row["server_problem"] = next(
            (why for f in kept.files if (why := server_problem_of_file(here, f)) is not None), None
        )
        if row["status"] == FontStatus.MISSING and uses:
            row["stand_in"] = _fallback(here, book, next(use.style for use in uses if use.sets))
        found.append(row)
    return found


def _row(here: Here, family: str, pin: FontPin | None) -> dict:
    """What ``family`` is shown with: `{family, status, written_with, here, stand_in, shown_with, screen_only,
    problem}`. ``written_with`` is the pinned files (``null`` if none are), ``here`` the files there are of the family,
    ``stand_in`` the family shown instead when it is not here, ``shown_with`` the files the windows draw it with (none
    for a missing font), ``screen_only`` whether those are all CFF files (``.otf``), which the screen draws and print
    cannot lay out yet, so print uses a stand-in (owner, 2026-11-30, D1056), ``problem`` why the document does not keep
    the files its imported file carried (``null`` if nothing was refused, D1049)."""
    kept, server = here.of(family, pin)
    shown = here.shown(family, pin)
    return {
        "family": family,
        "status": shown.status,
        "written_with": None if pin is None else [file_view(f) for f in pin.files],
        "here": [file_view(f) for f in (*kept.files, *server.files)],
        "stand_in": shown.stand_in,
        "shown_with": [file_view(f) for f in shown.files],
        "screen_only": bool(shown.files) and all(f.outlines == "cff" for f in shown.files),
        "problem": pin.problem if pin is not None and pin.problem else None,
    }


def _use_view(book: StyleBook, use: FontUse) -> dict:
    """A style that uses a font, as Used by lists it: whether it sets the font, else the style it inherits it from."""
    style = book.get(use.style)
    parent = None if use.sets or style.based_on is None else book.get(style.based_on).name
    return {"style": style.id, "name": style.name, "sets": use.sets, "based_on": parent}


def _fallback(here: Here, book: StyleBook, style: str) -> str | None:
    """The font a missing font is drawn in: the next family of the style's list that is here, or the font its generic
    family is shown with (D1045's stand-ins have the same widths; this one has not)."""
    if here.catalogue is None:
        return None
    return next((font for font in fall_backs(book.get(style).css["font-family"]) if here.server_of(font).files), None)


def with_came_with(found: list[dict], imported: Import | None) -> list[dict]:
    """``found`` (the rows) with ``came_with``: the name of the file the document was imported from (``imported``),
    for a kept font that file carried (the import pinned it kept, to the same files), so that Add to server… can say
    where it came from."""
    carried = FontPins.from_state(imported.state) if imported is not None else FontPins()
    for row in found:
        pin = carried.get(row["family"])
        pinned = {f["sha256"] for f in row["written_with"] or ()}
        came = row["status"] == FontStatus.KEPT and pin is not None and pin.kept and pin.hashes == pinned
        row["came_with"] = imported.name if came and imported is not None else None
    return found


def with_sources(
    found: list[dict], find: Callable[[str], SourceFamily | None], fits: Callable[[SourceFamily], bool]
) -> list[dict]:
    """``found`` (the rows) with what Get offers (D1800): ``source``, the name of the font source a *Stand-in* or
    *Missing* row's family would be got from (``find`` says which, ``None`` while the server gets no fonts), and
    ``source_size``, the bytes it downloads; both ``None`` on any other row, and on a row whose family a Get may not
    download (``fits``: 64 MB, 16 MB a download, D1803), which says it in ``too_large``, the bytes it would download
    (edge case 19). ``windows_family``: whether the family is one Windows or Office supplies, which no font source has
    (D1806)."""
    for row in found:
        family = find(row["family"]) if row["status"] in (FontStatus.STAND_IN, FontStatus.MISSING) else None
        offered = family if family is not None and fits(family) else None
        row["source"] = None if offered is None else offered.source.name
        row["source_size"] = None if offered is None else offered.download_size
        row["too_large"] = family.download_size if family is not None and offered is None else None
        row["windows_family"] = windows_family(row["family"])
    return found
