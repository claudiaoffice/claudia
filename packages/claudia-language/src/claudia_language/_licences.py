"""Which language data Claudia may ship (D1846): none whose licence forbids commercial use.

Claudia is GPL-3.0, which allows no further restriction such as "not for commercial use"; data under such terms
cannot go into a package Claudia builds. A source is refused when its credit says commercial use is not allowed,
when its licence names a non-commercial or academic-only term, or when it is one of the lists research ticket 15
found to be non-commercial (DeReWo and DeReKo, SUBTLEX taken directly, the Leipzig Wortschatz and Corpora). wordfreq
contains SUBTLEX counts under Marc Brysbaert's permission for any use, with credit, and is not SUBTLEX itself.
"""

from __future__ import annotations

import re
from collections.abc import Mapping

#: Words in a licence that forbid commercial use or limit use to research or teaching.
_RESTRICTED = re.compile(
    r"\bNC\b|-NC-|-NC$|non-?commercial|academic use|research (?:use )?only|educational (?:use|purposes)|personal use",
    re.IGNORECASE,
)
#: Sources whose terms forbid commercial use (research ticket 15), by a word of their name.
_NAMED = re.compile(r"\bDeRe(?:Wo|Ko)|\bSUBTLEX|\bLeipzig", re.IGNORECASE)


def refusal(credit: Mapping) -> str | None:
    """Why the source of ``credit`` (source, licence, commercial_use) may not be shipped, or ``None`` when it may."""
    name, licence = str(credit.get("source", "")), str(credit.get("licence", ""))
    if credit.get("commercial_use") is not True:
        return f"{name}: its licence does not allow commercial use"
    if _RESTRICTED.search(licence):
        return f"{name}: its licence {licence!r} limits its use"
    if _NAMED.search(name):
        return f"{name}: its terms forbid commercial use (research ticket 15)"
    return None
