"""Glasses and their glosses in composes (E17.6, E17.3; D1840, D1841, D1857).

A person puts glasses on for herself; they read the text and leave glosses at words, and only she sees them. Nothing
here is ever stored in the document, its history or chat: glosses are worked out from the current text and sent to
the windows of whoever wears the glasses (D1840).

**The contract (D1841).** A pair of :class:`Glasses` reads one paragraph whose words already have their languages
(the server's language detector, E17.2) and returns :class:`Gloss` es: which glasses left it, the words it covers, a
kind, a note that says why (a template and its parameters, said in her language by her window), and whether
alternatives can be asked for. Alternatives are worked out when she opens the gloss, not when the word is read.

**Reading after an edit pauses.** :class:`GlassesDesk`, one per hosted text, knows which windows wear which glasses.
After an edit it waits :data:`GLASSES_DELAY` for the typing to pause, then reads every paragraph whose text it has not
read yet; a paragraph's text is read once per pair of glasses, whoever wears them (the cache is keyed by the text). A
reading whose paragraph changed meanwhile is not sent; the next pass reads it again. Each wearer gets the glosses of a
paragraph whose glosses changed for her, filtered by what she dismissed, with the paragraph's text, so a window whose
text has moved on drops them. Table cells and text boxes are not read yet.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections import OrderedDict
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Protocol

from claudia_core.paragraphs import Paragraph

from .i18n import Message, msg

if TYPE_CHECKING:  # pragma: no cover
    from claudia_language import Detection, Languages

    from .hub import Connection
    from .languages import LanguageService

__all__ = [
    "GLASSES_DELAY",
    "KNOWN_GLASSES",
    "Gloss",
    "Glasses",
    "GlassesDesk",
    "SpellingGlasses",
    "dismissal_of",
]

log = logging.getLogger(__name__)

#: How long the desk waits after an edit before it reads again: typing makes a burst of edits (D1841).
GLASSES_DELAY = 0.25
#: How many paragraph readings the desk keeps (per pair of glasses and paragraph text).
CACHE_SIZE = 4000


@dataclass(frozen=True)
class Gloss:
    """What a pair of glasses leaves at a word or several words of one paragraph (D1841)."""

    glasses: str
    paragraph: str
    #: where the words are in the paragraph's text, in code points
    start: int
    end: int
    #: the words it covers, as they stood when they were read: a dismissal of them lapses when they change (D1842)
    words: str
    kind: str
    note: Message
    #: the language the words are in (a package's tag), for "Spelling · German"
    language: str | None = None
    #: how much, from 0 to 1, for glasses that show a degree (readability, D1849); ``None`` for the others
    degree: float | None = None
    #: whether alternatives can be asked for (``gloss_alternatives``)
    alternatives: bool = False

    @property
    def key(self) -> tuple[str, str, int, int, str]:
        """What a dismissal of this gloss names: the glasses, the paragraph, the place and the words."""
        return (self.glasses, self.paragraph, self.start, self.end, self.words)

    def to_data(self) -> dict:
        """The gloss as a window receives it; the note as its template and parameters, said in her language there."""
        return {
            "glasses": self.glasses,
            "start": self.start,
            "end": self.end,
            "words": self.words,
            "kind": self.kind,
            "note": {"template": self.note.template, "params": dict(self.note.params)},
            "language": self.language,
            "degree": self.degree,
            "alternatives": self.alternatives,
        }


def dismissal_of(data: object) -> tuple[str, str, int, int, str] | None:
    """A dismissal as a window or the private notes give it (``glasses``, ``paragraph``, ``start``, ``end``,
    ``words``), or ``None`` for anything else."""
    if not isinstance(data, dict):
        return None
    glasses, paragraph, start, end, words = (data.get(k) for k in ("glasses", "paragraph", "start", "end", "words"))
    if not (isinstance(glasses, str) and isinstance(paragraph, str) and isinstance(words, str)):
        return None
    if not (isinstance(start, int) and isinstance(end, int)) or isinstance(start, bool) or isinstance(end, bool):
        return None
    return (glasses, paragraph, start, end, words)


class Glasses(Protocol):
    """A pair of glasses (D1841): reads one paragraph, its words with their languages, and leaves glosses."""

    name: str
    #: rises whenever the same text may get other glosses
    version: str

    def read(self, paragraph: Paragraph, words: Detection, languages: Languages, stated: str | None) -> list[Gloss]:
        """The glosses of ``paragraph``, whose words and their languages are ``words``."""
        ...


def _right_elsewhere(languages: Languages, language: str, word: str) -> bool:
    """Whether another installed language's dictionary takes ``word`` as right."""
    return any(d.is_right(word) for p in languages.packages if p.tag != language for d in p.dictionaries.values())


