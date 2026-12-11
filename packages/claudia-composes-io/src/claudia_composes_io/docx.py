"""Converting between a :class:`~claudia_composes.TextModel` and docx, with open proposals as native tracked
changes, and a real edit-and-reexport path that keeps what claudia never modeled (D135, D217).

``text_to_docx`` is a minimal base export (paragraphs, built-in styles mapped to Word's own) -- not the ODF-first,
loss-reporting import/export story of E9.5 (D5, D70). What it adds beyond the base is the additive extension the
spike validated: python-docx has no way to read or write ``w:ins``/``w:del`` (tracked changes), so a proposal's
``original``/``replacement`` is written directly as a tracked deletion and insertion by building the two elements
with ``docx.oxml.OxmlElement`` -- python-docx's own documented escape hatch for markup it does not model -- and
appending them to the paragraph's element. A proposal becomes something a reviewer can Accept or Reject in Word
like any other tracked change, even though Claudia's own UI shows it as a proposal.

``docx_to_text`` is the reverse: a docx's paragraphs become a :class:`TextModel`, Word's built-in styles mapped
back. ``apply_edits_to_docx`` closes the loop D217 set out to fix: re-exporting an *edited* imported document by
patching only the changed paragraphs onto the original bytes (through ``claudia_opc_io.reconcile``), instead of
rebuilding the file from the model alone and losing everything claudia never modeled -- a table, an image, a
custom style. Paragraphs can be changed, added and removed; paragraphs cannot be moved (D456).
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass
from io import BytesIO
from itertools import count
from typing import Any, cast

from claudia_office_io import DocumentInfo, Loss, LossLog, Reading
from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.oxml.xmlchemy import BaseOxmlElement
from docx.text.paragraph import Paragraph as DocxParagraph

from claudia_composes import (
    DEFAULT_STYLE,
    TABLE_STYLE_IDS,
    Paragraph,
    ParagraphAnchor,
    Proposal,
    TextModel,
    builtin_styles,
)
from claudia_core import (
    MAX_LIST_LEVEL,
    ListItem,
    Rasterise,
    RefField,
    StyleBook,
    TableDef,
    VisualObject,
    plain,
    primitive,
)
from claudia_odf_io import is_written, look_of, stamp_office_meta
from claudia_opc_io import docx_fonts_in, owns, reconcile

from ._annotations import Annotations, name_paragraphs, word_bookmark_names
from ._boxes import box_losses
from ._boxes import has_references as has_box_references
from ._docx_boxes import BoxEdits, BoxWriter, FileBox, file_boxes, restyled_words
from ._docx_comments import write_comment
from ._docx_contents import body_order, write_contents
from ._docx_fonts import own_fonts, style_fonts
from ._docx_languages import LanguageReader, language_only, language_only_tag, stated_looks
from ._docx_links import Carried, carry_links
from ._docx_lists import ListReading, ListWriter, numbering_in, read_lists
from ._docx_names import patch_name_bookmarks
from ._docx_package import PackageParts
from ._docx_paragraphs import hidden_content, place, remove
from ._docx_pictures import (
    FilePicture,
    PictureEdits,
    PictureWriter,
    file_pictures,
    unheld_pictures,
)
from ._docx_references import (
    bookmark_name,
    bookmarks_around,
    bookmarks_starting,
    has_references,
    mark_targets,
    read_words,
    reference_runs,
    swap_fields,
)
from ._docx_runs import add_runs, clear_runs, run_looks
from ._docx_setup import Setup, forget_the_template, read_setup, write_language, write_page
from ._docx_styles import WORD_NAMES, ParagraphStyles, WordNames, unsaid_of, write_styles
from ._docx_tables import read_tables, write_table
from ._docx_word_styles import WORD_STYLE_TAGS, WordStyleReader, styled_looks, write_word_styles
from ._fonts import take_fonts
from ._languages import ReadLanguages, languages_of, restated, stated
from ._own_styles import OwnStyles
from ._pictures import picture_losses, pictures_of
from ._proposals import WhenMade, open_replacements, when_made
from ._references import ReadReference, with_references
from ._style_look import look_for
from ._tables import put_tables, table_changes, table_styles, tables_after
from ._unwritten import DOCX_WRITTEN, text_unwritten_changes
from ._word_styles import restyled, unchanged_word_styles, used_word_styles, with_word_styles, word_styles_of_chars

#: Word's names of the built-in styles mapped back to them, for import: any other name (a custom style, or no style at
#: all) becomes body text and is reported -- the same fallback ``text_to_docx`` uses on the way out.
_CLAUDIA_STYLE = {word_name: claudia_id for claudia_id, word_name in WORD_NAMES.items()}


class UnsupportedEdit(Exception):
    """Raised by :func:`apply_edits_to_docx` for an edit it cannot patch onto the original file: paragraphs moved
    relative to each other, and a baseline that is not what the file holds. Changing, adding and removing paragraphs
    is supported (D456)."""


def text_to_docx(
    model: TextModel,
    *,
    track_proposals: bool = True,
    change_times: Mapping[str, str] | None = None,
    rasterise: Rasterise | None = None,
    info: DocumentInfo | None = None,
    annotations: Annotations | None = None,
) -> bytes:
    """``model`` as docx bytes: one paragraph of the file per paragraph. When ``track_proposals`` (the default), every
    open proposal that proposes a replacement is written as a tracked change instead of being silently dropped; a
    remark (no replacement) carries no text to track and is left out, same as a withdrawn or resolved proposal.
    ``change_times`` has when each proposal was made, by id, and dates its tracked change; one with no time is written
    without a date, which Word shows as undated (D411). The pictures floating over the text (an image, a container) are
    written as anchored drawings in the paragraph they hang from, with their alt text; an SVG is shown by the picture
    ``rasterise`` draws of it, or else by an empty one (D464). The file says in its properties who made the document and
    when and who changed it last, from ``info``; what ``info`` does not know it leaves out (D466). The tables of the
    text are written as real tables after the paragraph they hang from (E9.32, D1214). ``annotations`` says which
    paragraphs are bookmarked with the name a person gave them and which get a review comment with what a person wrote
    about them (E1.13); without it neither is written."""
    document = Document()
    write_page(document, None, model.page)
    write_language(document, model.language)
    forget_the_template(document)
    names = WordNames(model.styles, taken=_structural_styles(document))
    write_styles(document, model.styles, names, model.palette.colours())
    word_ids = write_word_styles(document, model.styles, model.palette.colours(), used_word_styles(model))
    by_paragraph = open_replacements(model, track=track_proposals)
    change_ids, when = count(1), when_made(change_times)
    lists = ListWriter(document, model.lists, model.schemes)
    write_style_numbering(document, model.styles, names, lists)
    pictures = PictureWriter(document, rasterise)
    entries, shown = model.structure.all_entries(), model.structure.shown()
    targets = _targets(model)
    bookmarks = count(1)
    notes = annotations or Annotations()
    given = [paragraph.id for paragraph in model.paragraphs if paragraph.id in notes.names]
    word_names = dict(zip(given, word_bookmark_names(notes.names[each] for each in given), strict=True))
    boxes = BoxWriter(document, names, model, pictures)
    style_ids = _style_ids(document, names)
    for paragraph in model.paragraphs:
        docx_paragraph = document.add_paragraph(style=names.of(paragraph.style))
        if paragraph.generated is not None:
            write_contents(document, docx_paragraph, paragraph.generated, entries.get(paragraph.id, ()), style_ids)
            _write_tables(document, model, paragraph.id, style_ids)
            continue
        if paragraph.item is not None:
            lists.write(docx_paragraph, paragraph.item)
        marks = _floating_runs(model, paragraph.id, pictures, boxes)
        _fill_paragraph(
            docx_paragraph,
            paragraph.text,
            by_paragraph.get(paragraph.id, []),
            change_ids,
            when,
            marks,
            looks=_stated(paragraph, word_ids),
        )
        if paragraph.fields:
            said = shown.get(paragraph.id, ())
            swap_fields(
                docx_paragraph, [reference_runs(f, s, targets) for f, s in zip(paragraph.fields, said, strict=True)]
            )
        if paragraph.id in targets:
            mark_targets(docx_paragraph, bookmark_name(paragraph.id), bookmarks)
        if paragraph.id in word_names:
            mark_targets(docx_paragraph, word_names[paragraph.id], bookmarks)
        if text := notes.comments.get(paragraph.id):
            write_comment(document, docx_paragraph, text, notes)
        _write_tables(document, model, paragraph.id, style_ids)
    out = BytesIO()
    document.save(out)
    return stamp_office_meta(out.getvalue(), info)


def _write_tables(
    document: Any,  # noqa: ANN401
    model: TextModel,
    paragraph_id: str,
    style_ids: Callable[[str], str | None],
) -> None:
    """The tables that hang from the paragraph ``paragraph_id``, one after the other right after it. Two tables with
    nothing between them would be one table to Word, so an empty paragraph keeps them apart."""
    for number, definition in enumerate(tables_after(model, paragraph_id)):
        if number:
            document.add_paragraph()
        write_table(document, model, definition, style_ids)


def _floating_runs(
    model: TextModel, paragraph_id: str, pictures: PictureWriter, boxes: BoxWriter
) -> list[tuple[int, Any]]:
    """The runs of what floats over the paragraph ``paragraph_id`` (pictures and boxes, the one in front last), each
    with the character it stands at."""
    assets = {obj.id: asset for obj, asset in pictures_of(model, paragraph_id)}
    runs = []
    for object_id in model.stack_of(paragraph_id):
        obj = model.get_object(object_id)
        if object_id in assets:
            runs.append((obj.anchor.offset, pictures.run(obj, assets[object_id])))
        elif is_written(obj):
            runs.append((obj.anchor.offset, boxes.run(obj)))
    return runs


def _patch_lists(
    document: Any, paragraphs: list[Any], baseline: TextModel, current: TextModel, names: WordNames, owned: set[str]
) -> ListWriter:
    """The list writer of a kept file, with the lists whose look changed drawn again and the numbering of the styles
    that changed written (``owned`` gets the parts it rewrote)."""
    lists = ListWriter(document, current.lists, current.schemes, read_lists(paragraphs, numbering_in(document)).num_of)
    for list_id in baseline.lists.ids():
        if list_id in current.lists and _drawn(current, list_id) != _drawn(baseline, list_id):
            lists.restyle(list_id)
    kept_styles = [style.id for style in current.styles if style.id in baseline.styles]
    renumbered = [i for i in kept_styles if _numbering(current, i) != _numbering(baseline, i)]
    if renumbered:
        write_style_numbering(document, current.styles, names, lists, renumbered)
        owned.add("word/styles.xml")
    return lists


def _targets(model: TextModel) -> set[str]:
    """The paragraphs of the text that a reference points at: they get a bookmark."""
    paragraphs = {paragraph.id for paragraph in model.paragraphs}
    return {
        f.target
        for paragraph in model.paragraphs
        for f in paragraph.fields
        if isinstance(f, RefField) and f.target in paragraphs
    }


def _patch_setup(document: Any, baseline: TextModel, current: TextModel) -> tuple[WordNames, set[str]]:
    """Write the page, the language and the styles that changed; the Word names of the styles, and the parts of the
    package that changed with them."""
    owned: set[str] = set()
    if baseline.page != current.page:
        owned |= write_page(document, baseline.page, current.page)
    if baseline.language != current.language:
        write_language(document, current.language)
        owned.add("word/styles.xml")
    names = _word_names(document, current, baseline)
    if _write_changed_styles(document, baseline, current, names):
        owned |= {"word/styles.xml", "word/settings.xml"}
    return names, owned


def _kept_tables(document: Any, baseline: TextModel) -> dict[str, Any]:  # noqa: ANN401
    """The ``w:tbl`` of each table the text had of ``document`` (by its id), when the file holds exactly the tables
    ``baseline`` has; else :class:`UnsupportedEdit`."""
    read = [(each.element, definition) for each, definition in read_tables(document, baseline.language) if definition]
    found = {definition.id: element for element, definition in read}
    if found.keys() != baseline.tables.keys() or any(baseline.tables[d.id] != d for _, d in read):
        raise UnsupportedEdit("the text the edits are measured from is not what the file holds")
    return found


def _patch_tables(
    document: Any,  # noqa: ANN401
    baseline: TextModel,
    current: TextModel,
    file_tables: dict[str, Any],
    elements: dict[str, Any],
    style_ids: Callable[[str], str | None],
) -> None:
    """Keep the tables of a kept file in step (E9.32): where the tables of a paragraph changed, those it had leave the
    file and those it has now are written right after it; every other table is left as it is, and so is each table of
    the file that is not regular. What a table looks like is not compared: a table whose look alone changed stays as it
    was written."""
    for paragraph_id, (before, after) in table_changes(baseline, current).items():
        for definition in before:
            element = file_tables[definition.id]
            element.getparent().remove(element)
        anchor = elements[paragraph_id] if after else None
        for number, definition in enumerate(after):
            if number and anchor is not None:
                separator = OxmlElement("w:p")
                anchor.addnext(separator)
                anchor = separator
            anchor = write_table(document, current, definition, style_ids, after=anchor)


class _ParagraphWriter:
    """Writes the paragraphs that were added or changed into a kept document, as paragraphs of the file."""

    def __init__(
        self,
        document: Any,
        names: WordNames,
        lists: ListWriter,
        replacements: dict[str, list[Proposal]],
        when: WhenMade,
        losses: LossLog | None,
        marks: Mapping[str, list[tuple[int, Any]]],
        word_ids: Mapping[str, str] | None = None,
    ) -> None:
        self.document, self.names, self.lists = document, names, lists
        self.word_ids = word_ids or {}  # the Word style id of each word style written (E9.35)
        self.marks = marks  # the pictures of each paragraph that are written with its words (by paragraph id)
        self.replacements, self.when, self.losses = replacements, when, losses
        self.change_ids = count(1)

    def add(self, paragraph: Paragraph, after: Any, before: Any) -> Any:
        """A new paragraph of the file for ``paragraph`` after the element ``after`` or else before ``before``; its
        element."""
        docx_paragraph = self.document.add_paragraph(style=self.names.of(paragraph.style))
        place(docx_paragraph._p, after, before)
        if paragraph.style not in self.names and self.losses is not None:
            self.losses.add("style", paragraph.style)
        if paragraph.item is not None:
            self.lists.write(docx_paragraph, paragraph.item)
        self._fill(docx_paragraph, paragraph)
        return docx_paragraph._p

    def edit(self, docx_paragraph: DocxParagraph, before: Paragraph, after: Paragraph) -> Any:
        """``docx_paragraph`` as the changes from ``before`` to ``after`` have it (as it is when there are none); its
        element."""
        if before == after and after.id not in self.replacements:
            return docx_paragraph._p  # neither the text/style nor its proposals changed: leave it exactly as it is
        if before.style != after.style:  # a style the model does not know stays as the file has it
            docx_paragraph.style = self.names.of(after.style)
        if before.item != after.item:
            self.lists.write(docx_paragraph, after.item)
        looks: list[Any] | None = run_looks(docx_paragraph._p, before.text, after.text)
        carried, dropped = carry_links(
            docx_paragraph._p,
            before.text,
            after.text,
            [(s.anchor.start, s.anchor.end) for s in self.replacements.get(after.id, [])],
        )
        if dropped and self.losses is not None:
            self.losses.add("removed-link", count=dropped)
        if restated(before, after):
            looks = stated_looks(after.text, languages_of(after), looks)  # the languages as the text states them now
        if restyled(before, after):
            looks = styled_looks(after.text, [self.word_ids.get(s or "") for s in word_styles_of_chars(after)], looks)
        clear_runs(docx_paragraph)
        self._fill(docx_paragraph, after, carried, looks)
        return docx_paragraph._p

    def _fill(
        self,
        docx_paragraph: DocxParagraph,
        paragraph: Paragraph,
        carried: list[Carried] | None = None,
        looks: Sequence[Any] | None = None,
    ) -> None:
        _fill_paragraph(
            docx_paragraph,
            paragraph.text,
            self.replacements.get(paragraph.id, []),
            self.change_ids,
            self.when,
            self.marks.get(paragraph.id, []),
            carried,
            looks if looks is not None else _stated(paragraph, self.word_ids),
        )


def _stated(paragraph: Paragraph, word_ids: Mapping[str, str]) -> list[Any] | None:
    """The run properties of each character of a paragraph written anew: the languages it states (E17.7, D1844) and
    the character styles of its word styles (``word_ids``: their Word style ids, E9.35); ``None`` when it states and
    styles nothing, so that its words are written plain."""
    languages = languages_of(paragraph)
    looks = stated_looks(paragraph.text, languages) if any(languages) else None
    return styled_looks(paragraph.text, [word_ids.get(s or "") for s in word_styles_of_chars(paragraph)], looks)


def _remove_paragraph(element: Any, losses: LossLog | None) -> None:
    if losses is not None:
        for kind in hidden_content(element):
            losses.add(f"removed-{kind}")
    remove(element)


def _structural_styles(document: Any) -> set[str]:  # noqa: ANN401
    """The names of the styles of a new file that give a paragraph its place in the document (an outline level, a
    list): a style of the text by such a name would make its paragraphs headings or items. The template's other
    styles are no one's, so a style of the text with the name of one ("Footer") takes it over (CODE-138)."""
    structural = (qn("w:outlineLvl"), qn("w:numPr"))
    return {
        style.name
        for style in document.styles
        if (properties := style.element.find(qn("w:pPr"))) is not None
        and any(child.tag in structural for child in properties)
    }


