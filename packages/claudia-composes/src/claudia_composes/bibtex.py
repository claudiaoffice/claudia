"""Claudia's own reader of a BibTeX entry (E9.15, D2182).

BibTeX is the inner form of a bibliography (D86). It has no formal standard, so this reader takes what BibTeX and
biblatex take and keeps everything it is given: an entry is stored as the very **text** a person gave it, and what the
reader finds in it (type, citation key, fields) is worked out from that text, never written back over it (D2183). A
field it does not know is kept like any other; nothing is dropped.

What it reads: ``@type{key, name = value, ...}`` or the same with round brackets, a value being ``{braced}``,
``"quoted"``, a number or the name of a ``@string`` macro, or several of them joined by ``#``. For display a value is
**decoded**: its braces go, the LaTeX accents and escapes a ``.bib`` file uses become the letters they stand for, ``--``
and ``---`` become dashes. A macro is shown by its name until the strings of a ``.bib`` file are read (a later slice).

What it refuses, with a sentence a person can act on (:class:`~claudia_core.Refusal`): anything that is not exactly
one entry, an entry longer than :data:`MAX_ENTRY_CHARS`, braces nested deeper than :data:`MAX_DEPTH`, a field given
twice. ``@string``, ``@preamble`` and ``@comment`` are parts of a ``.bib`` file, not entries.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Final

from claudia_core import Refusal

#: The longest entry read, in characters: a long abstract fits many times over; what is longer is not one entry.
MAX_ENTRY_CHARS: Final = 20_000
#: How deeply braces may nest in a value; the reader refuses deeper ones rather than follow them.
MAX_DEPTH: Final = 100

#: The parts of a ``.bib`` file that are not entries.
NOT_ENTRIES: Final = frozenset({"string", "preamble", "comment"})

_NAME = re.compile(r"[A-Za-z_][\w\-:.+/]*")
_KEY = re.compile(r"[^\s,{}()\"#%'=\\~]+")
_NUMBER = re.compile(r"\d+")
_SPACE = re.compile(r"\s*")

# -- the LaTeX a .bib file writes letters with: the accents, by the sign or letter that makes them
_ACCENT_SIGNS: Final = {
    '"': "̈",
    "'": "́",
    "`": "̀",
    "^": "̂",
    "~": "̃",
    "=": "̄",
    ".": "̇",
}
_ACCENT_LETTERS: Final = {
    "c": "̧",
    "k": "̨",
    "v": "̌",
    "u": "̆",
    "H": "̋",
    "r": "̊",
    "d": "̣",
    "b": "̱",
}
_LETTERS: Final = {
    "ss": "ß",
    "o": "ø",
    "O": "Ø",
    "ae": "æ",
    "AE": "Æ",
    "oe": "œ",
    "OE": "Œ",
    "aa": "å",
    "AA": "Å",
    "l": "ł",
    "L": "Ł",
    "i": "ı",
    "j": "ȷ",
}
_ESCAPED: Final = frozenset("&%$#_{}")
_WHITESPACE = re.compile(r"[ \t\r\n]+")


def read_entry(text: str) -> BibEntry:
    """The entry ``text`` holds, which must be exactly one BibTeX entry (whitespace around it is kept, not read).
    :class:`~claudia_core.Refusal` with a sentence that says what is wrong, and where, if it is not."""
    if len(text) > MAX_ENTRY_CHARS:
        raise Refusal("The entry is too long: an entry has at most {limit} characters", limit=MAX_ENTRY_CHARS)
    return _Reader(text).entry()


@dataclass(frozen=True)
class BibEntry:
    """One BibTeX entry: the ``text`` it was given as, and what the reader found in it. ``entry_type`` is in lower
    case; ``key`` keeps its case; ``fields`` are ``(name, written)`` in the order given, the name in lower case and
    ``written`` the value as the text has it (braces, quotes and ``#`` included)."""

    text: str
    entry_type: str
    key: str
    fields: tuple[tuple[str, str], ...] = field(default=())

    @classmethod
    def from_text(cls, text: str) -> BibEntry:
        """The entry ``text`` holds (:func:`read_entry`)."""
        return read_entry(text)

    def written(self, name: str) -> str | None:
        """The value of the field ``name`` as the text writes it, or ``None`` when the entry has no such field."""
        wanted = name.casefold()
        return next((value for field_name, value in self.fields if field_name == wanted), None)

    def field(self, name: str) -> str | None:
        """The value of the field ``name`` as it reads (:func:`decode`), or ``None`` when the entry has none."""
        value = self.written(name)
        return None if value is None else decode(value)

    def _names(self) -> list[str]:
        value = self.written("author") or self.written("editor")
        return [] if value is None else _split_top(_joined(value), re.compile(r"\s+and\s+"))

    def family_names(self) -> tuple[str, ...]:
        """The family names of the authors, or of the editors when it names no author, decoded; ``others`` is not
        a name (:meth:`more_authors`)."""
        return tuple(_family_name(name) for name in self._names() if name.strip() != "others")

    def more_authors(self) -> bool:
        """Whether the list of authors ends in ``and others``: there are more than it names."""
        return any(name.strip() == "others" for name in self._names())

    def year(self) -> str:
        """The year of the entry: its ``year``, else the year of its biblatex ``date``; empty when it has neither."""
        year = self.field("year")
        if year:
            return year
        date = self.field("date") or ""
        return date[:4] if re.match(r"\d{4}", date) else ""

    def to_summary(self) -> dict:
        """What the clients are told of the entry: key, type, family names, year, title and the text itself."""
        return {
            "key": self.key,
            "type": self.entry_type,
            "authors": list(self.family_names()),
            "more_authors": self.more_authors(),
            "year": self.year(),
            "title": self.field("title") or "",
            "text": self.text,
        }


class _Reader:
    """A cursor over the text of one entry; every ``_read_*`` moves past what it read or refuses."""

    def __init__(self, text: str):
        self.text = text
        self.at = 0

    # -- where the cursor is
    def _peek(self) -> str:
        return self.text[self.at : self.at + 1]

    def _skip_space(self) -> None:
        match = _SPACE.match(self.text, self.at)
        self.at = match.end() if match else self.at

    def _line(self, at: int | None = None) -> int:
        return self.text.count("\n", 0, self.at if at is None else at) + 1

    def _match(self, pattern: re.Pattern[str]) -> str:
        match = pattern.match(self.text, self.at)
        if match is None:
            return ""
        self.at = match.end()
        return match.group()

    # -- the entry
    def entry(self) -> BibEntry:
        self._skip_space()
        entry_type = self._read_type()
        closer = self._read_opening()
        self._skip_space()
        key = self._match(_KEY)
        if not key:
            raise Refusal("The entry needs a citation key after its opening bracket, on line {line}", line=self._line())
        fields = self._read_fields(closer)
        self._skip_space()
        if self.at < len(self.text):
            raise Refusal(
                "There is more after the end of the entry, on line {line}: add one entry at a time", line=self._line()
            )
        return BibEntry(self.text, entry_type, key, fields)

    def _read_type(self) -> str:
        if self._peek() != "@":
            raise Refusal("Paste one BibTeX entry: it starts with @ and its type, such as @article or @book")
        self.at += 1
        entry_type = self._match(_NAME).casefold()
        if not entry_type:
            raise Refusal("Paste one BibTeX entry: it starts with @ and its type, such as @article or @book")
        if entry_type in NOT_ENTRIES:
            raise Refusal(
                "@{type} is part of a .bib file, not an entry: add an entry such as @article or @book", type=entry_type
            )
        return entry_type

    def _read_opening(self) -> str:
        self._skip_space()
        opening = self._peek()
        if opening not in ("{", "("):
            raise Refusal("The entry type must be followed by an opening brace, on line {line}", line=self._line())
        self.at += 1
        return "}" if opening == "{" else ")"

    def _read_fields(self, closer: str) -> tuple[tuple[str, str], ...]:
        fields: dict[str, str] = {}
        while True:
            self._skip_space()
            if self._peek() == closer:
                self.at += 1
                return tuple(fields.items())
            if self._peek() != ",":
                if self.at >= len(self.text):
                    raise Refusal("The entry is not closed: its last brace is missing")
                raise Refusal("A comma or the closing brace is missing on line {line}", line=self._line())
            self.at += 1
            self._skip_space()
            if self._peek() == closer:
                continue
            name, value = self._read_field()
            if name in fields:
                raise Refusal("The field “{field}” is given twice, on line {line}", field=name, line=self._line())
            fields[name] = value

    def _read_field(self) -> tuple[str, str]:
        name = self._match(_NAME).casefold()
        if not name:
            raise Refusal("A field name is missing on line {line}", line=self._line())
        self._skip_space()
        if self._peek() != "=":
            raise Refusal("An equals sign is missing after “{field}” on line {line}", field=name, line=self._line())
        self.at += 1
        self._skip_space()
        start = self.at
        self._read_piece(name)
        while True:
            end = self.at
            self._skip_space()
            if self._peek() != "#":
                self.at = end
                return name, self.text[start:end]
            self.at += 1
            self._skip_space()
            self._read_piece(name)

    def _read_piece(self, name: str) -> None:
        first = self._peek()
        if first == "{":
            self._read_braced()
        elif first == '"':
            self._read_quoted()
        elif not (self._match(_NUMBER) or self._match(_NAME)):
            raise Refusal("The value of “{field}” is missing on line {line}", field=name, line=self._line())

    def _read_braced(self) -> None:
        """Past a ``{...}`` whose braces balance; the cursor is on its ``{``."""
        opened, depth = self.at, 0
        while self.at < len(self.text):
            char = self.text[self.at]
            self.at += 1
            depth += {"{": 1, "}": -1}.get(char, 0)
            if depth > MAX_DEPTH:
                raise Refusal("The braces are nested too deeply on line {line}", line=self._line())
            if depth == 0:
                return
        raise Refusal("A brace opened on line {line} is never closed", line=self._line(opened))

    def _read_quoted(self) -> None:
        """Past a ``"..."``, inside which a quotation mark in braces does not end it; the cursor is on its ``"``."""
        opened = self.at
        self.at += 1
        while self.at < len(self.text):
            char = self.text[self.at]
            if char == '"':
                self.at += 1
                return
            if char == "{":
                self._read_braced()
            else:
                self.at += 1
        raise Refusal("A quotation mark opened on line {line} is never closed", line=self._line(opened))


# -- decoding, for display
def _pieces(written: str) -> list[str]:
    """The pieces a value is joined from with ``#``, as written."""
    return [piece.strip() for piece in _split_top(written, re.compile(r"#"), quotes=True)]


def _joined(written: str) -> str:
    """A value with its pieces joined and their outer braces or quotation marks taken off, the LaTeX still in it."""
    return "".join(piece[1:-1] if piece[:1] in ("{", '"') else piece for piece in _pieces(written))


def decode(written: str) -> str:
    """A value as it reads: its pieces joined, braces gone, LaTeX letters and escapes made the characters they are,
    dashes made dashes, runs of whitespace made one space."""
    return _latex_to_text(_joined(written))


def _family_name(name: str) -> str:
    """The family name in one name of a list: before its comma (``Last, First``), else its last word; a braced group
    is one word (``{World Health Organization}``)."""
    parts = _split_top(name, re.compile(","))
    if len(parts) > 1:
        return _latex_to_text(parts[0])
    return _latex_to_text(_split_top(name.strip(), re.compile(r"\s+"))[-1])


def _split_top(text: str, separator: re.Pattern[str], *, quotes: bool = False) -> list[str]:
    """``text`` split where ``separator`` matches outside braces (and outside quotation marks with ``quotes``)."""
    masked, depth, quoted = [], 0, False
    for char in text:
        if char == '"' and quotes and depth == 0:
            quoted = not quoted
            masked.append(char)
            continue
        depth += {"{": 1, "}": -1}.get(char, 0)
        masked.append(char if depth == 0 and not quoted and char != "}" else "\0")
    cuts = [match.span() for match in separator.finditer("".join(masked))]
    starts = [0, *(end for _, end in cuts)]
    ends = [*(start for start, _ in cuts), len(text)]
    return [text[start:end] for start, end in zip(starts, ends, strict=True)]


def _latex_to_text(latex: str) -> str:
    out: list[str] = []
    at = 0
    while at < len(latex):
        text, at = _next_text(latex, at)
        out.append(text)
    return unicodedata.normalize("NFC", _WHITESPACE.sub(" ", "".join(out)).strip())


def _next_text(latex: str, at: int) -> tuple[str, int]:
    """The text the LaTeX at ``at`` stands for, and where the next starts."""
    char = latex[at]
    if char == "\\":
        return _command(latex, at + 1)
    if char in "{}":
        return "", at + 1
    if char == "~":
        return " ", at + 1
    for dashes, dash in (("---", "—"), ("--", "–")):
        if latex.startswith(dashes, at):
            return dash, at + len(dashes)
    return char, at + 1


def _command(latex: str, at: int) -> tuple[str, int]:
    """The text of the command whose name starts at ``at`` (just after its backslash)."""
    sign = latex[at : at + 1]
    if sign in _ACCENT_SIGNS:
        base, at = _argument(latex, at + 1)
        return _accented(base, _ACCENT_SIGNS[sign]), at
    if sign in _ESCAPED:
        return sign, at + 1
    name = re.match(r"[A-Za-z]*", latex[at:]).group()  # type: ignore[union-attr]  # matches the empty string too
    if not name:
        return sign, at + 1  # "\\", "\ ": the character itself
    after = len(latex) - len(latex[at + len(name) :].lstrip(" "))
    if name in _ACCENT_LETTERS:
        base, after = _argument(latex, after)
        return _accented(base, _ACCENT_LETTERS[name]), after
    return _LETTERS.get(name, ""), after  # a command it does not know (\emph) goes; its argument stays


def _argument(latex: str, at: int) -> tuple[str, int]:
    """The letter an accent is put on: a braced group or the next character; ``\\i`` and ``\\j`` without their dot."""
    if latex[at : at + 1] == "{":
        depth, end = 0, at
        for end in range(at, len(latex)):  # noqa: B007  # end is read after the loop
            depth += {"{": 1, "}": -1}.get(latex[end], 0)
            if depth == 0:
                break
        return _latex_to_text(latex[at + 1 : end]).replace("ı", "i").replace("ȷ", "j"), end + 1
    if latex.startswith(("\\i", "\\j"), at):
        return latex[at + 1], at + 2
    return latex[at : at + 1], at + 1


def _accented(base: str, mark: str) -> str:
    return base[:1] + mark + base[1:] if base else mark