def _dictionary(languages: Languages, language: str, stated: str | None):
    """The dictionary a word of ``language`` is checked with: the stated region's, when the text is stated in that
    language (``en-US``), else the language's first (``en`` is ``en-GB``, D1852)."""
    if stated and stated.split("-")[0].lower() == language:
        found = languages.dictionary_for(stated)
        if found is not None:
            return found
    return languages.dictionary_for(language)


#: Below this confidence the detector is not sure of a word's language: a word another installed language has is then
#: taken as right, not glossed (E17.3: correct words of another language are never marked).
SURE = 0.9


class SpellingGlasses:
    """Spelling glasses (E17.3): a word that has a language and is not right in it gets a gloss. A word with no
    language (none stated or detected, or one no installed package writes) is left alone, and so is a word the
    detector was not sure of (:data:`SURE`) that another installed language has: "dann" in a German sentence of a text
    stated as English is German, whatever the detector leaned to."""

    name = "spelling"
    version = "2"

    def read(self, paragraph: Paragraph, words: Detection, languages: Languages, stated: str | None) -> list[Gloss]:
        found = []
        for word in words.words:
            if word.language is None:
                continue
            dictionary = _dictionary(languages, word.language, stated)
            text = paragraph.text[word.start : word.end]
            if dictionary is None or dictionary.is_right(text):
                continue
            if word.confidence < SURE and _right_elsewhere(languages, word.language, text):
                continue
            note = msg("“{word}” is not a {language} word", word=text, language=word.language)
            found.append(
                Gloss(
                    self.name,
                    paragraph.id,
                    word.start,
                    word.end,
                    text,
                    "misspelled",
                    note,
                    language=word.language,
                    alternatives=True,
                )
            )
        return found

    def alternatives(self, word: str, language: str, languages: Languages, stated: str | None) -> list[str]:
        """The words she may have meant, best first (slow: asked when she opens the gloss)."""
        dictionary = _dictionary(languages, language, stated)
        return dictionary.alternatives(word) if dictionary is not None else []


#: The glasses this server has, by name. Readability, prose and the thesaurus come with their stories.
KNOWN_GLASSES: dict[str, Glasses] = {"spelling": SpellingGlasses()}


@dataclass
class _Wearer:
    """One window that wears glasses: which, what she dismissed, and what was last sent to it per paragraph."""

    on: set[str] = field(default_factory=set)
    dismissed: set[tuple[str, str, int, int, str]] = field(default_factory=set)
    #: per paragraph, the text it was last sent glosses of (``None``: to be sent again) and their keys
    sent: dict[str, tuple[str | None, tuple]] = field(default_factory=dict)