def _word_names(document: Any, model: TextModel, baseline: TextModel | None = None) -> WordNames:  # noqa: ANN401
    """The Word name of each style of ``model``, none of them one that ``document`` has for another style: a style the
    file has under the name ``baseline`` (the model it was read as) gives the style of that id is that style."""
    own = set() if baseline is None else {WordNames(baseline.styles).of(style.id) for style in baseline.styles}
    return WordNames(model.styles, taken={style.name for style in document.styles} - own)


def _fill_paragraph(
    paragraph: DocxParagraph,
    text: str,
    proposals: list[Proposal],
    change_ids: Iterator[int],
    when: WhenMade,
    marks: list[tuple[int, Any]] | None = None,
    carried: list[Carried] | None = None,
    looks: Sequence[Any] | None = None,
) -> None:
    """Write ``text`` into ``paragraph`` with its proposals as tracked changes and ``marks`` (``(offset, run)``: the
    pictures) after the characters they stand behind; one that stands inside words a tracked change deletes follows the
    change. A ``carried`` link (IEW-01) stands in the place of its own words, which are not written again. ``looks``
    gives each character the run properties it is written with (CODE-145, D2023); without it the words are plain."""
    looks = looks if looks is not None else [None] * len(text)
    waiting = sorted(
        [(offset, run, 0) for offset, run in marks or []]
        + [(link.start, link.element, link.length) for link in carried or []],
        key=lambda mark: mark[0],
    )
    position = 0
    element = paragraph._p  # python-docx's own documented way to reach markup it does not model (its FAQ)

    def release() -> None:
        nonlocal position
        while waiting and waiting[0][0] <= position:
            _, found, held = waiting.pop(0)
            element.append(found)
            position += held

    def write(end: int) -> None:
        nonlocal position
        while position < end:
            release()
            cut = min(end, waiting[0][0]) if waiting else end
            add_runs(paragraph, text[position:cut], looks[position:cut])
            position = cut
        release()

    for proposal in proposals:
        start, stop = proposal.anchor.start, proposal.anchor.end
        if start < position or stop > len(text):
            continue  # the anchor no longer matches this text; skip it rather than guess where it went
        write(start)
        deleted = text[start:stop]
        if deleted:
            element.append(
                _tracked_change("w:del", next(change_ids), proposal.author, deleted, when(proposal), deleted=True)
            )
        if proposal.replacement:
            element.append(
                _tracked_change("w:ins", next(change_ids), proposal.author, proposal.replacement, when(proposal))
            )
        position = stop
    write(len(text))
    for _, run, _ in waiting:
        element.append(run)


