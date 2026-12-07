"""Getting open fonts from font sources onto this server (E3.13 slice d; D1800, D1802, D1803, D1804, D1807).

One :class:`FontGetter` per server, beside its :class:`~claudia_server.fonts.FontService`: it says which family a Get
would get for a family a document asks for (:meth:`FontGetter.offer`), and gets it (:meth:`FontGetter.get`). It knows
no delivery kind: :func:`claudia_fonts.get_family` does, with the download this getter gives it, which reaches only the
hosts the font source names (D1803).

* **The register (D1802).** A Get that starts registers its family; a Get of a family in the register waits for that
  one instead of downloading again, and hears its progress (as ``waiting`` when the running Get is another document's).
  A family the server has already is not downloaded. The register lives in memory: a restart loses it, with whatever
  was downloaded so far, and nothing was added.
* **Off the event loop.** The space check, the download and the catalogue's check run in a thread; progress comes back
  to the loop.
* **Limits (D1803).** 64 MB a family and 16 MB a download (not offered beyond them), and the server's total for fonts
  got from font sources: a Get that would pass it is refused ``space-full`` before anything is downloaded.
* **Into place whole.** The files are checked as the list says (size and hash), then by the catalogue's own check, and
  only then written as a font collection (``font_changes.add_got``, one change of the catalogue at a time with the
  settings'); ``add_collection`` writes it in a temporary folder that becomes the collection in one move. Files another
  collection holds already (the same bytes) are not added twice.
* **A removal (edge case 22)** of a collection holds its families (:meth:`FontGetter.removing`): it waits for their Gets
  to end, and a Get of them that starts meanwhile waits for the removal.
"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import logging
from collections.abc import AsyncIterator, Callable, Collection
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Literal

from claudia_file_writer import download as https_download
from claudia_fonts import (
    MAX_FAMILY_BYTES,
    MAX_FILE_BYTES,
    AddRefused,
    Download,
    FontSource,
    FontSources,
    GetRefused,
    SourceFamily,
    get_family,
)

from .font_changes import add_got
from .server_settings import FontSettings

if TYPE_CHECKING:
    from .fonts import FontService

log = logging.getLogger("claudia_server")

#: The code of a Get refused because the fonts got from font sources would pass the server's limit (D1803).
SPACE_FULL = "space-full"
#: The code of a Get that broke on the server for any other reason (a disk that refused a file, say).
SERVER_ERROR = "server-error"
#: At most this many families in one request (Get all, D1803).
MAX_FAMILIES = 20

#: What a window is told of a Get: its own document's (``getting``), or another document's it waits for (``waiting``).
Waiting = Literal["getting", "waiting"]
#: Told ``(state, done_bytes, total_bytes)``, on the event loop, as a Get goes on.
Listener = Callable[[Waiting, int, int], None]


def source_download(source: FontSource) -> Download:
    """The download of a running server for ``source``: https, only its hosts (redirects included), 16 MB a file."""
    return lambda url: https_download(url, max_bytes=MAX_FILE_BYTES, hosts=source.hosts)


def tell_soon(loop: asyncio.AbstractEventLoop, tell: Callable[[int], None], done: int) -> None:
    """``tell(done)`` on ``loop``, from a Get's thread; nothing when the loop is closed (the server stopped, and the
    thread outlived it)."""
    with contextlib.suppress(RuntimeError):
        loop.call_soon_threadsafe(tell, done)


@dataclass
class _Get:
    """A Get in the register: its family, the document it was started for, who listens (each told as its document is
    the starter's or not), what has arrived, and the work."""

    family: SourceFamily
    document: object
    listeners: list[tuple[Waiting, Listener]] = field(default_factory=list)
    done: int = 0
    work: asyncio.Task[None] | None = None

    def state_for(self, document: object) -> Waiting:
        return "getting" if document is self.document else "waiting"

    def tell(self, done: int) -> None:
        self.done = done
        for state, listener in list(self.listeners):
            listener(state, done, self.family.download_size)


class FontGetter:
    """The Gets of one server: ``fonts`` is its catalogue, ``settings`` its font settings now (the switch and the
    limit), ``sources`` the list of font sources (the shipped one), ``download`` gives the download for a font source (a
    test gives one that serves local files)."""

    def __init__(
        self,
        fonts: FontService,
        settings: Callable[[], FontSettings],
        *,
        sources: Callable[[], FontSources] = FontSources.shipped,
        download: Callable[[FontSource], Download] = source_download,
    ) -> None:
        self._fonts = fonts
        self._settings = settings
        self._sources = sources
        self._download = download
        self._register: dict[str, _Get] = {}
        self._removing: dict[str, asyncio.Event] = {}

    @property
    def on(self) -> bool:
        """Whether this server gets open fonts now: the switch is on and it has a folder to add fonts to (D1803)."""
        return self._settings().get_open_fonts and self._fonts.added_root is not None

    @property
    def limit(self) -> int:
        """The most bytes fonts got from font sources may take on this server."""
        return self._settings().got_fonts_limit

    def find(self, family: str) -> SourceFamily | None:
        """What the first font source that has ``family`` (a name a style asks for) has of it, whatever its size;
        ``None`` while getting is off, and when no source has it."""
        return self._sources().find(family) if self.on else None

    @staticmethod
    def fits(family: SourceFamily) -> bool:
        """Whether a Get of ``family`` stays within 64 MB, and 16 MB a download (D1803; edge case 19)."""
        return family.fits(max_bytes=MAX_FAMILY_BYTES, max_file_bytes=MAX_FILE_BYTES)

    def offer(self, family: str) -> SourceFamily | None:
        """What a Get of ``family`` gets: :meth:`find`, when it :meth:`fits`."""
        found = self.find(family)
        return found if found is not None and self.fits(found) else None

    async def get(self, family: SourceFamily, listener: Listener, document: object) -> None:
        """Get ``family`` onto the server for ``document`` (any object that stands for it), or wait for the Get of it
        that runs; ``listener`` hears how it goes. Nothing happens for a family the server has. A Get of a family whose
        collection is being removed waits for the removal. :class:`~claudia_fonts.GetRefused` when nothing was added:
        ``unreachable``, ``not-expected``, ``too-large``, ``space-full`` or ``server-error``."""
        key = family.family.casefold()
        while (removal := self._removing.get(key)) is not None:
            await removal.wait()
        running = self._register.get(key)
        if running is None:
            if self._fonts.catalogue.fonts_of(family.family):
                return
            running = self._register[key] = _Get(family, document)
            running.work = asyncio.create_task(self._run(running))
            running.work.add_done_callback(lambda _work: self._register.pop(key, None))
        state = running.state_for(document)
        running.listeners.append((state, listener))
        listener(state, running.done, family.download_size)
        assert running.work is not None  # set as it was registered
        await asyncio.shield(running.work)  # a waiter that goes away does not stop the Get

    async def settled(self, families: Collection[str]) -> None:
        """When no Get of any of ``families`` runs any more, however it ended."""
        names = {name.casefold() for name in families}
        works = [g.work for key, g in self._register.items() if key in names and g.work is not None]
        await asyncio.gather(*(asyncio.shield(w) for w in works), return_exceptions=True)

    @contextlib.asynccontextmanager
    async def removing(self, families: Collection[str]) -> AsyncIterator[None]:
        """While a collection of ``families`` is removed (edge case 22): first every Get of them ends, then none starts
        until the removal is done (a Get asked for meanwhile waits for it, and then finds the family gone)."""
        names = {name.casefold() for name in families}
        while busy := [self._removing[n] for n in names if n in self._removing]:
            await asyncio.gather(*(event.wait() for event in busy))
        done = asyncio.Event()
        for name in names:
            self._removing[name] = done
        try:
            await self.settled(names)
            yield
        finally:
            for name in names:
                self._removing.pop(name, None)
            done.set()

    async def _run(self, running: _Get) -> None:
        loop = asyncio.get_running_loop()

        def progress(done: int, _total: int) -> None:
            tell_soon(loop, running.tell, done)

        others = sum(g.family.download_size for g in self._register.values() if g is not running)
        try:
            await asyncio.to_thread(self._fetch_and_add, running.family, others, progress)
        except GetRefused:
            raise
        except Exception as error:
            log.exception("a Get of %s broke", running.family.family)
            raise GetRefused(SERVER_ERROR, f"{running.family.family}: {error}") from error
        self._fonts.changed()

    def _check_space(self, family: SourceFamily, others: int) -> None:
        if self._fonts.got_bytes() + others + family.download_size > self.limit:
            raise GetRefused(SPACE_FULL, f"{family.family}: the fonts got from font sources would pass {self.limit}")

    def _fetch_and_add(self, family: SourceFamily, others: int, progress: Callable[[int, int], None]) -> None:
        """In a thread: the space check, then the family's files, checked as the list says, then its font collection.
        ``others``: the bytes the other Gets that run now will add."""
        self._check_space(family, others)
        got = get_family(family, self._download(family.source), on_progress=progress)
        licence = family.licence_file.name if family.licence_file is not None else None
        held = self._fonts.catalogue
        fonts = [
            (name, data)
            for name, data in got
            if name != licence and held.by_hash(hashlib.sha256(data).hexdigest()) is None
        ]
        if not fonts:
            return  # another collection holds every file already
        licence_file = next(((name, data) for name, data in got if name == licence), None)
        try:
            add_got(self._fonts, family, fonts, licence_file)
        except AddRefused as error:
            raise GetRefused(GetRefused.NOT_EXPECTED, f"{family.family}: {error}") from error
