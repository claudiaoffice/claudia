"""The bookmarks of the names in a Word file an import kept, patched in place (E1.13, D1311): see
:mod:`._annotations`."""

from __future__ import annotations

from collections.abc import Mapping
from itertools import count
from typing import Any

from docx.oxml.ns import qn

from ._annotations import Annotations, NameChange, gives_name, name_change, word_bookmark_names
from ._docx_references import bookmarks_around, mark_element


def patch_name_bookmarks(body: Any, baseline, current, notes: Annotations, element_of: Mapping[str, Any]) -> None:  # noqa: ANN001, ANN401
    """Bring the name bookmarks of the paragraphs of ``body`` (the ``w:body``; ``element_of`` has each paragraph of
    ``current`` that is in it) in step with the names of ``current``: a paragraph whose name changed since ``baseline``
    loses the bookmark that gave it the old name and is bookmarked with the one a person gave it, as ``notes`` say."""
    changes = {
        paragraph.id: change
        for paragraph in current.paragraphs
        if paragraph.id in element_of and (change := name_change(baseline, current, notes, paragraph.id))
    }
    for paragraph_id, change in changes.items():
        _drop_old_name(body, element_of[paragraph_id], change)
    given = [paragraph_id for paragraph_id, change in changes.items() if change.new]
    if not given:
        return
    starts = list(body.iter(qn("w:bookmarkStart")))
    taken = [start.get(qn("w:name"), "") for start in starts]
    numbers = [int(number) for start in starts if (number := start.get(qn("w:id"), "")).isdigit()]
    ids = count(max(numbers, default=0) + 1)
    for paragraph_id, word_name in zip(
        given, word_bookmark_names((changes[each].new for each in given), taken), strict=True
    ):
        mark_element(element_of[paragraph_id], word_name, ids)


def _drop_old_name(body: Any, element: Any, change: NameChange) -> None:  # noqa: ANN401
    """Take out of ``element`` the bookmark around its words that gave it the name ``change.old``, with its end."""
    gone = {name for name in bookmarks_around(element) if gives_name(name, change.old, spaces=True)}
    for start in list(element.iter(qn("w:bookmarkStart"))):
        if start.get(qn("w:name")) in gone:
            number = start.get(qn("w:id"))
            start.getparent().remove(start)
            for end in list(body.iter(qn("w:bookmarkEnd"))):
                if end.get(qn("w:id")) == number:
                    end.getparent().remove(end)