def _tracked_change(
    tag: str, change_id: int, author: str | None, text: str, date: str | None, *, deleted: bool = False
) -> BaseOxmlElement:
    """A ``w:ins`` or ``w:del`` wrapping one run of ``text`` (``w:delText`` when ``deleted``, per the schema)."""
    # OxmlElement's own return type is `BaseOxmlElement | etree._Element`: the fallback branch is for a tag python-
    # docx has no custom class for, which none of ``w:ins``/``w:del``/``w:r``/``w:t``/``w:delText`` are (all
    # standard WordprocessingML elements it registers), so the narrower type is what every one of these calls
    # actually returns at runtime.
    change = cast(BaseOxmlElement, OxmlElement(tag))
    change.set(qn("w:id"), str(change_id))
    change.set(qn("w:author"), author or "Claudia AI")
    if date:
        change.set(qn("w:date"), date)
    run = OxmlElement("w:r")
    run_text = OxmlElement("w:delText" if deleted else "w:t")
    run_text.set(qn("xml:space"), "preserve")
    run_text.text = text
    run.append(run_text)
    change.append(run)
    return change


def docx_to_text(docx_bytes: bytes) -> TextModel:
    """``docx_bytes`` as a :class:`~claudia_composes.TextModel`: one paragraph of the text per paragraph of the file, in
    order, Word's names of claudia's built-in styles mapped back to them ("Normal" and no style at all are body text),
    each of those styles with the font the file gives it (E3.13: a style's own, the one it is based on, the document
    defaults, a theme font). Any other paragraph style of the file -- a custom one, or one of Word's own like "Footer"
    -- is a style of the document of that name, based on the style its Word style is based on, with the font it names
    itself (CODE-138, D2024). A
    picture the model can show as it is (an image the app decodes, not cropped or flipped, in its own proportions) comes
    in as an image object hanging from its paragraph, with its alt text (D464). A regular table (E9.32, D1214: a
    rectangular grid of cells with at most one paragraph of words each) is an own table that hangs from the paragraph it
    follows; any other table is left in the file and listed by :func:`docx_import_losses`. A tracked change's own text
    is not seen here: python-docx's own ``paragraph.text`` already skips it (only runs that are direct children of the
    paragraph count), and re-importing an existing tracked change is not this slice's job."""
    return _text_of(_open(docx_bytes))


