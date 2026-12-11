"""claudia-fonts: the font collection of a Claudia server (E3.3).

A *collection* is a folder of font files with a ``collection.json`` that states the licence
(:mod:`claudia_fonts.collection`). The :class:`Catalogue` reads collections and knows the fonts a server has, what it
refused and why, and which family stands in for a missing one and how close it is (:mod:`claudia_fonts.catalogue`,
on the table of :mod:`claudia_core.stand_ins`). Two consumers use it
with the same files: clients get WOFF2 web fonts and the CSS for them (:mod:`claudia_fonts.webfonts`), and a
typesetting engine gets a fontconfig setup that shows it exactly these fonts (:mod:`claudia_fonts.fontconfig`). Fonts
are added to a server through its settings with :mod:`claudia_fonts.adding` (check first, then add, D1041).

Open fonts a document asks for are got from the font sources whose list ships with the package
(:mod:`claudia_fonts.sources`, D1807): :func:`get_family` downloads with the function a server gives it and checks
every file the way its source provides them.

It reads no document, and its only network access of its own is :func:`claudia_fonts.starter.fetch`, which an
operator runs to get the pinned starter set of open fonts. It is a library the servers use. It is not part of the kernel
(``claudia-core``), which stays standard-library only.
"""

from claudia_file_writer import FetchError

from ._version import __version__
from .adding import (
    AddRefused,
    FileCheck,
    add_collection,
    check_files,
    clear_unfinished,
    remove_collection,
    rename_collection,
)
from .catalogue import CLOSENESS, DEFAULT_GENERICS, DEFAULT_SUBSTITUTIONS, Catalogue, Closeness, Problem, Resolution
from .collection import COLLECTION_FILE, MAY_GO, Collection, CollectionRecord, MayGo, RecordError
from .font import Axis, FontFile, FontProblem, embedding_rights, read_font, read_font_data
from .fontconfig import JobFonts, write_fontconfig
from .sources import (
    MAX_FAMILY_BYTES,
    MAX_FILE_BYTES,
    Download,
    FontSource,
    FontSources,
    GetRefused,
    SourceFamily,
    SourceFile,
    get_family,
    linked_families,
)
from .starter import LockedCollection, LockedFile, builtin_folder, collection_folders, fetch, read_lock
from .webfonts import NotServable, WebFontCache, font_face_css, to_woff2
from .windows import COMES_WITH_WINDOWS, comes_with_windows, windows_family

__all__ = [
    "CLOSENESS",
    "COLLECTION_FILE",
    "COMES_WITH_WINDOWS",
    "MAX_FAMILY_BYTES",
    "MAX_FILE_BYTES",
    "MAY_GO",
    "AddRefused",
    "Axis",
    "DEFAULT_GENERICS",
    "DEFAULT_SUBSTITUTIONS",
    "Download",
    "Catalogue",
    "Closeness",
    "Collection",
    "CollectionRecord",
    "FetchError",
    "FileCheck",
    "FontFile",
    "FontProblem",
    "FontSource",
    "FontSources",
    "GetRefused",
    "JobFonts",
    "LockedCollection",
    "LockedFile",
    "MayGo",
    "NotServable",
    "Problem",
    "RecordError",
    "Resolution",
    "SourceFamily",
    "SourceFile",
    "WebFontCache",
    "__version__",
    "add_collection",
    "builtin_folder",
    "check_files",
    "clear_unfinished",
    "comes_with_windows",
    "collection_folders",
    "embedding_rights",
    "fetch",
    "font_face_css",
    "get_family",
    "linked_families",
    "read_font",
    "read_font_data",
    "read_lock",
    "remove_collection",
    "rename_collection",
    "to_woff2",
    "windows_family",
    "write_fontconfig",
]
