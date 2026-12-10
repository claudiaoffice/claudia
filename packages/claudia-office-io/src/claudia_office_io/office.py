"""One office format -- docx, odt, xlsx, ods, pptx or odp -- behind one small interface (E3.17, D1820).

:class:`OfficeFormat` is all a caller needs: :meth:`~OfficeFormat.read` makes a model of a file, :meth:`~OfficeFormat.
write` makes a file of a model, :meth:`~OfficeFormat.fonts_in` says which fonts a file carries. Whether the kept
original is changed in place or a new file is written, the fonts the file carries and what it says it does not hold
are decided inside :meth:`~OfficeFormat.write`, the same way for every format: :class:`FormatTemplate` holds those
rules once, and each format fills in the few steps that are its own (D1821).

Everything a write needs travels in an :class:`ExportJob` of plain values, so a worker process can make the file
while the server goes on answering (D1822)."""

from __future__ import annotations

import hashlib
import logging
from abc import ABC, abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Protocol

from claudia_core import DocumentModel
from claudia_core.raster import Rasterise
from claudia_opc_io import EmbeddedFont

from .info import DocumentInfo
from .losses import Loss, LossLog

log = logging.getLogger("claudia_office_io")

#: The code of the loss that says a kept original was not changed in place but written anew, with the reason.
NOT_PATCHED = "not-patched"
#: Why a kept original is written anew when it is not the file that was imported.
NOT_THE_KEPT_FILE = "the kept file is missing"
#: Why a kept original is written anew when it carries a font that may only stay on this server (D1059).
STAYS_HERE = "the kept file carries a font that may only stay on this server"


@dataclass(frozen=True)
class Kept:
    """The file a document was imported from and kept (D441): its bytes, the state it was read as, and the SHA-256 it
    had when it was imported."""

    original: bytes
    baseline: Mapping[str, Any]
    sha256: str


@dataclass(frozen=True)
class ExportJob:
    """Everything a file is made of, as plain values: the document's ``state`` (``serialize()``) at ``revision``, what
    it says about itself (``info``), the kept ``fonts`` the file is to carry, the hashes of the fonts that may only stay
    on this server (``stays_here``), what draws an SVG picture as a PNG (``rasterise``), the ``kept`` original if there
    is one and may be changed, ``not_patched`` (a reason the original is not to be changed this time) and the
    ``options`` of the app (composes' ``TextOptions``)."""

    state: Mapping[str, Any]
    revision: str | None = None
    info: DocumentInfo = field(default_factory=DocumentInfo)
    fonts: tuple[EmbeddedFont, ...] = ()
    stays_here: frozenset[str] = frozenset()
    rasterise: Rasterise | None = None
    kept: Kept | None = None
    not_patched: str = ""
    options: Any = None


@dataclass(frozen=True)
class Exported:
    """A file made by :meth:`OfficeFormat.write`: its bytes, what it does not hold, whether it is the kept original
    changed in place, and the revision of the document it shows."""

    data: bytes
    losses: tuple[Loss, ...]
    patched: bool = False
    revision: str | None = None


@dataclass(frozen=True)
class Reading:
    """A file read by :meth:`OfficeFormat.read`: the model, what of the file it does not show, and the fonts the file
    carries."""

    model: DocumentModel
    losses: tuple[Loss, ...]
    fonts: tuple[EmbeddedFont, ...]


class OfficeFormat(Protocol):
    """A file format of another program that one app reads and writes. ``name`` is its short name (``"docx"``,
    ``"odt"``, ``"xlsx"``, ``"ods"``, ``"pptx"`` or ``"odp"``), ``app`` the app whose documents it holds
    (``"composes"``, ``"computes"`` or ``"creates"``), ``content_type`` its media type."""

    name: str
    app: str
    content_type: str

    def read(self, data: bytes) -> Reading:
        """A model of the file ``data``, what of it the model does not show, and the fonts it carries."""
        ...

    def write(self, job: ExportJob) -> Exported:
        """The file of ``job``: the kept original changed in place when there is one that may be, else a new file;
        either carries ``job.fonts`` where the format can, and says what it does not hold of the document."""
        ...

    def fonts_in(self, data: bytes) -> tuple[EmbeddedFont, ...]:
        """The fonts the file ``data`` carries (none for a format that carries none)."""
        ...


