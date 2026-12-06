"""The language packages of a server, for the writing tools (E17.9, D1846, D1852).

The server is given a folder with ``--languages DIR`` (by default ``$CLAUDIA_LANGUAGES_DIR``, where an installer put
the German and English packages it brings, else ``STATE_DIR/languages``; D1855), one subfolder per language (``de``,
``en``). At start it checks every package in it (:func:`claudia_language.read_languages`): its description, its
notices and that its dictionary files are there. A package that fails is left out and named in the start-up banner
with the reason; the other languages are used and the server starts. The dictionary, the thesaurus and the
frequencies are read the first time they are asked, so a start does not wait for them (D1855); a file found damaged
then raises ``PackageError`` on that question. A change to the folder needs a restart for now.

Which language each word of a text is in is :meth:`LanguageService.read_words` (E17.2, D1848, D1856): it asks the
detector the server settings name (Server settings ▸ Writing tools), looked up at every call, so a change applies to
the next text read without a restart. The detectors are Claudia's own and those of the ``.py`` files in
``STATE_DIR/detectors``, loaded at start; a file that cannot be loaded is left out and named in the banner.

A package does not carry hyphenation patterns: it names the hyphenation language of each of its dictionaries, and the
patterns are those the server already hands to its clients (``hyphenation.py``, D913), so the layout and the
glasses never count syllables differently.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from pathlib import Path
from typing import TYPE_CHECKING

from claudia_language import Detection, Detector, Languages, Stated, builtin_detectors, read_languages, read_words

from .server_settings import WritingSettings

if TYPE_CHECKING:
    from fastapi import APIRouter

    from .hyphenation import HyphenationService

__all__ = ["DEFAULT_DETECTOR", "LANGUAGES_FORMAT", "LanguageService", "languages_router"]

#: the detector a server uses unless its settings name another it has
DEFAULT_DETECTOR = "claudia"

#: The format of ``GET /api/languages``; it rises when a field changes meaning or goes away.
LANGUAGES_FORMAT = 1


class LanguageService:
    """The packages the server read at start, and what its banner says of them."""

    def __init__(
        self,
        languages: Languages,
        folder: Path,
        hyphenation: HyphenationService | None = None,
        *,
        detectors: Mapping[str, Detector] | None = None,
        left_out: tuple[tuple[str, str], ...] = (),
        settings: Callable[[], WritingSettings] = WritingSettings,
        detectors_folder: Path | None = None,
    ) -> None:
        self.languages = languages
        self.folder = folder
        #: where the detectors were loaded from, for a document process to load them too (E3.15, D1965)
        self.detectors_folder = detectors_folder
        self._hyphenated = {language.tag for language in hyphenation.languages} if hyphenation else set()
        #: every detector the server has by name, Claudia's own first, then those of its detectors folder
        self.detectors: dict[str, Detector] = dict(detectors) if detectors is not None else builtin_detectors()
        #: the detector files left out at start, with why
        self.detectors_left_out = left_out
        self._settings = settings

    @classmethod
    def from_folder(
        cls,
        folder: str | Path,
        hyphenation: HyphenationService | None = None,
        *,
        detectors: Mapping[str, Detector] | None = None,
        left_out: tuple[tuple[str, str], ...] = (),
        settings: Callable[[], WritingSettings] = WritingSettings,
        detectors_folder: Path | None = None,
    ) -> LanguageService:
        """Every package in ``folder``, its data read when first asked; a folder that does not exist gives a server
        without languages. ``detectors`` and ``left_out`` as :func:`claudia_language.load_detectors` gives them
        (from ``detectors_folder``); ``settings`` gives the server's writing settings now."""
        return cls(
            read_languages(folder, on_first_use=True),
            Path(folder),
            hyphenation,
            detectors=detectors,
            left_out=left_out,
            settings=settings,
            detectors_folder=detectors_folder,
        )

    def writing(self) -> WritingSettings:
        """The server's writing settings now (Server settings ▸ Writing tools, D1856)."""
        return self._settings()

    @property
    def detector(self) -> Detector:
        """The detector the settings name now; :data:`DEFAULT_DETECTOR` for a name the server does not have."""
        return self.detectors.get(self._settings().detector) or self.detectors[DEFAULT_DETECTOR]

    def read_words(self, text: str, stated: Stated) -> Detection:
        """The language of each word of ``text`` (E17.2), by the detector the settings name now. Nothing is kept and
        nothing reaches a document: the glasses read the answer and leave it (D1843)."""
        return read_words(text, stated, self.languages, self.detector)

    def listing(self) -> dict:
        """The body of ``GET /api/languages``: each language the server has, and where its data comes from, as Help ▸
        About ▸ Data and licences shows it (E17.9, D1852)."""
        return {
            "format": LANGUAGES_FORMAT,
            "languages": [
                {
                    "tag": package.tag,
                    "name": package.name,
                    "version": package.version,
                    "dictionaries": list(package.dictionaries),
                    "sources": [
                        {"source": n.source, "url": n.url, "licence": n.licence, "text": n.text}
                        for n in package.notices
                    ],
                }
                for package in self.languages.packages
            ],
        }

    def banner(self) -> list[str]:
        """The lines of the start-up banner: the languages, what was left out and why, and any dictionary whose
        hyphenation language the server has no patterns for."""
        packages = self.languages.packages
        if packages:
            names = ", ".join(f"{package.tag} ({package.name})" for package in packages)
            lines = [f"languages for the writing tools: {names}, from {self.folder}"]
        else:
            lines = [
                f"no language packages in {self.folder}: the writing tools have no language "
                "(put the packages there, or give --languages DIR)"
            ]
        lines += [f"  not used, language package {name}: {why}" for name, why in self.languages.left_out]
        in_use = self.detector.name
        names = ", ".join(f"{name} (in use)" if name == in_use else name for name in self.detectors)
        lines.append(f"language detectors: {names}")
        lines += [f"  not used, detector file {name}: {why}" for name, why in self.detectors_left_out]
        wanted = self._settings().detector
        if wanted not in self.detectors:
            lines.append(f"  the server settings name the detector {wanted!r}, which this server does not have")
        for package in packages:
            lines += [
                f"  {variant}: no hyphenation patterns for {tag}, so its syllables are not counted"
                for variant, tag in package.hyphenation.items()
                if tag not in self._hyphenated
            ]
        return lines


def languages_router(service: LanguageService) -> APIRouter:
    """The ``/api/languages`` route of a server: public, like the hyphenation patterns, since it says only which
    open data the server has."""
    from fastapi import APIRouter  # noqa: PLC0415 - the main process's only: a document process has no web server
    from fastapi.responses import JSONResponse  # noqa: PLC0415

    router = APIRouter(prefix="/api/languages")

    @router.get("")
    async def languages_listing() -> JSONResponse:
        return JSONResponse(service.listing(), headers={"Cache-Control": "no-cache"})

    return router
