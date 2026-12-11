"""The fonts of one open document, brought together: :class:`DocumentFonts`."""

from __future__ import annotations

import hashlib
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import replace
from pathlib import Path
from typing import NamedTuple

from claudia_core import (
    Batch,
    Command,
    Document,
    DocumentModel,
    FontPin,
    KeepFont,
    KeepServerFonts,
    PinFonts,
    Refusal,
    WithFontPins,
)
from claudia_fonts import Catalogue, FontFile, FontProblem, read_font_data
from claudia_opc_io import EmbeddedFont

from . import adding, getting, keeping
from .here import Here, pinned
from .rows import rows as font_rows
from .words import MAY_BE_KEPT, FontStatus, Problem


class FoundFile(NamedTuple):
    """A file the document's windows draw with: what it is, and its bytes."""

    font: FontFile
    data: bytes


class DocumentFonts:
    """The server's fonts and a document's kept fonts, for one open document.

    ``catalogue`` gives the server's :class:`~claudia_fonts.Catalogue` now (``None``: a server that cannot say what it
    has); ``kept`` gives the bytes of the fonts the document keeps, by hash; ``store`` keeps font files in the
    document's file (a store that keeps none ignores them). Both are asked once per request, as an administrator may
    add a font and a person may keep one while the document is open; the kept fonts are read once per file."""

    def __init__(
        self,
        catalogue: Callable[[], Catalogue | None],
        kept: Callable[[], Mapping[str, bytes]],
        store: keeping.Store = lambda _files: None,
    ) -> None:
        self._catalogue = catalogue
        self._kept = kept
        self._store = store
        self._read: dict[str, FontFile | None] = {}
        self._held = adding.Held()

    def attach(self, document: Document) -> None:
        """Let the steps of ``document`` pin the families they first ask for (D1043)."""
        document.font_pinner = self

    @property
    def checked(self) -> bool:
        """Whether the server can say which fonts it has."""
        return self._catalogue() is not None

    def _now(self) -> Here:
        """What is where now: one look, for one request."""
        kept = self._kept()
        return Here(self._catalogue(), kept, self._kept_files(kept))

    def _kept_files(self, kept: Mapping[str, bytes]) -> list[FontFile]:
        found = []
        for digest, data in kept.items():
            if digest not in self._read:
                self._read[digest] = _describe(digest, data)
            font = self._read[digest]
            if font is not None:
                found.append(font)
        return found

    # -- pins -----------------------------------------------------------------------------------------------------
    def pins_for(self, families: tuple[str, ...]) -> tuple[FontPin, ...]:
        """A pin for each family that has files here: the document's own when it keeps the family, else the
        server's (:class:`~claudia_core.FontPinner`)."""
        return self._pins(self._now(), families, lambda family, files: pinned(family, files, kept=False))

    def kept_pins_for(self, families: tuple[str, ...]) -> tuple[FontPin, ...]:
        """:meth:`pins_for`, the document keeping the server's files too ("Also keep the fonts this server has",
        D1053)."""
        here = self._now()
        return self._pins(here, families, lambda family, files: self._keeping(here, family, files))

    @staticmethod
    def _pins(
        here: Here, families: tuple[str, ...], server_pin: Callable[[str, tuple[FontFile, ...]], FontPin]
    ) -> tuple[FontPin, ...]:
        found = []
        for family in families:
            kept = here.kept_of(family)
            if kept.files:
                found.append(pinned(family, kept.files, kept=True))
                continue
            server = here.server_of(family)
            if server.files:
                found.append(server_pin(family, server.files))
        return tuple(found)

    def _keeping(self, here: Here, family: str, files: tuple[FontFile, ...]) -> FontPin:
        """``family`` pinned to ``files``, which the document keeps (:meth:`keep`) when all of them may go where it
        goes; a pin not kept, which says why, when one is refused; a pin not kept for a font that stays on this
        server."""
        if not all(here.may_go(f) for f in files):
            return pinned(family, files, kept=False)
        refused = next((p for p in self.keep([here.data(f) for f in files]) if p is not None), None)
        return replace(pinned(family, files, kept=refused is None), problem=refused or "")

    @staticmethod
    def _to_keep(here: Here, model: DocumentModel) -> list[tuple[str, tuple[FontFile, ...]]]:
        """The families "Also keep the fonts this server has" keeps, with their files: those shown *as written* from
        the server's files, as far as they may go where the document goes."""
        pins = model.font_pins
        found = []
        for need in model.requirements().fonts:
            shown = here.shown(need.family, pins.get(need.family))
            if shown.status == FontStatus.AS_WRITTEN and all(here.may_go(f) for f in shown.files):
                found.append((need.family, shown.files))
        return found

    def keep_server(self, model: DocumentModel) -> dict:
        """ "Also keep the fonts this server has", as Fonts… shows it: `{on, cost, kept}`, whether it is on, how many
        bytes turning it on would add, and how many the document keeps of the fonts its styles ask for."""
        here = self._now()
        cost = sum(
            f.path.stat().st_size for _, files in self._to_keep(here, model) for f in files if f.sha256 not in here.kept
        )
        kept = sum(len(here.kept[digest]) for digest in keeping.carried_hashes(here, model))
        return {"on": model.font_pins.keep_server, "cost": cost, "kept": kept}

    def keep_server_on_step(self, model: DocumentModel) -> Command:
        """The step that turns "Also keep the fonts this server has" on (D1053): it keeps the server's files of the
        families asked for, and pins them kept, in the same step. (Turning it off keeps nothing new:
        ``KeepServerFonts(False)``.)"""
        here = self._now()
        pins = tuple(self._keeping(here, family, files) for family, files in self._to_keep(here, model))
        return WithFontPins((KeepServerFonts(True), PinFonts(pins))) if pins else KeepServerFonts(True)

    def use_this_version(self, model: DocumentModel, family: str) -> Command:
        """Pin a family shown in *another version* to the files here (D1054): a step of its own."""
        pins = model.font_pins
        pin = pins.get(family)
        if pin is None or self._now().shown(family, pin).status != FontStatus.OTHER_VERSION:
            raise Refusal("“{family}” is not shown in another version", family=family)
        (here,) = (self.kept_pins_for if pins.keep_server else self.pins_for)((pin.family,))
        return Batch((PinFonts((here,)),), f"{pin.family}: the version on this server is used")

    # -- what the document is shown with ----------------------------------------------------------------------------
    def rows(self, model: DocumentModel) -> list[dict]:
        """The lines of Fonts…: one for every family the document's styles ask for (``rows.rows``)."""
        return font_rows(self._now(), model)

    def font_file(self, model: DocumentModel, sha256: str) -> FoundFile | None:
        """The file with hash ``sha256``, its bytes and whether it may only stay on this server, if ``model`` pins it or
        is shown with it here (D1045), and it is here intact; ``None`` otherwise."""
        here = self._now()
        pins = model.font_pins
        wanted = {h for pin in pins for h in pin.hashes}
        for need in model.requirements().fonts:
            wanted |= {f.sha256 for f in here.shown(need.family, pins.get(need.family)).files}
        if sha256 not in wanted:
            return None
        catalogue = here.catalogue
        font = here.kept_files.get(sha256) or (catalogue.by_hash(sha256) if catalogue is not None else None)
        if font is None:
            return None
        data = here.data(font)
        if hashlib.sha256(data).hexdigest() != sha256:
            return None
        return FoundFile(font, data)

    # -- what leaves with a copy (D1044, D1059) ---------------------------------------------------------------------
    def to_carry(self, document: Document) -> frozenset[str]:
        """The kept fonts a copy of ``document`` without its history carries (D1044): those the styles ask for now. A
        font nobody asks for any more is left out; the document on the server keeps it. A font that may only stay on
        this server never leaves, whatever the document holds of it (D1059)."""
        return frozenset(keeping.carried_hashes(self._now(), document.model))

    def to_carry_with_history(self, document: Document) -> frozenset[str]:
        """:meth:`to_carry` for a copy with the history: also the fonts its checkpoints asked for, so that going back
        to one shows it as it was."""
        here = self._now()
        models = [document.model, *(document.materialize(checkpoint.marks) for checkpoint in document.checkpoints)]
        return frozenset().union(*(keeping.carried_hashes(here, model) for model in models))

    def files_of(self, hashes: Iterable[str]) -> list[bytes]:
        """The bytes of the kept fonts with these hashes (:meth:`to_carry`), for a copy that holds them itself."""
        kept = self._kept()
        return [kept[digest] for digest in sorted(hashes) if digest in kept]

    def staying_here(self) -> frozenset[str]:
        """The hashes of this server's font files that may only stay on it (D1041): a kept original that carries one
        is not changed in place, and does not leave with a copy (D1059)."""
        return self._now().staying()

    def to_embed(self, model: DocumentModel) -> list[EmbeddedFont]:
        """The kept fonts an ODF or Word export of ``model`` carries (D1044, D1048): those its styles ask for whose
        maker lets a document people edit carry them, each under the family name the styles use. A stand-in is never
        among them: it is no kept font."""
        return keeping.embedded(self._now(), model)

    # -- keeping --------------------------------------------------------------------------------------------------
    def keep(self, files: Sequence[bytes]) -> tuple[Problem | None, ...]:
        """Keep font files in the document (D1048), and say for each file why it is not kept (``None``: kept, or kept
        already). The one door for every font a document keeps: an import's and a person's."""
        return keeping.keep(self._kept(), files, self._store)

    def keep_carried(self, state: dict, fonts: Iterable[EmbeddedFont]) -> dict:
        """Keep the fonts an imported file carries, and give ``state`` with the pins of the families refused
        (``keeping.keep_carried``, D1049)."""
        return keeping.keep_carried(self._catalogue(), self.keep, state, fonts)

    # -- Add font… and Add to server… (D1056–D1058) ---------------------------------------------------------------
    def check(self, family: str, name: str, data: bytes) -> dict:
        """Add font…'s check of one file for ``family`` (D1056), which changes nothing (``adding.check``); a file
        that may go somewhere is held a while for the second step (:meth:`keep_step`, :meth:`checked_to_server`)."""
        return adding.check(self._now(), self._held, family, name, data)

    def keep_step(self, model: DocumentModel, family: str, hashes: Iterable[object]) -> Command:
        """Add font… ▸ Only to this document (D1056): keep the checked files in the document, and the step that pins
        the family to every file of it the document keeps (:class:`~claudia_core.KeepFont`). Nothing is kept unless
        all of them may be."""
        here = self._now()
        family = adding.not_here(here, model, family)
        going = adding.chosen(here, self._held, family, hashes, MAY_BE_KEPT)
        if any(problem is not None for problem in self.keep([checked.data for checked in going.values()])):
            raise Refusal("“{family}” cannot be kept in the document; check the files again", family=family)
        self._held.let_go(going)
        return KeepFont(pinned(family, self._now().kept_of(family).files, kept=True))

    def checked_to_server(self, model: DocumentModel, family: str, hashes: Iterable[object]) -> adding.ToServer:
        """The files Add font… checked (``hashes``) for a family that is not here, to add to the server (D1057)."""
        here = self._now()
        return adding.checked_to_server(here, self._held, adding.not_here(here, model, family), hashes)

    def kept_to_server(self, model: DocumentModel, family: str) -> adding.ToServer:
        """The files the document keeps of ``family``, to add to the server (Add to server…, D1058)."""
        return adding.kept_to_server(self._now(), model, family)

    # -- Get (D1800, D1802) -------------------------------------------------------------------------------------------
    def to_get(self, model: DocumentModel, family: str) -> str:
        """``family`` as the styles name it, when a Get may be for it (D1800, D1802): a *Missing* or *Stand-in* row,
        pinned or not (a pinned family whose files are not here may be got), or an *As written* row without a pin, as
        when another document got the family since the page looked. :class:`~claudia_core.Refusal` for a family no style
        asks for, a *Kept* or *Other version* row, and one *As written* that the document pins: getting cannot bring
        back the file it was written with, and there is nothing to get."""
        here = self._now()
        need = next((n for n in model.requirements().fonts if n.family.casefold() == family.casefold()), None)
        if need is None:
            raise Refusal("“{family}” is not a font this document asks for", family=family)
        pin = model.font_pins.get(need.family)
        status = here.shown(need.family, pin).status
        unpinned_here = status == FontStatus.AS_WRITTEN and pin is None
        if status not in (FontStatus.STAND_IN, FontStatus.MISSING) and not unpinned_here:
            raise Refusal("“{family}” is not missing here, so there is nothing to get", family=need.family)
        return need.family

    def got_step(self, model: DocumentModel, got: Sequence[tuple[str, str]], server: str) -> Command | None:
        """After a Get: the step that pins each family of ``got`` (the family as the styles name it, and the font source
        it came from) to the server's files of the family the source answered for (a style-linked "Open Sans Light" to
        Open Sans, D1800), as "Also keep the fonts this server has" says, in one history line
        (``getting.got_summary``); the author is the person who pressed Get. A family already pinned so (another window
        of the document got it a moment ago) is left out; ``None`` when nothing is left. Undo takes the pins back; the
        server keeps the fonts (D1802)."""
        here = self._now()
        on_server = tuple(family for family, _ in got if here.server_of(family).files)
        pins = (self.kept_pins_for if model.font_pins.keep_server else self.pins_for)(on_server)
        fresh = [pin for pin in pins if model.font_pins.get(pin.family) != pin]
        if not fresh:
            return None
        sources = dict(got)
        named = [(pin.family, sources[pin.family]) for pin in fresh]
        return Batch((PinFonts(tuple(fresh)),), getting.got_summary(named, server))

    def on_server_step(self, going: adding.ToServer, server: str) -> Command:
        """After ``going`` went to the server: the step that pins its family to the server's files, not kept, whose
        history line says where it went ("Segoe UI was added to Studio server"); the author is the person, never the
        administrator who signed in (D1057)."""
        self._held.let_go(going.hashes)
        files = self._now().server_of(going.family).files
        if not files:
            raise Refusal("“{family}” is not on this server", family=going.family)
        return Batch((PinFonts((pinned(going.family, files, kept=False),)),), f"{going.family} was added to {server}")


def _describe(digest: str, data: bytes) -> FontFile | None:
    """A file the document keeps, read; ``None`` when it is not what its hash says or no font."""
    if hashlib.sha256(data).hexdigest() != digest:
        return None
    try:
        return read_font_data(data, Path(f"{digest}.ttf"), keeping.KEPT)
    except FontProblem:
        return None
