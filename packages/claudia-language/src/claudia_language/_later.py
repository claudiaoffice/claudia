"""Parts read the first time they are asked (D1855).

Reading a dictionary, a thesaurus or a frequency list takes seconds and some hundred megabytes while it runs; a server
that a desktop app starts for its window must not wait for that, nor pay it when nobody writes. A part made here holds
what it needs to read its file and reads it on the first question, once, also when two threads ask at the same time.
A file that turns out damaged raises :class:`PackageError` naming it, on that question and on every one after it; a
file that could not be read for a reason that may pass (an ``OSError``) is read again on the next question.
"""

from __future__ import annotations

import threading
from collections.abc import Callable

from .parts import Sense

__all__ = ["DictionaryOnFirstUse", "FrequenciesOnFirstUse", "OnFirstUse", "ThesaurusOnFirstUse"]


class OnFirstUse[T]:
    """One part, read by ``read`` the first time :meth:`get` is called."""

    def __init__(self, read: Callable[[], T]) -> None:
        self._read: Callable[[], T] | None = read
        self._part: T | None = None
        self._error: Exception | None = None
        self._lock = threading.Lock()

    def get(self) -> T:
        """The part, read now if this is the first question; the error of a damaged file every time."""
        with self._lock:
            if self._read is not None:
                read, self._read = self._read, None
                try:
                    self._part = read()
                except Exception as error:  # the reader names the file in a PackageError
                    if _passing(error):
                        self._read = read  # asked again, read again (PERF-30)
                        raise
                    self._error = error
            if self._error is not None:
                raise self._error
            return self._part  # type: ignore[return-value]


def _passing(error: BaseException) -> bool:
    """Whether reading failed for a reason that may pass (the disk, not the file): an ``OSError``, as such or in the
    :class:`~claudia_language.PackageError` that names the file. Only a damaged file is kept as the answer for good."""
    return isinstance(error, OSError) or getattr(error, "passing", False)


class DictionaryOnFirstUse:
    """A :class:`~claudia_language.parts.Dictionary` that reads its files on the first question."""

    def __init__(self, later: OnFirstUse) -> None:
        self.later = later

    def is_right(self, word: str) -> bool:
        return bool(self.later.get().is_right(word))

    def alternatives(self, word: str, limit: int = 5) -> list[str]:
        return list(self.later.get().alternatives(word, limit))

    def stems(self, word: str) -> list[str]:
        return list(self.later.get().stems(word))


class ThesaurusOnFirstUse:
    """A :class:`~claudia_language.parts.Thesaurus` that reads its file on the first question."""

    def __init__(self, later: OnFirstUse) -> None:
        self.later = later

    def senses(self, word: str) -> list[Sense]:
        return list(self.later.get().senses(word))


class FrequenciesOnFirstUse:
    """A :class:`~claudia_language.parts.Frequencies` that reads its file on the first question."""

    def __init__(self, later: OnFirstUse) -> None:
        self.later = later

    def zipf(self, word: str) -> float | None:
        value = self.later.get().zipf(word)
        return None if value is None else float(value)
