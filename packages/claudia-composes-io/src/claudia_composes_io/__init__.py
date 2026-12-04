"""claudia-composes-io: docx and odt import/export for the text app, outside the kernel (E9.5, D147, D217, D401).

Docx first, as a first slice: a minimal base export (``text_to_docx``) with tracked changes as an additive
extension python-docx itself cannot write (D147), a real import (``docx_to_text``), and an edit-and-reexport path
(``apply_edits_to_docx``) that patches only what changed onto the original bytes instead of rebuilding from the
model alone, so content claudia never modeled survives (D217).

Odt is the ODF-first story of E9.5 (D5, D70), with maximum preservation from the start (D401): the same three
paths (``text_to_odt``, ``odt_to_text``, ``apply_edits_to_odt``) over ``claudia-odf-io``, with a list of what a
file could not hold in each direction (``odt_export_losses``, ``odt_import_losses``).

The names, by kind::

   docx   text_to_docx, docx_to_text, apply_edits_to_docx, docx_import_losses, docx_export_losses,
          docx_unwritten_changes, UnsupportedEdit
   odt    text_to_odt, odt_to_text, apply_edits_to_odt, odt_import_losses, odt_export_losses (D401),
          odt_unwritten_changes
   names  Annotations -- the names and descriptions an export writes as bookmarks and review comments (E1.13)
   log    export_info -- the dates and people of a document, and when each proposal was made, from its log (D411)
"""

from ._annotations import Annotations
from ._history import export_info
from ._version import __version__
from .docx import (
    UnsupportedEdit,
    apply_edits_to_docx,
    docx_export_losses,
    docx_import_losses,
    docx_to_text,
    docx_unwritten_changes,
    text_to_docx,
)
from .odt import (
    apply_edits_to_odt,
    odt_export_losses,
    odt_import_losses,
    odt_to_text,
    odt_unwritten_changes,
    text_to_odt,
)
from .office import DOCX, ODT, DocxFormat, OdtFormat, TextOptions

__all__ = [
    "DOCX",
    "ODT",
    "DocxFormat",
    "OdtFormat",
    "TextOptions",
    "__version__",
    "Annotations",
    "UnsupportedEdit",
    "apply_edits_to_docx",
    "apply_edits_to_odt",
    "docx_export_losses",
    "docx_import_losses",
    "docx_to_text",
    "docx_unwritten_changes",
    "export_info",
    "odt_export_losses",
    "odt_import_losses",
    "odt_to_text",
    "odt_unwritten_changes",
    "text_to_docx",
    "text_to_odt",
]
