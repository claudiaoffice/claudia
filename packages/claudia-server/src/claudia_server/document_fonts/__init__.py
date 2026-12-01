"""The fonts of one open document (E3.13 slices g–k; D1042–D1059): what it asks for, which files it was written with,
whether it is shown with them here, the files its windows draw with, and which fonts it may keep.

The server holds fonts; a document keeps only those the server lacks, or that a person asks it to keep. Both come
together here, for one document: the server's catalogue and the fonts the document keeps (read from its file). From
them this package gives the document its pins (the step that first asks for a family records its files, D1043) and says
for every family the styles ask for what it is shown with, in one of five words (:class:`FontStatus`):

``as-written``    the files it was written with are here (or it was never pinned and the server has the family)
``kept``          the document holds those files itself
``other-version`` the family is here, other files than those it was written with
``stand-in``      not here; a font with the same widths is shown, so lines and pages break the same
``missing``       not here, nothing with its widths either

The windows draw a document with the very files it is shown with here (``shown_with``), and print with them too; they
get them through the document's own connection (``font_file``), never through the server's public font routes, so a
font this server keeps for its own people reaches the document's people and nobody else (D1045).

A font comes into a document through one door, :meth:`DocumentFonts.keep`, which checks it against what may be kept
(D1048) and says for each file it refuses why (:class:`Problem`): ``unreadable`` (no font, or a damaged one),
``forbids-embedding``, ``preview-and-print`` (its maker allows a document only to be shown and printed with it, not
edited), ``too-large`` (over :data:`~claudia_core.MAX_KEPT_FONT_BYTES`) or ``document-full`` (the document would keep
more than :data:`~claudia_core.MAX_KEPT_FONTS_BYTES` in all). An import keeps the fonts its file carries this way, but
not those of a family the server has, nor a font the file carried only the letters of (``subsetted``, Word's
``w:subsetted``) (:meth:`DocumentFonts.keep_carried`).

A person brings a font with Add font… (D1056): :meth:`DocumentFonts.check` says what each file is and whether the
document may keep it (also ``other-family``: a font of another family than the one asked for) and changes nothing;
the files that pass are held a while, and the second step keeps them in the document (:meth:`DocumentFonts.keep_step`)
or gives them to the server (:meth:`DocumentFonts.checked_to_server`, :meth:`DocumentFonts.on_server_step`), which also
takes a font the document keeps (Add to server…, :meth:`DocumentFonts.kept_to_server`, D1058). A font that may only stay
on this server never leaves with the document (D1059).

The modules: ``words`` (the status words and the reasons), ``here`` (what is where, at one look), ``rows`` (the lines of
Fonts…), ``keeping`` (what a document may keep), ``adding`` (Add font… and Add to server…), ``fonts``
(:class:`DocumentFonts`, which brings them together for one document) and ``methods`` (the methods a window calls).
"""

from .fonts import DocumentFonts
from .methods import add_fonts_in_document_methods
from .words import FontStatus, Problem

__all__ = ["DocumentFonts", "FontStatus", "Problem", "add_fonts_in_document_methods"]
