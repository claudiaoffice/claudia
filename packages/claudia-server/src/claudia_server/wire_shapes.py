"""The shapes of the wire: what a method answers and what an event carries, declared once, on the server (D2161).

A shape is a ``TypedDict`` marked :func:`closed`: every field the server sends is declared, so a client typed from it
misses none. A method declares its answer as the return annotation of its handler, an event its data next to its text
in ``protocol.EVENTS``; ``MethodTable.describe`` gives both as JSON Schema, ``scripts/generate_protocol.py`` turns that
into the web client's types, and the server's tests check every real answer and event against it (``misfit``).
"""

from __future__ import annotations

import types
import typing
from functools import cache
from typing import Any, Literal, NotRequired, TypedDict

from pydantic import ConfigDict, TypeAdapter, ValidationError, with_config

__all__ = [
    "BibliographyEntry",
    "BibliographyEvent",
    "BibliographyView",
    "BranchView",
    "ChatEvent",
    "ChatMessage",
    "CheckpointView",
    "CommandEvent",
    "HistoryEvent",
    "LogEntry",
    "OriginalLineData",
    "Revisioned",
    "SigningKeyKept",
    "UndoState",
    "ViaData",
    "closed",
    "is_shape",
    "misfit",
    "schema_of",
]


def closed[T](shape: type[T]) -> type[T]:
    """Mark a ``TypedDict`` as a shape of the wire: a value with a field it does not declare does not fit it."""
    return with_config(ConfigDict(extra="forbid"))(shape)


def is_shape(annotation: Any) -> bool:
    """Whether a type is a declared shape: a ``TypedDict``, a list of one, or either of them or ``None``. A loose
    ``dict`` or ``Any`` declares nothing."""
    origin = typing.get_origin(annotation)
    if origin in (typing.Union, types.UnionType):
        members = [member for member in typing.get_args(annotation) if member is not type(None)]
        return len(members) == 1 and is_shape(members[0])
    if origin is list:
        return is_shape(typing.get_args(annotation)[0])
    return typing.is_typeddict(annotation)


@cache
def _adapter(shape: Any) -> TypeAdapter:
    return TypeAdapter(shape)


def schema_of(shape: Any) -> dict:
    """The JSON Schema of a shape, as the protocol's description gives it."""
    return _adapter(shape).json_schema()


def misfit(shape: Any, value: Any) -> str | None:
    """Why ``value`` (plain JSON data) does not fit ``shape`` (a field missing, one too many, one of another type), or
    ``None`` if it fits. Nothing is converted: ``"1"`` is not an int. The server's tests ask this of every answer and
    event that declares its shape (D2161)."""
    try:
        _adapter(shape).validate_python(value, strict=True)
    except ValidationError as exc:
        return "; ".join(f"{'.'.join(map(str, error['loc']))}: {error['msg']}" for error in exc.errors())
    return None


Origin = Literal["do", "undo", "redo"]
"""How a step came about: done, or the undo or redo of an earlier one."""

# -- the shapes of the methods and events every app has (``protocol.core_methods``, ``protocol.EVENTS``)


@closed
class SigningKeyKept(TypedDict):
    """What ``set_signing_key`` answers: whether the key was written now (``False``: the document had it already)."""

    kept: bool


@closed
class Revisioned(TypedDict):
    """Where the document is: its revision (``None`` before the first change) and the line it is on."""

    revision: str | None
    branch: str


@closed
class BibliographyEntry(TypedDict):
    """One entry of a text's bibliography (E9.15, D2183, D2185): its id, its name and whether a person chose it (else
    it is worked out from the entry), its citation key and type, the family names of its authors (or editors) and
    whether there are more than it names, its year and title decoded for display, and its BibTeX text exactly as it
    was given."""

    id: str
    name: str
    named: bool
    key: str
    type: str
    authors: list[str]
    more_authors: bool
    year: str
    title: str
    text: str


@closed
class BibliographyView(TypedDict):
    """The bibliography of a text: its entries in the order they were added."""

    entries: list[BibliographyEntry]


@closed
class BibliographyEvent(TypedDict):
    """The bibliography of the text changed: all its entries, as ``bibliography`` answers them."""

    type: Literal["bibliography"]
    entries: list[BibliographyEntry]


@closed
class UndoState(TypedDict):
    """A person's undo and redo: whether each can be done, and what it would undo or redo."""

    can_undo: bool
    can_redo: bool
    undo_label: str
    redo_label: str


@closed
class BranchView(TypedDict):
    """One line of the document's history: its name, its newest revision, whether it is the one in use, and where it
    forked from."""

    name: str
    head: str | None
    active: bool
    forked_from: str | None


@closed
class CheckpointView(TypedDict):
    """A saved checkpoint: the revision it ``marks`` and the ``entry`` where the label itself sits in the log."""

    number: int
    label: str
    author: str | None
    marks: str
    entry: str
    time: str


@closed
class OriginalLineData(TypedDict):
    """A line of the history of the document an export was made of (D2005)."""

    when: str
    who: str | None
    what: str
    said: bool


@closed
class LogEntry(TypedDict):
    """One step of the history as a history panel shows it; ``original`` only on the import of an owner's export."""

    revision: str
    author: str | None
    origin: Origin
    time: str
    label: str
    summary: str
    of: str | None
    kind: str
    redacted: bool
    original: NotRequired[list[OriginalLineData]]


@closed
class ViaData(TypedDict):
    """Who answered a message of the ai (E7.11)."""

    provider: str
    label: str
    remote: bool
    note: str


@closed
class ChatMessage(TypedDict):
    """A chat message; ``redacted`` only when its words were taken away (D724), ``via`` only on one of the ai."""

    number: int
    author: str
    to: str
    text: str
    time: str
    at: str | None
    redacted: NotRequired[bool]
    via: NotRequired[ViaData]


@closed
class CommandEvent(TypedDict):
    """The ``command`` event: a step was applied. A viewer is sent its revision alone (D1261), so the rest is not
    required."""

    type: Literal["command"]
    revision: str
    author: NotRequired[str | None]
    origin: NotRequired[Origin]
    time: NotRequired[str]
    label: NotRequired[str]
    summary: NotRequired[str]


@closed
class HistoryEvent(TypedDict):
    """The ``history`` event: the undo and redo of ``author`` changed; sent to that author only."""

    type: Literal["history"]
    author: str | None
    can_undo: bool
    can_redo: bool
    undo_label: str
    redo_label: str


@closed
class ChatEvent(ChatMessage):
    """The ``chat`` event: a chat message, as ``chat_log`` gives it."""

    type: Literal["chat"]
