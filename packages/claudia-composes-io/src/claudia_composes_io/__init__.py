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

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING, Any

from ._version import __version__

if TYPE_CHECKING:
    from ._annotations import Annotations
    from ._history import export_info
    from ._options import TextOptions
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
    from .office import DOCX, ODT, DocxFormat, OdtFormat

#: Where each name of the package lives: the module it is loaded from when it is first asked for. What describes an
#: export (``Annotations``, ``export_info``, ``TextOptions``) loads without the formats: the server describes one in a
#: document process, and only the worker that writes the file loads python-docx and the OpenDocument writer (#747).
_WHERE: dict[str, str] = {
    "Annotations": "_annotations",
    "export_info": "_history",
    "TextOptions": "_options",
    "UnsupportedEdit": "docx",
    "apply_edits_to_docx": "docx",
    "docx_export_losses": "docx",
    "docx_import_losses": "docx",
    "docx_to_text": "docx",
    "docx_unwritten_changes": "docx",
    "text_to_docx": "docx",
    "apply_edits_to_odt": "odt",
    "odt_export_losses": "odt",
    "odt_import_losses": "odt",
    "odt_to_text": "odt",
    "odt_unwritten_changes": "odt",
    "text_to_odt": "odt",
    "DOCX": "office",
    "ODT": "office",
    "DocxFormat": "office",
    "OdtFormat": "office",
}


def __getattr__(name: str) -> Any:  # noqa: ANN401 - whatever the name is
    """``name`` from the module it lives in, loaded now: the first use of a name of the package."""
    where = _WHERE.get(name)
    if where is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(importlib.import_module(f".{where}", __name__), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted({*globals(), *_WHERE})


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