class FormatTemplate[M: DocumentModel](ABC):
    """The rules every format follows, written once (D1821). A format names its ``model`` and fills in reading, writing
    a new file, changing the kept original in place, and what a new file loses; carrying fonts is optional.

    What a file says it does not hold is the same rule for both ways of making it (A3): a new file says what
    ``_export_losses`` says of the document. The kept original changed in place keeps whatever it held that the
    model does not show, so it says only what the edits since the import added to that: what the patch itself could
    not keep, what changed in a part the patch has no place for (``_unwritten``), and of what a new file would lose,
    as much as the document loses now beyond what it lost as it was imported."""

    name: str
    app: str
    content_type: str
    model: type[M]

    # -- the interface ----------------------------------------------------------------------------------------------
    def read(self, data: bytes) -> Reading:
        """A model of the file ``data``, what of it the model does not show, and the fonts it carries, from one
        unpacking of the file (PERF-18, PERF-24)."""
        return self._read(data)

    def write(self, job: ExportJob) -> Exported:
        """The file of ``job``: the kept original changed in place when there is one that may be, else a new file
        (whose losses then say why, ``not-patched``); either carries ``job.fonts`` where the format can."""
        current = self.model.restore(dict(job.state))
        if job.kept is None or job.not_patched:
            made = self._anew(current, job, job.not_patched if job.kept is not None else "")
        else:
            made = self._patched(current, job, job.kept)
        data = self._embed(made.data, job.fonts) if job.fonts else made.data
        return Exported(data, made.losses, made.patched, job.revision)

    def fonts_in(self, data: bytes) -> tuple[EmbeddedFont, ...]:
        """The fonts the file ``data`` carries: none, for a format whose fonts are not read (Excel, PowerPoint)."""
        return ()

    # -- what each format fills in -----------------------------------------------------------------------------------
    @abstractmethod
    def _read(self, data: bytes) -> Reading:
        """The model of ``data``, what of the file it does not show and the fonts it carries (none, for a format whose
        fonts are not read), all from one unpacking of the file."""

    @abstractmethod
    def _fresh(self, model: M, job: ExportJob) -> bytes:
        """A new file of ``model``."""

    @abstractmethod
    def _export_losses(self, model: M, job: ExportJob) -> tuple[Loss, ...]:
        """What a new file of ``model`` does not hold."""

    @abstractmethod
    def _patch(self, original: bytes, baseline: M, current: M, job: ExportJob, losses: LossLog) -> bytes:
        """``original`` with the edits from ``baseline`` to ``current`` changed in place, noting in ``losses`` what the
        patch itself could not keep; any exception means "write a new file"."""

    @abstractmethod
    def _unwritten(self, current: M, baseline: M) -> tuple[Loss, ...]:
        """What changed from ``baseline`` to ``current`` in a part the patch has no place for."""

    def _embed(self, data: bytes, fonts: tuple[EmbeddedFont, ...]) -> bytes:
        """``data`` carrying ``fonts``; a format that carries no fonts gives it back as it is."""
        return data

    # -- the rules -------------------------------------------------------------------------------------------------
    def _patched(self, current: M, job: ExportJob, kept: Kept) -> Exported:
        if hashlib.sha256(kept.original).hexdigest() != kept.sha256:
            return self._anew(current, job, NOT_THE_KEPT_FILE)
        if job.stays_here and any(
            hashlib.sha256(font.data).hexdigest() in job.stays_here for font in self.fonts_in(kept.original)
        ):
            return self._anew(current, job, STAYS_HERE)
        try:  # the original, read as it was imported, changed in place, and what the edits lost (A3)
            baseline, found = self.model.restore(dict(kept.baseline)), LossLog()
            data = self._patch(kept.original, baseline, current, job, found)
            added = _beyond(self._export_losses(current, job), self._export_losses(baseline, job))
            losses = _merged(found.result(), self._unwritten(current, baseline), added)
        except Exception as exc:  # noqa: BLE001 - every writer has its own reasons; any failure means "write anew"
            log.info("cannot change the kept %s in place: %s", self.name, exc)
            return self._anew(current, job, str(exc))
        return Exported(data, losses, patched=True)

    def _anew(self, current: M, job: ExportJob, reason: str) -> Exported:
        """A new file of ``current``; ``reason``, when there is one, says why the kept original was not changed."""
        noted = (Loss(NOT_PATCHED, reason),) if reason else ()
        return Exported(self._fresh(current, job), (*self._export_losses(current, job), *noted))


def _beyond(now: tuple[Loss, ...], then: tuple[Loss, ...]) -> tuple[Loss, ...]:
    """The losses of ``now`` beyond those of ``then``: each kind and detail with the count it grew by."""
    before = {(loss.kind, loss.detail): loss.count for loss in then}
    grown = ((loss, loss.count - before.get((loss.kind, loss.detail), 0)) for loss in now)
    return tuple(Loss(loss.kind, loss.detail, more) for loss, more in grown if more > 0)


def _merged(*sources: tuple[Loss, ...]) -> tuple[Loss, ...]:
    """One line per kind and detail, in the order first named; where several sources count the same thing, the
    largest count (they count the same edits, not different ones)."""
    counts: dict[tuple[str, str], int] = {}
    for source in sources:
        for loss in source:
            key = (loss.kind, loss.detail)
            counts[key] = max(counts.get(key, 0), loss.count)
    return tuple(Loss(kind, detail, count) for (kind, detail), count in counts.items())
