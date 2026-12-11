"""The sections of a text and moving them (E9.12): what the outline panel shows and, later, the cards of the corkboard
(E16.4, D1105).

* ``sections``: every heading of the main text with its level, the id of its section's last paragraph and how many
  paragraphs the section holds, in reading order; the title starts none. The clients show the words from the
  paragraphs they hold, so typing in a heading needs no new answer.
* ``move_section(heading, before?)``: the section ``heading`` starts goes right before the heading ``before``, or to
  the end of the text without one. One step (``MoveParagraphs``). Only where it keeps its level (D1982): before a
  heading of the same or a higher level, so it never lands inside a section of a lower level nor takes in headings of
  another one; the text before the first heading stays first.

The ai is not given ``move_section`` in this round: its allow-list (SEC-10, D640) does not name it.
"""

from __future__ import annotations

from claudia_composes import MoveParagraphs, TextModel
from claudia_core import Section

from ...i18n import msg
from ...protocol import Context, Effect, MethodTable, RequestError
from ...wire import current_revision, done


def _text(ctx: Context) -> TextModel:
    model = ctx.document.model
    if not isinstance(model, TextModel):
        raise RequestError("command_error", msg("this document is not a text"))
    return model


def plan_move(model: TextModel, heading: str, before: str | None) -> MoveParagraphs:
    """The command that moves the section of ``heading`` before the heading ``before`` (``None``: to the end); refused
    when ``heading`` starts no section or the section would not keep its level there."""
    sections = {section.heading: section for section in model.structure.sections()}
    section = sections.get(heading)
    if section is None:
        raise RequestError("command_error", msg("only a heading starts a section that can be moved"))
    if before is None:
        return MoveParagraphs(heading, section.last, None)
    target = sections.get(before)
    if target is None or target.level > section.level:
        raise RequestError(
            "command_error", msg("a section can only be put before a heading of its own level or a higher one")
        )
    return MoveParagraphs(heading, section.last, before)


def _section_view(section: Section) -> dict:
    return {
        "heading": section.heading,
        "level": section.level,
        "last": section.last,
        "paragraphs": section.paragraphs,
    }


def add_section_methods(table: MethodTable) -> None:
    """Register ``sections`` and ``move_section`` on composes' method table."""

    @table.method("sections", effect=Effect.READ)
    def _sections(ctx):
        """The sections of the text in reading order, each as `{heading, level, last, paragraphs}`: the id of its
        heading, its level (1 or deeper), the id of its last paragraph and how many paragraphs it holds; a section
        comes before the sections inside it. And the revision they are at."""
        found = _text(ctx).structure.sections()
        return {"sections": [_section_view(section) for section in found], "revision": current_revision(ctx)}

    @table.method("move_section", "heading:str before:str? base:revision?", write=True, effect=Effect.COMMAND)
    def _move_section(ctx, *, heading, before, base):
        """Put the section that the heading `heading` starts right before the heading `before`, or at the end of the
        text without one. One step; refused where the section would not keep its level, and where a colleague is
        writing at the place it would land."""
        return done(ctx, plan_move(_text(ctx), heading, before), base)


__all__ = ["add_section_methods", "plan_move"]
