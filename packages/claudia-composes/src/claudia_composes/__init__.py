"""claudia-composes: the text app (E9.1).

model      TextModel, TextObject: paragraphs, authorship, open proposals, styles, and floating objects (E10.16)
anchors    ParagraphAnchor: where an object hangs in a text and how far it floats from there; why it follows the text
commands   the text and structure commands (SetStyle, SetPageSetup, SetLanguage, …), proposals (D63)
page       PageSetup (the kernel's, D917): the paper, orientation, margins and page numbers a text prints on
language   normalize_language, SetLanguage (the kernel's, D917): the language a text is written in (D915)
region     TextRange, and ``word_window``: the ± n words zone around a cursor (D11)
runs       authorship runs (E9.10), kept by the commands so that the log alone rebuilds them
bibtex     read_entry, BibEntry: Claudia's own reader of one BibTeX entry (E9.15, D2182)
bibliography  Bibliography: the entries a text holds, each with an id, a name and a citation key (E9.15, D2183–D2185)
events     what a client that holds the paragraphs needs to follow them
"""

# The object commands, the object types and the object region are shared by all three apps and live in
# ``claudia_core`` (E10.16). They are re-exported here so that an app package names everything it can do.
from claudia_core import (  # noqa: F401
    AddObject,
    DescribeObject,
    LabelsChanged,  # told by the structure every app shares (step C)
    MoveObject,
    ObjectBody,
    ObjectSet,
    Paragraph,
    RemoveObject,
    ResizeObject,
    RotateObject,
    Run,
    SetParagraphStyle,
    SetSnap,
    SetText,
    VisualObject,
    paragraph_for,
)

from . import commands  # noqa: F401  (registers the commands)
from ._version import __version__
from .anchors import DEFAULT_WRAP_GAP, MAX_ANCHOR_OFFSET, MAX_WRAP_GAP, WRAPS, ParagraphAnchor
from .bibliography import Bibliography, BibliographyChanged, KeptEntry, NamedEntry, worked_out_name
from .bibtex import MAX_ENTRY_CHARS, BibEntry, read_entry
from .citations import CITATION_STYLES, DEFAULT_CITATION_STYLE, AuthorYear, CitationStyle, citation_style
from .commands import (
    AcceptProposal,
    AddBibliographyEntry,
    DeleteText,
    InsertText,
    JoinParagraphs,
    MoveParagraphs,
    Propose,
    RemoveBibliographyEntry,
    RenameBibliographyEntry,
    ResolveProposal,
    SetLanguage,
    SetObjectWrap,
    SetPageSetup,
    SetParagraphLanguage,
    SetStyle,
    SetWordsLanguage,
    SetWordStyle,
    SplitParagraph,
)
from .events import FieldsPut, ItemChanged, LanguagesChanged, ParagraphGenerated, ParagraphsMoved, WordStylesChanged
from .language import LanguageError, normalize_language
from .model import (
    BUILTIN_STYLES,
    DEFAULT_LOOK,
    DEFAULT_STYLE,
    TABLE_FRAME_STYLE,
    TABLE_LOOKS,
    TABLE_OBJECT_WIDTH,
    TABLE_ROW_HEIGHT,
    TABLE_STYLE_IDS,
    TEXT_LAYER,
    Proposal,
    TextModel,
    TextObject,
    builtin_styles,
    next_style,
    table_body,
)
from .page import PAPERS, PageSetup, PageSetupError
from .region import TextRange, word_window
from .spans import TextCommand

__all__ = [
    "AuthorYear",
    "CITATION_STYLES",
    "CitationStyle",
    "DEFAULT_CITATION_STYLE",
    "citation_style",
    "__version__",
    "AddBibliographyEntry",
    "BibEntry",
    "Bibliography",
    "BibliographyChanged",
    "KeptEntry",
    "NamedEntry",
    "RemoveBibliographyEntry",
    "RenameBibliographyEntry",
    "worked_out_name",
    "MAX_ENTRY_CHARS",
    "read_entry",
    "AcceptProposal",
    "AddObject",
    "ParagraphAnchor",
    "builtin_styles",
    "BUILTIN_STYLES",
    "DEFAULT_LOOK",
    "TABLE_FRAME_STYLE",
    "TABLE_LOOKS",
    "TABLE_OBJECT_WIDTH",
    "TABLE_ROW_HEIGHT",
    "TABLE_STYLE_IDS",
    "DEFAULT_STYLE",
    "DescribeObject",
    "DeleteText",
    "InsertText",
    "ItemChanged",
    "ParagraphGenerated",
    "ParagraphsMoved",
    "FieldsPut",
    "JoinParagraphs",
    "MoveParagraphs",
    "LanguageError",
    "LanguagesChanged",
    "LabelsChanged",
    "DEFAULT_WRAP_GAP",
    "MAX_ANCHOR_OFFSET",
    "MAX_WRAP_GAP",
    "WRAPS",
    "MoveObject",
    "next_style",
    "table_body",
    "normalize_language",
    "ObjectBody",
    "ObjectSet",
    "PageSetup",
    "PageSetupError",
    "PAPERS",
    "Paragraph",
    "paragraph_for",
    "Propose",
    "RemoveObject",
    "ResizeObject",
    "ResolveProposal",
    "RotateObject",
    "Run",
    "SetLanguage",
    "SetObjectWrap",
    "SetPageSetup",
    "SetParagraphLanguage",
    "SetParagraphStyle",
    "SetSnap",
    "SetStyle",
    "SetText",
    "SetWordsLanguage",
    "SetWordStyle",
    "SplitParagraph",
    "Proposal",
    "TextCommand",
    "TEXT_LAYER",
    "TextModel",
    "TextObject",
    "TextRange",
    "VisualObject",
    "WordStylesChanged",
    "word_window",
]
