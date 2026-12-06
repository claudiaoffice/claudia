"""The language packages of a server, for the writing tools (E17.9, D1846, D1852).

The server is given a folder with ``--languages DIR`` (by default ``$CLAUDIA_LANGUAGES_DIR``, where an installer put
the German and English packages it brings, else ``STATE_DIR/languages``; D1855), one subfolder per language (``de``,
``en``). At start it checks every package in it (:func:`claudia_language.read_languages`): its description, its
notices and that its dictionary files are there. A package that fails is left out and named in the start-up banner
with the reason; the other languages are used and the server starts. The dictionary, the thesaurus and the
frequencies are read the first time they are asked, so a start does not wait for them (D1855); a file found damaged
then raises ``PackageError`` on that question. A change to the folder needs a restart for now.

A package does not carry hyphenation patterns: it names the hyphenation language of each of its dictionaries, and the
patterns are those the server already hands to its clients (``hyphenation.py``, D913), so the layout and the
glasses never count syllables differently.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from claudia_language import Languages, read_languages

from .hyphenation import HyphenationService

__all__ = ["LANGUAGES_FORMAT", "LanguageService", "languages_router"]

#: The format of ``GET /api/languages``; it rises when a field changes meaning or goes away.
LANGUAGES_FORMAT = 1


class LanguageService:
    """The packages the server read at start, and what its banner says of them."""

    def __init__(self, languages: Languages, folder: Path, hyphenation: HyphenationService | None = None) -> None:
        self.languages = languages
        self.folder = folder
        self._hyphenated = {language.tag for language in hyphenation.languages} if hyphenation else set()

    @classmethod
    def from_folder(cls, folder: str | Path, hyphenation: HyphenationService | None = None) -> LanguageService:
        """Every package in ``folder``, its data read when first asked; a folder that does not exist gives a server
        without languages."""
        return cls(read_languages(folder, on_first_use=True), Path(folder), hyphenation)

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
    router = APIRouter(prefix="/api/languages")

    @router.get("")
    async def languages_listing() -> JSONResponse:
        return JSONResponse(service.listing(), headers={"Cache-Control": "no-cache"})

    return router
