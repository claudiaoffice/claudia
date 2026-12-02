"""Getting open fonts from font sources onto this server (E3.13 slice d; D1800, D1802, D1803, D1804, D1807).

One :class:`FontGetter` per server, beside its :class:`~claudia_server.fonts.FontService`: it says which family a Get
would get for a family a document asks for (:meth:`FontGetter.offer`), and gets it (:meth:`FontGetter.get`). It knows
no delivery kind: :func:`claudia_fonts.get_family` does, with the download this getter gives it, which reaches only the
hosts the font source names (D1803).

* **The register (D1802).** A Get that starts registers its family; a Get of a family in the register waits for that
  one instead of downloading again, and hears its progress. A family the server has already is not downloaded. The
  register lives in memory: a restart loses it, with whatever was downloaded so far, and nothing was added.
* **Off the event loop.** The download and the catalogue's check run in a thread; progress comes back to the loop.
* **Limits (D1803).** 64 MB a family (not offered beyond it), 16 MB a file, and the server's total for fonts got from
  font sources: a Get that would pass it is refused ``space-full`` before anything is downloaded.
* **Into place whole.** The files are checked as the list says (size and hash), then by the catalogue's own check, and
  only then written as a font collection (``admin_fonts.add_got``, one change of the catalogue at a time with the
  settings'); ``add_collection`` writes it in a temporary folder that becomes the collection in one move. Files another
  collection holds already (the same bytes) are not added twice.
"""

from __future__ import annotations

import asyncio
import hashlib
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from typing import Literal

from claudia_file_writer import download as https_download
from claudia_fonts import AddRefused, FontSource, FontSources, GetRefused, SourceFamily, get_family
from claudia_fonts.sources import MAX_FAMILY_BYTES
from claudia_fonts.sources.family import NOT_EXPECTED, Download

from .admin_fonts import add_got
from .fonts import FontService
from .server_settings import FontSettings

#: The code of a Get refused because the fonts got from font sources would pass the server's limit (D1803).
SPACE_FULL = "space-full"
#: At most this many families in one request (Get all, D1803).
MAX_FAMILIES = 20
#: At most this many bytes in one downloaded file, as the starter set's fetch (D1803).
MAX_FILE_BYTES = 16 * 1024 * 1024

#: What a window is told of a Get: its own (``getting``), or another one it waits for (``waiting``).
Waiting = Literal["getting", "waiting"]
#: Told ``(state, done_bytes, total_bytes)``, on the event loop, as a Get goes on.
Listener = Callable[[Waiting, int, int], None]


def source_download(source: FontSource) -> Download:
    """The download of a running server for ``source``: https, only its hosts (redirects included), 16 MB a file."""
    return lambda url: https_download(url, max_bytes=MAX_FILE_BYTES, hosts=source.hosts)


@dataclass
class _Get:
    """A Get in the register: its family, who listens (each with how it is told), what has arrived, and the work."""

    family: SourceFamily
    listeners: list[tuple[Waiting, Listener]] = field(default_factory=list)
    done: int = 0
    work: asyncio.Task[None] | None = None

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

    @property
    def on(self) -> bool:
        """Whether this server gets open fonts now: the switch is on and it has a folder to add fonts to (D1803)."""
        return self._settings().get_open_fonts and self._fonts.added_root is not None

    @property
    def limit(self) -> int:
        """The most bytes fonts got from font sources may take on this server."""
        return self._settings().got_fonts_limit

    def offer(self, family: str) -> SourceFamily | None:
        """The family a Get of ``family`` (a name a style asks for) gets, from the first font source that has it;
        ``None`` while getting is off, when no source has it, or when it is over 64 MB (edge case 19)."""
        if not self.on:
            return None
        found = self._sources().find(family)
        return found if found is not None and found.download_size <= MAX_FAMILY_BYTES else None

    async def get(self, family: SourceFamily, listener: Listener) -> None:
        """Get ``family`` onto the server, or wait for the Get of it that runs; ``listener`` hears how it goes. Nothing
        happens for a family the server has. :class:`~claudia_fonts.GetRefused` when nothing was added: ``unreachable``,
        ``not-expected``, ``too-large`` or ``space-full``."""
        key = family.family.casefold()
        running = self._register.get(key)
        if running is None:
            if self._fonts.catalogue.fonts_of(family.family):
                return
            self._check_space(family)
            running = self._register[key] = _Get(family)
            running.work = asyncio.create_task(self._run(running))
            running.work.add_done_callback(lambda _work: self._register.pop(key, None))
            state: Waiting = "getting"
        else:
            state = "waiting"
        running.listeners.append((state, listener))
        listener(state, running.done, family.download_size)
        assert running.work is not None  # set as it was registered
        await asyncio.shield(running.work)  # a waiter that goes away does not stop the Get

    async def settled(self, families: Iterable[str]) -> None:
        """When no Get of any of ``families`` runs any more, however it ended (edge case 22: a removal waits)."""
        names = {name.casefold() for name in families}
        works = [g.work for key, g in self._register.items() if key in names and g.work is not None]
        await asyncio.gather(*(asyncio.shield(w) for w in works), return_exceptions=True)

    def _check_space(self, family: SourceFamily) -> None:
        coming = sum(g.family.download_size for g in self._register.values())
        if self._fonts.got_bytes() + coming + family.download_size > self.limit:
            raise GetRefused(SPACE_FULL, f"{family.family}: the fonts got from font sources would pass {self.limit}")

    async def _run(self, running: _Get) -> None:
        loop = asyncio.get_running_loop()

        def progress(done: int, _total: int) -> None:
            loop.call_soon_threadsafe(running.tell, done)

        await asyncio.to_thread(self._fetch_and_add, running.family, progress)

    def _fetch_and_add(self, family: SourceFamily, progress: Callable[[int, int], None]) -> None:
        """In a thread: the family's files, checked as the list says, then added as its font collection."""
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
            raise GetRefused(NOT_EXPECTED, f"{family.family}: {error}") from error
