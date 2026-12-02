"""What a document says about itself in a file of another program: its title, who made it and when, who changed it
last and when (D411; moved here from claudia-odf-io by E3.17, D1820, since every office format is given it)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DocumentInfo:
    """What a document says about itself. Dates are ISO 8601 (any zone; no zone means UTC, as every time the server
    stamps is); ``None`` is "not known" and leaves the file's own value alone."""

    title: str | None = None
    created: str | None = None
    creator: str | None = None
    modified: str | None = None
    modifier: str | None = None