def read_docx(docx_bytes: bytes) -> Reading:
    """The model of ``docx_bytes`` (:func:`docx_to_text`), what it does not show (:func:`docx_import_losses`) and the
    fonts it carries, from one reading of the file (PERF-18, PERF-24)."""
    opened = _open(docx_bytes)
    fonts = docx_fonts_in(PackageParts(opened.document.part.package))
    return Reading(_text_of(opened), _losses_of(opened), fonts)


@dataclass(frozen=True)
class _Opened:
    """A docx as both the model and its losses read it: the parsed file and what each of them finds in it."""

    document: Any
    lists: ListReading
    setup: Setup
    pictures: list[FilePicture]
    boxes: list[FileBox]
    #: what the file says of the language of each character of each paragraph of the body, by its ``w:p`` (E17.7)
    languages: dict[Any, ReadLanguages]


def _open(docx_bytes: bytes) -> _Opened:
    document = Document(BytesIO(docx_bytes))
    reader = LanguageReader(document)
    return _Opened(
        document,
        read_lists(document.paragraphs, numbering_in(document)),
        read_setup(document),
        file_pictures(document),
        file_boxes(document),
        {each._p: reader.read(each) for each in document.paragraphs},
    )


def _style_languages(opened: _Opened) -> Counter[str]:
    """How many paragraphs state a language that came from each style of the file (D1844: the one loss)."""
    found: Counter[str] = Counter()
    for paragraph in opened.document.paragraphs:
        read = opened.languages[paragraph._p]
        if not read.styles:
            continue
        language, runs = stated(read, plain(paragraph.text), opened.setup.language)
        if language is not None or any(run.language is not None for run in runs):
            found.update(read.styles)
    return found


