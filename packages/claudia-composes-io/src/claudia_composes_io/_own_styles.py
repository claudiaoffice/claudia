"""The paragraph styles a file has of its own, as styles of the document (CODE-138, D2024).

A docx or an odt names a style for each paragraph. The styles the text app has (Body text, the headings, the title,
Quotations) are found by the names the programs know them by; any other paragraph style of the file -- a custom one,
or one of the program's own like "Footer" -- becomes a style of the document of that name, based on the style of the
text its file style is based on (Body text when it is based on none), so its paragraphs keep their style and a kept
file still has them in it."""

from __future__ import annotations

from collections.abc import Callable, Mapping

from claudia_composes import DEFAULT_STYLE
from claudia_core import StyleBook, StyleDef


class OwnStyles:
    """The styles of the document made for the paragraph styles of one file, each made once, when first asked for."""

    def __init__(
        self,
        book: StyleBook,
        parents: Mapping[str, str | None],
        known: Callable[[str], str | None],
        display: Callable[[str], str],
    ) -> None:
        """``parents``: every paragraph style of the file with the one it is based on; ``known``: the style of the
        text a file style is (or ``None``); ``display``: the name a person sees for a file style."""
        self._book, self._parents, self._known, self._display = book, parents, known, display
        self._made: dict[str, str] = {}
        self._bases: dict[str, str | None] = {}  # what each style made is based on instead of Body text (D2025)

    def fits(self, name: str, base: str | None) -> bool:
        """Whether the style for ``name`` is, or can still be made, based on ``base`` where it would be on Body text:
        a file style that body text and a heading share comes in once, as the first paragraph in it asks (D2025)."""
        return name not in self._bases or self._bases[name] == base

    def of(self, name: str, base: str | None = None) -> str:
        """The style of the text for the file style ``name``: the text's own, or one made for it; where its chain of
        bases ends on Body text, it is based on ``base`` instead, when one is given (an odt heading's, which stays a
        heading of its level: D2025)."""
        if (found := self._known(name)) is not None:
            return found
        if (same := self._named(self._display(name))) is not None and name not in self._made:
            return same  # the text's own style by the name a person sees: "Body text" in a file that wrote it so
        if name not in self._made:
            self._made[name] = DEFAULT_STYLE  # while its bases are made: a file whose styles are based in a circle
            self._bases[name] = base
            based_on = self.of(parent, base) if (parent := self._parents.get(name)) else DEFAULT_STYLE
            if based_on == DEFAULT_STYLE and base is not None:
                based_on = base
            style_id = self._book.unique_id(self._display(name))
            self._book.add(StyleDef(style_id, self._display(name), "", based_on, {}))
            self._made[name] = style_id
        return self._made[name]

    def _named(self, display: str) -> str | None:
        """The style of the book a person sees as ``display``, whatever its letters' case."""
        return next((style.id for style in self._book if style.name.casefold() == display.casefold()), None)

    def file_names(self) -> dict[str, str]:
        """The file's name of each style made, by its id."""
        return {style_id: name for name, style_id in self._made.items()}
