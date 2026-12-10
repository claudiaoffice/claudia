"""Errors the kernel raises. Each carries a message that can be shown to a person.

That message is English prose, fixed at the raise site — fine for a log or a traceback, not for translation. Every
error also carries ``code``: a short, stable, machine-readable name for *which* error this is, independent of
wording. It is the groundwork for i18n (E5.7, D31): a server or client that wants the message in another language
looks up ``code`` in its own catalog and renders it from the error's existing instance attributes (``kind`` on
``UnknownCommand``, ``holders`` on ``RegionHeld``, and so on) instead of re-parsing the English sentence. The kernel
itself does no translating and depends on no catalog — it only names what happened.

``code`` is a plain class attribute, not part of ``__init__``: adding or reading it never changes a class's public
signature (docs/versioning.md), so this is additive and needs no version bump of its own.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import ClassVar


class KernelError(Exception):
    """Base of everything the kernel raises on purpose.

    ``code`` identifies the kind of error for translation and client branching; subclasses that are raised with no
    arguments inherit it unless they set their own."""

    code: ClassVar[str] = "kernel_error"


class UnknownCommand(KernelError):
    """A log holds a command kind no installed code understands (usually a missing extension)."""

    code: ClassVar[str] = "unknown_command"

    def __init__(self, kind: str):
        super().__init__(
            f"The document uses the command {kind!r}, which this installation does not know. "
            "It probably comes from an extension (a UserFunction or plugin) that is not installed here."
        )
        self.kind = kind


class SchemaTooNew(KernelError):
    """A command was written by a newer version than this one understands."""

    code: ClassVar[str] = "schema_too_new"

    def __init__(self, kind: str, found: int, known: int):
        super().__init__(
            f"The document was written by a newer version of Claudia: command {kind!r} has "
            f"schema {found}, this version understands up to {known}. Please update Claudia."
        )
        self.kind, self.found, self.known = kind, found, known


class RetiredSchema(KernelError, ValueError):
    """A command was written in a form this version no longer reads, on purpose: before the first stable release a
    change may retire older forms instead of bringing them up to date (coding standards §4). A ``ValueError``, so a
    document whose log holds one is refused with this reason, and its file is left as it is."""

    code: ClassVar[str] = "retired_schema"

    def __init__(self, kind: str, schema: int, reason: str):
        super().__init__(
            f"The document was written by an earlier version of claudia, whose files are not read any more: {reason} "
            f"(command {kind!r} of schema {schema})."
        )
        self.kind, self.schema, self.reason = kind, schema, reason


class MissingUpcaster(KernelError):
    """A command of an old schema cannot be brought up to date (a bug in the code base)."""

    code: ClassVar[str] = "missing_upcaster"

    def __init__(self, kind: str, schema: int):
        super().__init__(f"No upcaster for command {kind!r} from schema {schema}.")
        self.kind, self.schema = kind, schema


class RevisionMismatch(KernelError):
    """An entry was offered out of order (its revision or parent is not the next one)."""

    code: ClassVar[str] = "revision_mismatch"


class RegionHeld(KernelError):
    """The change would touch a region somebody else holds (a lock)."""

    code: ClassVar[str] = "region_held"

    def __init__(self, holders: Sequence[tuple[str, object]]):
        names = ", ".join(sorted({owner for owner, _ in holders}))
        super().__init__(f"{names} is working there right now. Try again when they are done.")
        self.holders = holders


class WhatIfProposalOutdated(KernelError):
    """A proposal cannot be carried out: somebody has worked on the places it touches (or moved them) since it was made.

    ``conflicts`` are those places, as regions of the proposal's own commands; empty when the line the proposal was
    made on is not the one the document is on any more. Nothing was changed, and nothing is rebased (D263, D1308)."""

    code: ClassVar[str] = "proposal_outdated"

    def __init__(self, conflicts: Sequence[object] = ()):
        self.conflicts = tuple(conflicts)
        super().__init__("the document has changed where this proposal acts since it was made")


class StaleEdit(KernelError):
    """An edit was written against a view that is not part of the document's current line any more.

    Happens to edits in flight when somebody restores a checkpoint or switches the line: the change was meant for
    a state that no longer exists, so it is refused instead of landing on a different one."""

    code: ClassVar[str] = "stale_edit"

    def __init__(self, base: object, line: str):
        super().__init__(
            f"The document changed under you (it now continues on the line “{line}”). "
            "Your change was made on a view that is gone, so it was not applied. Reload the document and try again."
        )
        self.base = base
        self.line = line


class UndoRefused(RegionHeld):
    """Undo or redo would touch a region somebody else holds."""

    code: ClassVar[str] = "undo_refused"


class UndoConflict(KernelError):
    """Undo or redo is not possible without damaging somebody else's later work, or no longer applies at all.

    Like a :class:`Refusal` it reads as the English sentence and keeps the ``template`` and the ``params`` it was made
    from, so that the server can say it in the reader's language (UX-121); a ``reason`` that is an error is said in
    that language too. Made by :meth:`overwrites` and :meth:`no_longer`."""

    code: ClassVar[str] = "undo_conflict"

    def __init__(self, template: str, **params: object):
        super().__init__(template.format(**params) if params else template)
        self.template = template
        self.params = params

    @classmethod
    def overwrites(cls, author: str | None, change: str, step: str, *, redo: bool) -> UndoConflict:
        """``author`` changed what the step ``step`` touches after it (with ``change``): undoing or redoing it would
        overwrite that work."""
        if author is None:
            template = (
                N_("Somebody changed this after you ({change}). Redoing “{step}” would overwrite their work.")
                if redo
                else N_("Somebody changed this after you ({change}). Undoing “{step}” would overwrite their work.")
            )
            return cls(template, change=change, step=step)
        template = (
            N_("{author} changed this after you ({change}). Redoing “{step}” would overwrite their work.")
            if redo
            else N_("{author} changed this after you ({change}). Undoing “{step}” would overwrite their work.")
        )
        return cls(template, author=author, change=change, step=step)

    @classmethod
    def no_longer(cls, step: str, reason: Exception, *, redo: bool) -> UndoConflict:
        """The step ``step`` no longer applies: its command refused with ``reason``."""
        template = (
            N_("“{step}” can no longer be redone: {reason}")
            if redo
            else N_("“{step}” can no longer be undone: {reason}")
        )
        return cls(template, step=step, reason=reason)


class RedactionError(KernelError):
    """A redaction request that cannot be carried out."""

    code: ClassVar[str] = "redaction_error"


class ReplayError(KernelError):
    """Replaying a log failed at one entry (a command that cannot be applied any more)."""

    code: ClassVar[str] = "replay_error"

    def __init__(self, revision: object, cause: BaseException):
        super().__init__(f"Replay failed at revision {revision}: {cause}")
        self.revision = revision
        self.__cause__ = cause


class Refusal(ValueError):
    """A document will not do what a person asked: a name another thing has, a table that cannot be sorted (CODE-78,
    D1510). It reads as the English sentence, and keeps the ``template`` it was made from and the ``params`` that fill
    it in, so that whoever tells the person (the server) can say it in her language. A ``ValueError``, so that every
    ``except ValueError`` catches it as before.

    ``template`` is one plain string literal with ``{name}`` for each parameter, never built at runtime: it is the key
    of its translations, and the extractor of the catalog finds it in the call (``scripts/extract_i18n.py``), or in
    :func:`N_` where it is kept apart from the call. A template without parameters is used as it stands, so braces in
    it need no doubling.

    A check that only a wrong client can fail (a malformed request) stays a plain ``ValueError``: no person meets it."""

    def __init__(self, template: str, **params: object):
        super().__init__(template.format(**params) if params else template)
        self.template = template
        self.params = params


def N_(template: str) -> str:  # noqa: N802 (the name gettext gives this marker)
    """Mark the template of a :class:`Refusal` that is kept apart from its call (in a table of sentences by kind), so
    that the extractor of the catalog finds it; returns it as it is."""
    return template