def _word_bases(document: Any) -> dict[str, str | None]:  # noqa: ANN401
    """Every paragraph style of ``document`` by its name, with the name of the style it is based on."""
    return {
        style.name: style.base_style.name if style.base_style is not None else None
        for style in document.styles
        if style.type == WD_STYLE_TYPE.PARAGRAPH
    }


def _text_of(opened: _Opened) -> TextModel:
    document, reading, setup = opened.document, opened.lists, opened.setup
    styles = builtin_styles()
    numbered: dict[str, str] = {}  # the list a heading style is numbered in, by style id
    paragraphs = []
    docx_paragraphs = document.paragraphs
    tables = count(len(docx_paragraphs) + 1)  # a table of contents' id comes after every paragraph's
    marked: dict[str, str] = {}  # the paragraph each bookmark starts, by name
    named: dict[str, list[str]] = {}  # the bookmarks around the words of exactly one paragraph, by its id
    referring: list[tuple[int, list[ReadReference]]] = []
    paragraph_styles = ParagraphStyles()
    own = OwnStyles(styles, _word_bases(document), _CLAUDIA_STYLE.get, str)
    word_styles = WordStyleReader(document, styles)  # the file's character styles become word styles (E9.35, D2243)
    for at, toc in body_order(document):
        if toc is not None:
            paragraphs.append(Paragraph(f"b{next(tables)}", DEFAULT_STYLE, generated=toc))
            continue
        assert at is not None  # a paragraph of the body
        index, docx_paragraph = at + 1, docx_paragraphs[at]
        style = paragraph_styles.of(docx_paragraph)
        style_id = own.of(style.name) if style is not None else DEFAULT_STYLE
        text, found = (
            read_words(docx_paragraph._p) if has_references(docx_paragraph._p) else (plain(docx_paragraph.text), [])
        )
        for name in bookmarks_starting(docx_paragraph._p):
            marked[name] = f"b{index}"
        if around := bookmarks_around(docx_paragraph._p):
            named[f"b{index}"] = around
        if found:
            referring.append((len(paragraphs), found))
        language, runs = stated(opened.languages[docx_paragraph._p], text, setup.language)
        runs = with_word_styles(runs, text, word_styles.read(docx_paragraph))
        item = reading.items.get(docx_paragraph._p)
        if _style_numbers(docx_paragraph._p in reading.styled, styles, style_id, item, numbered):
            item = None  # the style numbers it: Word's numbered headings
        paragraphs.append(Paragraph(f"b{index}", style_id, text, runs, item, language=language))
    for at, found in referring:  # now that every bookmark is known
        paragraphs[at] = with_references(paragraphs[at], found, marked)
    model = TextModel(
        paragraphs or None,
        styles,
        page=setup.page,
        language=setup.language,
        lists=reading.book if paragraphs else None,
        schemes=reading.schemes,
    )
    for style_id, list_id in numbered.items():
        model.styles.set_numbering(style_id, list_id)
    take_fonts(model, style_fonts(document, WORD_NAMES))
    take_fonts(model, own_fonts(document, own.file_names()))
    floating: list[tuple[int, int, int, FilePicture | FileBox]] = [
        (each.paragraph, each.offset, 0, each) for each in opened.pictures
    ]
    floating += [(each.paragraph, each.offset, 1, each) for each in opened.boxes]
    for _, _, _, each in sorted(floating, key=lambda found: found[:3]):
        if isinstance(each, FileBox):
            if each.body.shape is not None and each.body.shape not in model.shapes:
                model.shapes.define(primitive(each.body.shape))
        elif each.asset.id not in model.images:
            model.images.define(each.asset)
        model.insert_object(
            VisualObject(
                each.body,
                ParagraphAnchor(
                    f"b{each.paragraph + 1}", each.offset, wrap=each.wrap, gap=each.gap, dx=each.dx, dy=each.dy
                ),
            )
        )
    put_tables(model, _file_tables(document, model, setup.language))
    name_paragraphs(model, named, spaces=True)
    return model


def _file_tables(document: Any, model: TextModel, language: str | None) -> list[tuple[str, int, TableDef]]:  # noqa: ANN401
    """The regular tables of the file with the paragraph each follows (E9.32): what the text holds of its tables."""
    by_id = {paragraph.id: paragraph for paragraph in model.paragraphs}
    placed = []
    for each, definition in read_tables(document, language):
        if definition is not None and each.paragraph is not None:
            paragraph = by_id[f"b{each.paragraph + 1}"]
            placed.append((paragraph.id, len(paragraph.text), definition))
    return placed


def _style_ids(document: Any, names: WordNames) -> Callable[[str], str | None]:
    """The Word style id of a style of the model, for a paragraph written by hand (``None``: the default)."""
    ids = {s.name: s.style_id for s in document.styles if s.type == WD_STYLE_TYPE.PARAGRAPH}
    return lambda style_id: ids.get(names.of(style_id)) if style_id in names else None


def _style_numbers(
    styled: bool, styles: StyleBook, style_id: str, item: ListItem | None, numbered: dict[str, str]
) -> bool:
    """Is ``item``, which a paragraph has from its Word style (``styled``), the numbering of a heading style: the list
    level below the style's heading level, in the list the style was first seen numbered in? ``numbered`` collects the
    list of each such style."""
    if item is None or not styled:
        return False
    level = styles.heading_level(style_id)
    if level is None or level < 1 or item.level != min(level - 1, MAX_LIST_LEVEL):
        return False
    return numbered.setdefault(style_id, item.list) == item.list


