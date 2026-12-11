"""claudia-office-io: what every office format shares (E3.17, D1820).

Modules:

office     OfficeFormat, FormatTemplate, ExportJob, Kept, Exported, Reading -- one format behind one interface: read a
file, write a file (the kept original changed in place or a new one), the fonts a file carries
losses     Loss, LossLog, unwritten_changes, NOT_WRITTEN -- what could not be kept, as a list, and what a writer left
out
info       DocumentInfo -- what a document says about itself: its title, who made it and changed it last, and when
retyped    carried_over, UNKNOWN -- what a kept file said of the old words of a paragraph, carried over to its new words
(D2023)

The formats themselves live with their apps: ``claudia_composes_io`` (docx, odt), ``claudia_computes_io`` (xlsx, ods)
and ``claudia_creates_io`` (pptx, odp)."""

from ._version import __version__
from .info import DocumentInfo
from .losses import NOT_WRITTEN, Loss, LossLog, unwritten_changes
from .office import NOT_PATCHED, Exported, ExportJob, FormatTemplate, Kept, OfficeFormat, Reading
from .retyped import UNKNOWN, carried_over

__all__ = [
    "NOT_PATCHED",
    "NOT_WRITTEN",
    "UNKNOWN",
    "DocumentInfo",
    "ExportJob",
    "Exported",
    "FormatTemplate",
    "Kept",
    "Loss",
    "LossLog",
    "OfficeFormat",
    "Reading",
    "__version__",
    "carried_over",
    "unwritten_changes",
]
