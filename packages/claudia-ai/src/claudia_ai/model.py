"""The language model behind the ai (E7.1).

A ``LanguageModel`` turns a conversation (a list of ``{"role", "content"}`` messages) into the next answer. Everything
else only knows this small interface, so the model can be exchanged: ``claudia_ai.OpenVinoModel`` runs one on this
machine; tests use ``claudia_ai.testing.FakeModel``.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol, runtime_checkable

Message = dict[str, str]


class ModelError(Exception):
    """The model cannot be loaded or failed while answering. The message is meant for the person using the ai."""


class ModelTimeout(ModelError):
    """The model did not finish within the time it was given."""


class LanguageModel(Protocol):
    """A chat model."""

    name: str
    remote: (
        bool  # ``True`` when what it is asked leaves this computer (Claude): the server asks the owners first (D264)
    )

    def generate(self, messages: list[Message], *, max_new_tokens: int, stop: Callable[[], bool]) -> str:
        """The ai's next message. May take a long time, so it runs on a worker thread (``ModelRunner``).

        ``stop`` says that the answer is no longer wanted (a timeout, shutting down): the model must return soon after
        it turns true, with whatever it has. Raises ``ModelError``."""
        ...


@runtime_checkable
class Counting(Protocol):
    """A model that knows how much it can read and counts what it is given (D1971): the AI server tells both, so that
    a document's engine can make a request fit."""

    window: int | None  # the tokens it can read and write in one go; ``None`` when its files do not say

    def count_tokens(self, messages: list[Message]) -> int:
        """How many tokens ``messages`` are, as the model would read them (its chat template included)."""
        ...