def write_style_numbering(
    document: Any, book: StyleBook, names: WordNames, lists: ListWriter, only: Collection[str] | None = None
) -> None:
    """Number the Word styles of the heading styles that ``book`` numbers (a ``w:numPr`` at the level below the
    heading level), and say "not numbered" (``w:numId`` 0) for a heading style whose parent is numbered and which is
    not. ``only``: just these style ids."""
    word_styles = {s.name: s for s in document.styles if s.type == WD_STYLE_TYPE.PARAGRAPH}
    for style in book:
        level = book.heading_level(style.id) if style.kind == "paragraph" else None
        word = word_styles.get(names.of(style.id)) if style.id in names else None
        if word is None or not level or (only is not None and style.id not in only):
            continue
        properties = word.element.get_or_add_pPr()
        properties._remove_numPr()
        numbering = book.numbering(style.id)
        if numbering is not None and numbering in lists.book:
            said = properties.get_or_add_numPr()
            said.get_or_add_ilvl().val = min(level - 1, MAX_LIST_LEVEL)
            said.get_or_add_numId().val = lists.num_id(numbering)
        elif style.based_on is not None and book.numbering(style.based_on) is not None:
            properties.get_or_add_numPr().get_or_add_numId().val = 0


def docx_import_losses(docx_bytes: bytes) -> tuple[Loss, ...]:
    """What :func:`docx_to_text` does not show of the file, each as a code (``"table"``, ``"list-look"`` (a list drawn
    otherwise than the model draws it), ``"list-depth"``, ``"page"`` (a page the model cannot hold), ``"frame"``,
    ``"picture"`` (a picture the model does not show as it is: cropped, flipped, stretched, in a table, an image the app
    cannot decode), ``"footnote"``, ``"comment"``, ``"formatting"`` (runs with a look of their own),
    ``"paragraph-formatting"`` (paragraphs with one: centred, indented, spaced), ``"link"``, ``"tracked-change"`` and a
    ``"style"`` named by what the file calls it) with how many there are, in the order they come. None of it is lost
    from the *file*: an edit that is exported with :func:`apply_edits_to_docx` keeps all of it."""
    return _losses_of(_open(docx_bytes))


def _losses_of(opened: _Opened) -> tuple[Loss, ...]:
    document, reading, held, boxes = opened.document, opened.lists, opened.pictures, opened.boxes
    body = document.element.body
    losses = LossLog()  # every paragraph style of the file is one of the text (CODE-138)
    plain = TextModel(None)
    counts = {
        "list-look": reading.odd_looks,
        "list-depth": reading.too_deep,
        "page": int(opened.setup.odd_page),
        "picture": unheld_pictures(document, held),
        "frame": _frames(body, boxes),
        "look": sum(1 for box in boxes if not box.look.matches(look_of(plain, box.body))),
        "table": _left_tables(document, body),
        "formatting": _formatted_runs(body, WordStyleReader(document, builtin_styles())),
        "paragraph-formatting": _formatted_paragraphs(body),
    }
    for code, tags in _IMPORT_LOSSES:
        number = counts[code] if code in counts else sum(1 for tag in tags for _ in body.iter(qn(tag)))
        if number:
            losses.add(code, count=number)
    for style, paragraphs in _style_languages(opened).items():
        losses.add("style-language", style, count=paragraphs)
    return losses.result()


def _left_tables(document: Any, body: Any) -> int:  # noqa: ANN401
    """How many tables of ``body`` the model does not hold as tables: every ``w:tbl`` (a nested one too) but the regular
    ones the import makes into tables of the text (E9.32)."""
    shown = sum(1 for _, definition in read_tables(document, read_setup(document).language) if definition is not None)
    return sum(1 for _ in body.iter(qn("w:tbl"))) - shown


_FALLBACK = "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"


def _frames(body: Any, held: list[FileBox]) -> int:  # noqa: ANN401
    """How many drawings and legacy pictures of ``body`` are neither pictures nor the text boxes and shapes the model
    holds (a text box it cannot show, a chart, a diagram). What Word writes for the programs that do not know a drawing
    (a legacy picture in the ``mc:Fallback`` next to it) is the same box, not another."""
    kept = {id(each.drawing) for each in held}
    drawings = sum(
        1 for drawing in body.iter(qn("w:drawing")) if id(drawing) not in kept and not drawing.xpath(".//pic:pic")
    )
    legacy = sum(1 for pict in body.iter(qn("w:pict")) if pict.getparent().tag != _FALLBACK)
    return drawings + legacy


def _formatted_runs(body: Any, words: WordStyleReader) -> int:  # noqa: ANN401
    """How many runs of ``body`` have a look of their own: a run's ``w:rPr``, not a paragraph mark's, which shows
    nothing (CODE-105), nor one that says only the words' language (E17.7) and word style (E9.35: a character style,
    bold, italic, raised or lowered), which the text holds."""
    return sum(
        1
        for properties in body.iter(qn("w:rPr"))
        if properties.getparent().tag == qn("w:r")
        and not language_only(properties)
        and not (
            all(child.tag in WORD_STYLE_TAGS or language_only_tag(child) for child in properties)
            and words.of_run(properties) is not None  # (a character style that is no word style is a look lost)
        )
    )


#: What of a paragraph's ``w:pPr`` is no look of its own: its style and list, which the model holds, its mark's look,
#: which shows nothing (CODE-105), the section it ends, and the record of a look it had before.
_NOT_ITS_OWN_LOOK = frozenset(qn(tag) for tag in ("w:pStyle", "w:numPr", "w:rPr", "w:sectPr", "w:pPrChange"))


def _formatted_paragraphs(body: Any) -> int:  # noqa: ANN401
    """How many paragraphs of ``body`` have a look of their own, which the model does not hold (CODE-175): centred,
    indented, spaced, right to left. Those in a table go with what is said of the table."""
    return sum(
        1
        for paragraph in body.iterchildren(qn("w:p"))
        if (properties := paragraph.find(qn("w:pPr"))) is not None
        and any(child.tag not in _NOT_ITS_OWN_LOOK for child in properties)
    )


#: What a docx has that the model does not show, by code in the order it is reported: the elements to count (the
#: runs and paragraphs with a look of their own are counted by :func:`_formatted_runs` and
#: :func:`_formatted_paragraphs`, the looks and depths of lists by
#: :func:`read_lists`).
_IMPORT_LOSSES = (
    ("table", ("w:tbl",)),
    ("list-look", ()),
    ("list-depth", ()),
    ("page", ()),
    ("frame", ()),
    ("picture", ()),
    ("look", ()),
    ("footnote", ("w:footnoteReference", "w:endnoteReference")),
    ("comment", ("w:commentReference",)),
    ("formatting", ()),
    ("paragraph-formatting", ()),
    ("link", ("w:hyperlink",)),
    ("tracked-change", ("w:ins", "w:del")),
)


