"""The words of a document's fonts on the wire, each defined once: what a family is shown with (D1042) and why a
document does not keep a font (D1048, D1049, D1053, D1056)."""

from __future__ import annotations

from enum import StrEnum

from claudia_fonts import COMES_WITH_WINDOWS


class FontStatus(StrEnum):
    """What a family the styles ask for is shown with here: the glossary's five words."""

    AS_WRITTEN = "as-written"
    KEPT = "kept"
    OTHER_VERSION = "other-version"
    STAND_IN = "stand-in"
    MISSING = "missing"


class Problem(StrEnum):
    """Why a document does not keep a font file it was given."""

    UNREADABLE = "unreadable"
    FORBIDS_EMBEDDING = "forbids-embedding"
    PREVIEW_AND_PRINT = "preview-and-print"
    TOO_LARGE = "too-large"
    DOCUMENT_FULL = "document-full"
    #: the file carried only the letters it used (Word's ``w:subsetted``): new words would fall back to another font,
    #: so it is never kept (the owner's decision of 2026-11-30, D1049)
    SUBSETTED = "subsetted"
    #: a file Add font… was given for one family is a font of another (D1056)
    OTHER_FAMILY = "other-family"


class ServerProblem(StrEnum):
    """Why a font a document may keep may not go to the server."""

    #: Windows or Office supplies it: its licence lets it travel inside a document, not onto a server (D1806)
    COMES_WITH_WINDOWS = COMES_WITH_WINDOWS


#: What a file may have against it and still be kept in the document, or given to the server: a font this document has
#: no more room for may still go to the server (D1057).
MAY_BE_KEPT: frozenset[Problem | None] = frozenset({None})
MAY_GO_TO_SERVER: frozenset[Problem | None] = frozenset({None, Problem.DOCUMENT_FULL})


def may_go_to(problem: Problem | None, server_problem: ServerProblem | None = None) -> list[str]:
    """Where a checked file may go, with what it has against it: ``document``, ``server``, both or neither."""
    places = [
        place for place, allowed in (("document", MAY_BE_KEPT), ("server", MAY_GO_TO_SERVER)) if problem in allowed
    ]
    return [place for place in places if place != "server" or server_problem is None]
