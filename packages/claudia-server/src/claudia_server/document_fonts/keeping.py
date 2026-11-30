"""What a document may keep of fonts, and which of its kept fonts go with a copy of it (D1044, D1048, D1049, D1059)."""

from __future__ import annotations

import hashlib
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from claudia_core import MAX_KEPT_FONT_BYTES, MAX_KEPT_FONTS_BYTES, DocumentModel, FontPin, FontPins, PinnedFile
from claudia_fonts import Catalogue, FontFile, FontProblem, embedding_rights, read_font_data
from claudia_fonts.collection import CollectionRecord
from claudia_opc_io import EmbeddedFont

from .here import Here
from .words import Problem

#: Where a font a document keeps comes from, for :func:`claudia_fonts.read_font_data`: the document, and nowhere else.
KEPT = CollectionRecord("This document", "", redistributable=False)
#: What a font's maker must allow for a document people edit to carry it (OS/2 ``fsType``, D1048).
_EDITABLE = frozenset({"installable", "editable"})

#: Keeps font files in the document's file (a store that keeps none ignores them).
Store = Callable[[list[bytes]], object]


@dataclass(frozen=True)
class Look:
    """What a font file is, as far as it can be read, and why a document may not keep it (``None``: it may)."""

    font: FontFile | None
    family: str | None
    style: str | None
    rights: str | None
    problem: Problem | None


def look(data: bytes) -> Look:
    """Read a font file a document is given (D1048). The size comes first: a file that is too large is not read."""
    if len(data) > MAX_KEPT_FONT_BYTES:
        return Look(None, None, None, None, Problem.TOO_LARGE)
    try:
        font = read_font_data(data, Path("kept.ttf"), KEPT)
    except FontProblem as problem:
        if problem.code == Problem.FORBIDS_EMBEDDING:
            return Look(None, problem.family, problem.style, "restricted", Problem.FORBIDS_EMBEDDING)
        return Look(None, None, None, None, Problem.UNREADABLE)
    rights = embedding_rights(data)
    return Look(font, font.family, font.style, rights, None if rights in _EDITABLE else Problem.PREVIEW_AND_PRINT)


def room(kept: Mapping[str, bytes]) -> int:
    """How many bytes of fonts a document that keeps ``kept`` may still keep."""
    return MAX_KEPT_FONTS_BYTES - sum(len(data) for data in kept.values())


def keep(kept: Mapping[str, bytes], files: Sequence[bytes], store: Store) -> tuple[Problem | None, ...]:
    """Keep font files in a document that keeps ``kept`` (D1048), and say for each file why it is not kept (``None``:
    kept, or kept already)."""
    left = room(kept)
    problems: list[Problem | None] = []
    taken: dict[str, bytes] = {}
    for data in files:
        digest = hashlib.sha256(data).hexdigest()
        if digest in kept or digest in taken:
            problems.append(None)
            continue
        problem = look(data).problem
        if problem is None and len(data) > left:
            problem = Problem.DOCUMENT_FULL
        if problem is None:
            taken[digest], left = data, left - len(data)
        problems.append(problem)
    if taken:
        store(list(taken.values()))
    return tuple(problems)


def keep_carried(
    catalogue: Catalogue | None,
    keeping: Callable[[Sequence[bytes]], tuple[Problem | None, ...]],
    state: dict,
    fonts: Iterable[EmbeddedFont],
) -> dict:
    """Keep (with ``keeping``) the fonts an imported file carries, but not those of a family the server has (it is
    shown *as written* from the server's files), and give ``state`` (what the import loads) with a pin for each family
    none of whose files could be kept: a pin to the files it came with that says why (D1049), so Fonts… can tell."""
    wanted = [f for f in fonts if catalogue is None or not catalogue.fonts_of(f.family)]
    whole = [f for f in wanted if not f.subsetted]
    kept_problems = iter(keeping([f.data for f in whole]))
    problems = [Problem.SUBSETTED if f.subsetted else next(kept_problems) for f in wanted]
    kept_families = {f.family.casefold() for f, problem in zip(wanted, problems, strict=True) if problem is None}
    refused: dict[str, list[tuple[EmbeddedFont, Problem]]] = {}
    for font, problem in zip(wanted, problems, strict=True):
        if problem is not None and font.family.casefold() not in kept_families:
            refused.setdefault(font.family, []).append((font, problem))
    if not refused:
        return state
    pins = FontPins.from_state(state)
    for family, files in refused.items():
        pinned = tuple(PinnedFile(hashlib.sha256(f.data).hexdigest(), f.style, f.weight, f.italic) for f, _ in files)
        pins.set(FontPin(family, pinned, problem=files[0][1]))
    return {**state, **pins.state()}


def carried_hashes(here: Here, model: DocumentModel) -> set[str]:
    """The kept fonts the styles of ``model`` ask for: the files of a kept pin, or the document's own of an unpinned
    family; never a file of a *This server* collection (D1059)."""
    pins = model.font_pins
    carried: set[str] = set()
    for need in model.requirements().fonts:
        pin = pins.get(need.family)
        kept = here.of(need.family, pin)[0].hashes
        carried |= kept & pin.hashes if pin is not None else kept
    return {digest for digest in carried if not here.stays_here(digest)}


def embedded(here: Here, model: DocumentModel) -> list[EmbeddedFont]:
    """The kept fonts an ODF or Word export of ``model`` carries (D1044, D1048): those its styles ask for whose maker
    lets a document people edit carry them, each under the family name the styles use."""
    wanted = carried_hashes(here, model)
    return [
        EmbeddedFont(need.family, font.style, font.weight, font.italic, here.kept[font.sha256])
        for need in model.requirements().fonts
        for font in here.kept_of(need.family).files
        if font.sha256 in wanted and embedding_rights(here.kept[font.sha256]) in _EDITABLE
    ]