def docx_export_losses(model: TextModel, *, track_proposals: bool = True, rasterised: bool = False) -> tuple[Loss, ...]:
    """What :func:`text_to_docx` cannot put into the file for ``model``, each as a code with how many: a ``"style"``
    (named by its id) that is written as Normal, ``"authorship"`` (who wrote which run of a paragraph: a docx does not
    keep it), a ``"remark"`` (nothing to track), a ``"proposal"`` that is not written because tracking is off, a
    ``"proposal-anchor"`` that no longer matches its text, ``"svg-fallback"`` (a picture that is an SVG, which only
    Word 2016 and later draw: another program shows an empty picture unless a rasteriser was given, ``rasterised``),
    ``"rendering-pending"`` (a container nothing has been drawn for: left out), and what
    :func:`docx_unwritten_changes` says of a fresh file."""
    losses = LossLog()
    names = WordNames(model.styles)
    for paragraph in model.paragraphs:
        if paragraph.style not in names:
            losses.add("style", paragraph.style)
    for style_id, prop in _unsaid_properties(model):
        if style_id not in TABLE_STYLE_IDS:
            losses.add("style-property", f"{style_id}: {prop}")
    authored = sum(1 for paragraph in model.paragraphs if any(run.author is not None for run in paragraph.runs))
    if authored:
        losses.add("authorship", count=authored)
    open_ones = [s for s in model.proposals.values() if s.state == "open"]
    remarks = sum(1 for s in open_ones if s.replacement is None)
    if remarks:
        losses.add("remark", count=remarks)
    if not track_proposals:
        if len(open_ones) > remarks:
            losses.add("proposal", count=len(open_ones) - remarks)
    else:
        skipped = _unplaced(model)
        if skipped:
            losses.add("proposal-anchor", count=skipped)
    picture_losses(model, losses, vector_loss=None if rasterised else "svg-fallback")
    box_losses(model, losses)
    return (*losses.result(), *docx_unwritten_changes(model))


def _write_changed_styles(document: Any, baseline: TextModel, current: TextModel, names: WordNames) -> bool:
    """Write the styles of ``current`` that look other than they did in ``baseline`` (or did not exist), and those a
    restyled paragraph now has that the file lacks; ``True`` when the file's styles changed."""
    colours, before_colours = current.palette.colours(), baseline.palette.colours()
    known = {paragraph.id: paragraph.style for paragraph in baseline.paragraphs}
    wanted = {paragraph.style for paragraph in current.paragraphs if known.get(paragraph.id) != paragraph.style}
    wanted = wanted | restyled_words(baseline, current)
    for _, written in table_changes(baseline, current).values():
        wanted |= {style for definition in written for style in table_styles(definition)}
    wanted -= WORD_NAMES.keys()
    changed = set()
    for style in current.styles:
        if style.kind != "paragraph":
            continue
        if (
            style.id in wanted
            and style.id not in baseline.styles.ids()
            or style.id not in baseline.styles.ids()
            or look_for(current.styles, style.id, colours) != look_for(baseline.styles, style.id, before_colours)
            or _parent(current, style.id) != _parent(baseline, style.id)
        ):
            changed.add(style.id)
    if wanted:
        existing = {s.name for s in document.styles}
        changed |= {sid for sid in wanted if names.of(sid) not in existing}
    if not changed:
        return False
    write_styles(document, current.styles, names, colours, only=changed)
    return True


def _parent(model: TextModel, style_id: str) -> str | None:
    return model.styles.get(style_id).based_on if style_id in model.styles.ids() else None


def _unsaid_properties(model: TextModel) -> list[tuple[str, str]]:
    colours = model.palette.colours()
    return [
        (style.id, prop)
        for style in model.styles
        if style.kind == "paragraph"
        for prop in unsaid_of(model.styles, style, colours)
    ]


def _unplaced(model: TextModel) -> int:
    """How many open replacements ``text_to_docx`` skips: those whose anchor no longer matches their paragraph's
    text."""
    paragraphs = {paragraph.id: paragraph for paragraph in model.paragraphs}
    skipped = 0
    for paragraph_id, proposals in open_replacements(model).items():
        owner = paragraphs.get(paragraph_id)
        position = 0
        for proposal in proposals:
            start, end = proposal.anchor.start, proposal.anchor.end
            if owner is None or start < position or end > len(owner.text):
                skipped += 1
            else:
                position = end
    return skipped


def docx_unwritten_changes(model: TextModel, baseline: TextModel | None = None) -> tuple[Loss, ...]:
    """What changed in ``model`` that the docx converters do not write: each a ``"not-written"`` code with the facet
    (``"page"``, ``"language"``, ``"lists"``...) and how many entries of it differ from ``baseline`` -- the model the
    original file was read as, for an edit-and-reexport -- or from an empty text, for a fresh file (``None``)."""
    return text_unwritten_changes(model, baseline, written=DOCX_WRITTEN)


def _drawn(model: TextModel, list_id: str) -> tuple[object, object]:
    """What decides how a list is drawn: its definition and its scheme."""
    definition = model.lists.get(list_id)
    return definition, model.schemes.get(definition.scheme) if definition.scheme in model.schemes else None


def _numbering(model: TextModel, style_id: str) -> tuple[int | None, str | None]:
    """What decides how a heading style is numbered in Word: its heading level and the list it is numbered in."""
    styles = model.styles
    if styles.get(style_id).kind != "paragraph":
        return None, None
    return styles.heading_level(style_id), styles.numbering(style_id)


def _no_contents(*models: TextModel) -> None:
    """:class:`UnsupportedEdit` for a text with a table of contents: it is not a paragraph of the file."""
    if any(b.generated is not None for model in models for b in model.paragraphs):
        raise UnsupportedEdit("a text with a table of contents is written anew, not patched")
    if any(b.fields for model in models for b in model.paragraphs) or any(map(has_box_references, models)):
        raise UnsupportedEdit("a text with references is written anew, not patched")


