"""What a text's export is asked for besides the text (``TextOptions``), apart from the formats that read it: the
server describes an export in the document process, which loads no writer of docx or odt (#705, #747)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from ._annotations import Annotations


@dataclass(frozen=True)
class TextOptions:
    """What a text's export is asked for besides the text: its open proposals as tracked changes, dated with
    ``change_times`` (D411), and the names and descriptions written as bookmarks and comments (``annotations``)."""

    track_proposals: bool = False
    change_times: Mapping[str, str] = field(default_factory=dict)
    annotations: Annotations | None = None