class GlassesDesk:
    """The glasses of one hosted text (D1841): who wears what, the readings, and the reading after an edit pauses.

    ``paragraphs`` gives the text's paragraphs now, ``stated`` its stated language (D915), ``languages`` the server's
    language service (``None``: no glasses can read, so none leave a gloss), ``run`` how a reading is run off the
    event loop (a thread by default)."""

    def __init__(
        self,
        paragraphs: Callable[[], Sequence[Paragraph]],
        stated: Callable[[], str | None],
        languages: Callable[[], LanguageService | None],
        *,
        glasses: dict[str, Glasses] | None = None,
        delay: float = GLASSES_DELAY,
        run: Callable[[Callable[[], Any]], Any] | None = None,
    ) -> None:
        self._paragraphs = paragraphs
        self._stated = stated
        self._languages = languages
        self.glasses = glasses if glasses is not None else KNOWN_GLASSES
        self.delay = delay
        self._run = run or asyncio.to_thread
        self._wearers: dict[Connection, _Wearer] = {}
        self._cache: OrderedDict[tuple[str, str, str, str, str | None], tuple[Gloss, ...]] = OrderedDict()
        self._task: asyncio.Task | None = None

    # -- who wears what ----------------------------------------------------------------------
    def wearing(self, connection: Connection) -> set[str]:
        """The glasses ``connection`` wears (empty: none)."""
        wearer = self._wearers.get(connection)
        return set(wearer.on) if wearer else set()

    async def wear(
        self, connection: Connection, on: Iterable[str], dismissed: Iterable[tuple[str, str, int, int, str]] = ()
    ) -> list[dict]:
        """``connection`` wears the glasses ``on`` from now (none: it takes them all off), with what it dismissed.
        Answers the glosses of the whole text for it, as ``glosses`` events would carry them, one per paragraph."""
        wanted = {name for name in on if name in self.glasses}
        if not wanted:
            self._wearers.pop(connection, None)
            return []
        wearer = _Wearer(on=wanted, dismissed=set(dismissed))
        self._wearers[connection] = wearer
        answer = []
        for paragraph in list(self._paragraphs()):
            glosses = await self._glosses_of(paragraph, wanted)
            if glosses is None:  # changed while it was read: the next pass sends it
                continue
            mine = self._for(wearer, glosses)
            wearer.sent[paragraph.id] = (paragraph.text, tuple(g.key for g in mine))
            if mine:
                answer.append(_frame(paragraph, mine))
        return answer

    def dismiss(self, connection: Connection, key: tuple[str, str, int, int, str]) -> None:
        """``connection`` dismissed the gloss ``key`` here; its paragraph is sent again without it."""
        wearer = self._wearers.get(connection)
        if wearer is None:
            return
        wearer.dismissed.add(key)
        sent = wearer.sent.get(key[1])
        if sent is not None:
            wearer.sent[key[1]] = (None, sent[1])  # read it again, and say what was glossed there before
        self.edited()

    def dismissed(self, connection: Connection) -> set[tuple[str, str, int, int, str]]:
        """What ``connection`` dismissed and is still wearing the glasses of."""
        wearer = self._wearers.get(connection)
        return set(wearer.dismissed) if wearer else set()

    def standing(self, dismissed: Iterable[tuple[str, str, int, int, str]]) -> list[tuple[str, str, int, int, str]]:
        """The dismissals whose words still stand where they were: one whose words changed has lapsed (D1842)."""
        texts = {p.id: p.text for p in self._paragraphs()}
        return [d for d in dismissed if d[1] in texts and texts[d[1]][d[2] : d[3]] == d[4]]

    def leave(self, connection: Connection) -> None:
        """The window is gone."""
        self._wearers.pop(connection, None)

    # -- reading -----------------------------------------------------------------------------
    def edited(self) -> None:
        """Something in the text changed: read again once the typing pauses (a later edit restarts the wait)."""
        if not self._wearers:
            return
        if self._task is not None and not self._task.done():
            self._task.cancel()
        with contextlib.suppress(RuntimeError):  # no running loop (a test that hosts without one): nothing to read
            self._task = asyncio.get_running_loop().create_task(self._pass())

    async def settled(self) -> None:
        """Wait until a pass that was started is done (tests)."""
        while self._task is not None and not self._task.done():
            await asyncio.gather(self._task, return_exceptions=True)

    async def _pass(self) -> None:
        await asyncio.sleep(self.delay)
        try:
            await self.read_now()
        except Exception:  # glosses are a help: a reading that fails never breaks the document
            log.exception("the glasses could not read the text")

    async def read_now(self) -> None:
        """Read every paragraph a wearer has not been sent the current text of, and send what changed for her."""
        paragraphs = list(self._paragraphs())
        present = {p.id for p in paragraphs}
        for connection, wearer in list(self._wearers.items()):
            for paragraph_id in [p for p in wearer.sent if p not in present]:
                del wearer.sent[paragraph_id]
            for paragraph in paragraphs:
                sent = wearer.sent.get(paragraph.id)
                if sent is not None and sent[0] == paragraph.text:
                    continue
                glosses = await self._glosses_of(paragraph, wearer.on)
                if glosses is None or self._wearers.get(connection) is not wearer:
                    continue
                mine = self._for(wearer, glosses)
                keys = tuple(g.key for g in mine)
                before = wearer.sent.get(paragraph.id)
                wearer.sent[paragraph.id] = (paragraph.text, keys)
                if not keys and (before is None or not before[1]):
                    continue  # nothing was glossed there and nothing is: nothing to say
                connection.deliver({"event": "glosses", "data": _frame(paragraph, mine)})

    def _for(self, wearer: _Wearer, glosses: Iterable[Gloss]) -> list[Gloss]:
        return [g for g in glosses if g.glasses in wearer.on and g.key not in wearer.dismissed]

    async def _glosses_of(self, paragraph: Paragraph, names: Iterable[str]) -> list[Gloss] | None:
        """The glosses of ``paragraph`` by the glasses ``names``, from the cache or read now; ``None`` when the
        paragraph changed while it was read (the reading is kept for its text, and not used now)."""
        service = self._languages()
        if service is None or paragraph.generated is not None:
            return []
        stated = self._stated()
        found: list[Gloss] = []
        for name in sorted(names):
            glasses = self.glasses[name]
            key = (name, glasses.version, paragraph.id, paragraph.text, stated)
            cached = self._cache.get(key)
            if cached is None:
                cached = tuple(await self._run(_reading(glasses, paragraph, service, stated)))
                self._remember(key, cached)
            found.extend(cached)
        if self._text_now(paragraph.id) != paragraph.text:
            return None
        return found

    def _remember(self, key: tuple, glosses: tuple[Gloss, ...]) -> None:
        self._cache[key] = glosses
        self._cache.move_to_end(key)
        while len(self._cache) > CACHE_SIZE:
            self._cache.popitem(last=False)

    def _text_now(self, paragraph_id: str) -> str | None:
        return next((p.text for p in self._paragraphs() if p.id == paragraph_id), None)

    # -- alternatives -------------------------------------------------------------------------
    async def alternatives(self, paragraph_id: str, start: int, end: int, glasses: str = "spelling") -> list[str]:
        """The alternatives of the gloss of ``glasses`` at ``start``–``end`` in the paragraph (D1841: worked out when
        she opens the gloss); empty when there is no such gloss now."""
        service = self._languages()
        pair = self.glasses.get(glasses)
        paragraph = next((p for p in self._paragraphs() if p.id == paragraph_id), None)
        if service is None or paragraph is None or not hasattr(pair, "alternatives"):
            return []
        stated = self._stated()
        glosses = await self._glosses_of(paragraph, [glasses])
        gloss = next((g for g in glosses or () if (g.start, g.end) == (start, end) and g.alternatives), None)
        if gloss is None or gloss.language is None:
            return []
        language, words = gloss.language, gloss.words

        def work() -> list[str]:
            return list(pair.alternatives(words, language, service.languages, stated))  # type: ignore[union-attr]

        return list(await self._run(work))


def _reading(
    glasses: Glasses, paragraph: Paragraph, service: LanguageService, stated: str | None
) -> Callable[[], list[Gloss]]:
    """One reading, to run off the event loop: the paragraph's words and their languages, then the glasses."""

    def read() -> list[Gloss]:
        from claudia_language import Stated  # noqa: PLC0415 - loaded once a text is read (the import diet, #705)

        words = service.read_words(paragraph.text, Stated(stated))
        return glasses.read(paragraph, words, service.languages, stated)

    return read


def _frame(paragraph: Paragraph, glosses: Sequence[Gloss]) -> dict:
    """The ``glosses`` event of one paragraph: its id, the text the glosses were read from, and the glosses."""
    return {"paragraph": paragraph.id, "text": paragraph.text, "glosses": [g.to_data() for g in glosses]}
