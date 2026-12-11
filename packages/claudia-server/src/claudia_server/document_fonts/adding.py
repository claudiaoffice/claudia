"""Add font… and Add to server… (D1056–D1058): the check of a file a person brings for a family, the files held for
the second step, and what goes to the server."""

from __future__ import annotations

import hashlib
from collections.abc import Iterable
from dataclasses import dataclass

from claudia_core import MAX_KEPT_FONTS_BYTES, DocumentModel, Refusal
from claudia_fonts import FontFile, comes_with_windows

from .here import Here
from .keeping import Look, look, room
from .words import MAY_GO_TO_SERVER, FontStatus, Problem, ServerProblem, may_go_to


@dataclass(frozen=True)
class Checked:
    """A file Add font… checked: the name it came with, its bytes and what it is."""

    name: str
    data: bytes
    look: Look


@dataclass(frozen=True)
class ToServer:
    """What goes to the server for a family, as the document names it: each file as (name, bytes), and their hashes."""

    family: str
    files: list[tuple[str, bytes]]
    hashes: tuple[str, ...]


class Held:
    """The files Add font… checked for an open document, by hash, oldest first, kept for the second step: at most as
    much as a document may keep, the oldest going first."""

    def __init__(self) -> None:
        self._files: dict[str, Checked] = {}
        self._bytes = 0

    def hold(self, digest: str, checked: Checked) -> None:
        self.let_go((digest,))
        self._files[digest] = checked
        self._bytes += len(checked.data)
        while self._bytes > MAX_KEPT_FONTS_BYTES:
            self.let_go((next(iter(self._files)),))

    def get(self, digest: object) -> Checked | None:
        return self._files.get(digest) if isinstance(digest, str) else None

    def let_go(self, digests: Iterable[str]) -> None:
        for digest in digests:
            gone = self._files.pop(digest, None)
            if gone is not None:
                self._bytes -= len(gone.data)


def _problem_for(family: str, seen: Look, digest: str, size: int, here: Here, left: int) -> Problem | None:
    """Why a file (``seen``, its hash and size) cannot be kept for ``family`` in a document with ``left`` bytes of room,
    ``None`` if it can."""
    if seen.family is not None and seen.family.casefold() != family.casefold():
        return Problem.OTHER_FAMILY
    if seen.problem is None and digest not in here.kept and size > left:
        return Problem.DOCUMENT_FULL
    return seen.problem


def check(here: Here, held: Held, family: str, name: str, data: bytes) -> dict:
    """Add font…'s check of one file for ``family`` (D1056): `{sha256, name, size, family, style, weight, italic,
    outlines, axes, problem, server_problem, may_go_to}`; ``problem`` is ``None`` when the document may keep it, else
    why not; ``server_problem`` why it may not go to the server although the document may keep it (D1806), or
    ``None``; ``may_go_to`` where it may go (``words.may_go_to``). Changes nothing: a font of ``family`` is only held a
    while, for the second step."""
    seen = look(data)
    digest = hashlib.sha256(data).hexdigest()
    problem = _problem_for(family, seen, digest, len(data), here, room(here.kept))
    server_problem = server_problem_of(seen.family, data) if seen.font is not None else None
    if problem in MAY_GO_TO_SERVER:
        held.hold(digest, Checked(name, data, seen))
    font = seen.font
    return {
        "sha256": digest,
        "name": name,
        "size": len(data),
        "family": seen.family,
        "style": seen.style,
        "weight": None if font is None else font.weight,
        "italic": None if font is None else font.italic,
        "outlines": None if font is None else font.outlines,
        "axes": [] if font is None else [axis.to_data() for axis in font.axes],
        "problem": problem,
        "server_problem": server_problem,
        "may_go_to": may_go_to(problem, server_problem),
    }


def server_problem_of(family: str | None, data: bytes) -> ServerProblem | None:
    """Why a font a document may keep may not go to the server (D1806), ``None`` if it may."""
    return ServerProblem.COMES_WITH_WINDOWS if family and comes_with_windows(family, data) else None


#: The answers of :func:`server_problem_of_file` by hash: a file's bytes never change under its hash, so each is read
#: once, not at every ``fonts_in_document``. Bounded: the oldest answer goes first.
_BY_HASH: dict[str, ServerProblem | None] = {}
_BY_HASH_SIZE = 4096


def server_problem_of_file(here: Here, font: FontFile) -> ServerProblem | None:
    """:func:`server_problem_of` for a file here, read once per hash."""
    if font.sha256 not in _BY_HASH:
        if len(_BY_HASH) >= _BY_HASH_SIZE:
            del _BY_HASH[next(iter(_BY_HASH))]
        _BY_HASH[font.sha256] = server_problem_of(font.family, here.data(font))
    return _BY_HASH[font.sha256]


def any_file_from_windows(going: ToServer) -> bool:
    """Whether any file that would go to the server is one Windows or Office supplies: then none goes (D1806)."""
    return any(server_problem_of(going.family, data) is not None for _, data in going.files)


def chosen(
    here: Here, held: Held, family: str, hashes: Iterable[object], allowed: frozenset[Problem | None]
) -> dict[str, Checked]:
    """The files Add font… checked for ``family``, by hash, all of them passing the check again with a problem in
    ``allowed``; :class:`Refusal` otherwise (nothing is added in part)."""
    left, found = room(here.kept), {}
    for digest in dict.fromkeys(hashes):
        checked = held.get(digest)
        if checked is None:
            raise Refusal("a font file is no longer held; choose it again")
        size = len(checked.data)
        if _problem_for(family, checked.look, str(digest), size, here, left) not in allowed:
            raise Refusal("“{file}” cannot be added; check it again", file=checked.name)
        left -= size
        found[str(digest)] = checked
    if not found:
        raise Refusal("choose a font file first")
    return found


def checked_to_server(here: Here, held: Held, family: str, hashes: Iterable[object]) -> ToServer:
    """:func:`chosen` for the server: a font the document has no room for may go there (D1057)."""
    going = chosen(here, held, family, hashes, MAY_GO_TO_SERVER)
    return ToServer(family, [(c.name, c.data) for c in going.values()], tuple(going))


def kept_to_server(here: Here, model: DocumentModel, family: str) -> ToServer:
    """The files the document keeps of ``family``, for Add to server… (D1058)."""
    pin = model.font_pins.get(family)
    if pin is None or here.shown(pin.family, pin).status != FontStatus.KEPT:
        raise Refusal("“{family}” is not kept in this document", family=family)
    hashes = tuple(sorted(pin.hashes))
    files = [(_file_name(here.kept_files[digest]), here.kept[digest]) for digest in hashes]
    return ToServer(pin.family, files, hashes)


def not_here(here: Here, model: DocumentModel, family: str) -> str:
    """``family`` as the styles name it, when it is missing or shown in a stand-in: what Add font… is for."""
    pins = model.font_pins
    for need in model.requirements().fonts:
        same = need.family.casefold() == family.casefold()
        if same and here.shown(need.family, pins.get(need.family)).status in (FontStatus.STAND_IN, FontStatus.MISSING):
            return need.family
    raise Refusal("“{family}” is not missing here; Add font… is for a font that is not here", family=family)


def _file_name(font: FontFile) -> str:
    """A name for a file the document keeps, as the server's folder gets it: "Segoe UI Bold.ttf"."""
    return f"{font.family} {font.style}{'.otf' if font.outlines == 'cff' else '.ttf'}"