def apply_edits_to_docx(
    original_bytes: bytes,
    baseline: TextModel,
    current: TextModel,
    *,
    track_proposals: bool = True,
    change_times: Mapping[str, str] | None = None,
    losses: LossLog | None = None,
    rasterise: Rasterise | None = None,
    annotations: Annotations | None = None,
) -> bytes:
    """Re-export ``current`` to docx by patching only what changed since ``baseline`` (the model as it stood
    right after :func:`docx_to_text` imported ``original_bytes``) onto those same bytes, instead of rebuilding
    the file from the model alone -- so a table, an image, a custom style, anything claudia never modeled,
    survives untouched (D217). Reopens ``original_bytes`` fresh, rewrites the paragraphs whose text or style
    changed (and any paragraph an open proposal now touches, rendered as a tracked change same as
    ``text_to_docx``), then calls :func:`claudia_opc_io.reconcile` so every other part of the package -- and
    every paragraph this call did not touch -- comes back exactly as it was.

    A paragraph that was added goes into the file right after the paragraph before it (or right before the one after
    it, when it comes first); a paragraph that was removed takes its paragraph in the file
    with it, and ``losses`` gets a ``removed-...`` entry for each picture, note, comment, link or tracked change that
    went with it. A paragraph that ends a section of the file is only emptied, so that the section stays. ``losses``
    also gets a ``style`` entry for a paragraph whose style the text does not have.

    The pictures of the text are kept in step (D464): a picture that was removed takes its drawing out of the file, one
    that was added is drawn into the paragraph it hangs from (an SVG as ``rasterise`` draws it, else an empty picture),
    one that was moved is put where it hangs now and one that was resized, turned or described changes only that; the
    picture's own bytes stay. A picture of the file that the model does not show (cropped, flipped, in a table) is not
    touched.

    The tables of the text are kept in step (E9.32, D1214): where the tables of a paragraph changed, those it had leave
    the file and those it has now are written right after it; every other table, and each table of the file that the
    text does not hold, stays as it was.

    Raises :class:`UnsupportedEdit` for what cannot be patched: a baseline that is not what the file holds, paragraphs
    moved relative to each other (a move would have to carry what is inside a paragraph, which it does not know), and
    a table of contents in either model (it is not a paragraph of the file; the file is written anew, E9.31).

    A paragraph whose name changed since ``baseline`` has its bookmarks brought in step with ``annotations``, the names
    a person gave (D1311, see ``_docx_names.patch_name_bookmarks``); the bookmarks of every other paragraph stay.
    Comments are not written into a kept file: an export that asks for them writes a new one."""
    _no_contents(baseline, current)
    held = baseline.paragraphs
    document = Document(BytesIO(original_bytes))
    docx_paragraphs = document.paragraphs
    if len(docx_paragraphs) != len(held):
        raise UnsupportedEdit("the text the edits are measured from is not what the file holds")
    baseline_by_id = {b.id: b for b in held}
    current_ids = {b.id for b in current.paragraphs}
    kept = [paragraph.id for paragraph in current.paragraphs if paragraph.id in baseline_by_id]
    if kept != [paragraph.id for paragraph in held if paragraph.id in current_ids]:
        raise UnsupportedEdit("paragraphs cannot be moved relative to each other in the file")
    paragraph_of = {
        paragraph.id: docx_paragraph for paragraph, docx_paragraph in zip(held, docx_paragraphs, strict=True)
    }
    names, owned = _patch_setup(document, baseline, current)
    lists = _patch_lists(document, docx_paragraphs, baseline, current, names, owned)
    replacements = open_replacements(current, track=track_proposals)
    rewritten = {
        paragraph.id
        for paragraph in current.paragraphs
        if baseline_by_id.get(paragraph.id) != paragraph or paragraph.id in replacements
    }
    if losses is not None:  # (what a container is that nothing has been drawn for)
        picture_losses(current, losses)
    pictures = PictureEdits(document, baseline, current, rewritten, rasterise, losses)
    boxes = BoxEdits(document, names, baseline, current, rewritten, pictures.writer, losses)
    for paragraph_id, runs in boxes.marks.items():
        pictures.marks.setdefault(paragraph_id, []).extend(runs)
    file_tables = _kept_tables(document, baseline)
    for paragraph in held:
        if paragraph.id not in current_ids:
            _remove_paragraph(paragraph_of[paragraph.id]._p, losses)
    word_ids = write_word_styles(
        document,
        current.styles,
        current.palette.colours(),
        used_word_styles(current),
        unchanged_word_styles(baseline, current),
    )
    writer = _ParagraphWriter(
        document, names, lists, replacements, when_made(change_times), losses, pictures.marks, word_ids
    )
    last: Any = None  # the element of the paragraph before the one at hand, in the text
    added: dict[str, Any] = {}
    for index, after in enumerate(current.paragraphs):
        before = baseline_by_id.get(after.id)
        if before is None:
            following = next(
                (paragraph_of[b.id]._p for b in current.paragraphs[index + 1 :] if b.id in paragraph_of), None
            )
            last = added[after.id] = writer.add(after, last, following)
        else:
            last = writer.edit(paragraph_of[after.id], before, after)
    elements = {paragraph_id: docx_paragraph._p for paragraph_id, docx_paragraph in paragraph_of.items()}
    _patch_tables(document, baseline, current, file_tables, {**elements, **added}, _style_ids(document, names))
    in_text = {**{each: elements[each] for each in elements if each in current_ids}, **added}
    patch_name_bookmarks(document.element.body, baseline, current, annotations or Annotations(), in_text)
    pictures.settle(elements)
    boxes.settle(elements)
    patched = BytesIO()
    document.save(patched)
    if pictures.changed:
        owned.update(("word/_rels/document.xml.rels", "[Content_Types].xml"))
    return reconcile(original_bytes, patched.getvalue(), owns(["word/document.xml", *lists.owned(), *owned]))
