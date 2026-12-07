# E17.7 Language of a paragraph and of a few words: architecture

Story E17.7; decisions D915, D1843, D1844, D1858; specs `specs/composes/language.feature` (draft). The paragraph
gloss that D1857 left to this story is built here (D1858).

## What the code has today (the survey of 2026-12-06)

* **The document language** is `TextModel.language` (`claudia-composes/model.py:469`), changed by the kernel's
  `SetLanguage` (`claudia-core/language.py:61`), wire `language` / `set_language` (`claudia-server/printing.py:23`).
  It is offered in the print preview only (`PrintPreview.vue`); no menu entry.
* **Paragraphs and words have no language.** `Paragraph` (`claudia-core/paragraphs.py:130`) has id, style, text,
  runs, item, generated, fields. `Run(length, author, via)` says who wrote which characters and is carried through
  every insert, cut, split, join and undo (`typed`, `cut`, `insert_runs`, `delete_runs`, `runs_to_data`).
* **The detector already takes stated languages** (`claudia_language.Stated(base, spans)`), but the glasses pass only
  the document's (`glasses.py:382`, `hub.py:629`); the cache key holds that one string (`glasses.py:335`).
* **Hyphenation** is chosen on the client: one hyphenator for the whole text (`web/app/lib/print/source.ts:190`,
  `layout/src/apps/composes.ts:105`), one per paragraph inside the layout (`layout/src/text/paragraph.ts:106`).
  Shaping takes `TextStyle.language`, set from the document language for every style (`layout/src/apps/objects.ts`).
* **The PDF** states the document language on its catalog (`layout/src/pdf/writer.ts:400`); it is not tagged.
* **docx and odt** read and write the document default only (`claudia-composes-io/_docx_setup.py:96, 168`;
  `claudia-odf-io/language.py`, D454 writes `zxx` for "unknown"). Run, paragraph and style languages are kept in a
  kept file but never read. CODE-145 (kept runs keep `w:rPr`), CODE-146 (no template languages in a fresh docx) and
  CODE-147 (a changed style keeps its language) are fixed on main (bug-eater batch 9): E17.7's prerequisites hold.

## The model

* **A paragraph's language:** `Paragraph.language: str | None`, a BCP 47 tag, `"zxx"` for "no language" (never
  checked), `None` for "not stated" (the document's applies). In `claudia-core`, so a creates text box and a computes
  cell can state one later (D1843) the same way.
* **A few words' language: on the run.** `Run(length, author, via, language=None)`. A run is already "characters
  that came the same way"; their stated language is one more thing they share. Every edit that moves characters
  already moves their runs, and every undo that puts characters back puts their runs back, so stated words follow
  insertions, deletions, splits, joins, paste within the document and undo with no new machinery. `normalized` joins
  neighbours only when author, via and language are equal. Plain data: `[length, author, via, language]`; old data
  (three items) reads as `None`. "Who Wrote What" draws by author only and is unchanged.
* **Which wins:** words, then paragraph, then document (D1843). `claudia_server.glasses.statement_of(paragraph, document)`
  gives the `Stated(base, spans)` of a paragraph for the detector: base is the paragraph's language or the document's,
  spans the runs whose language differs from it (`claudia_core.paragraphs.stated_spans`).
* **Typing inside stated words keeps their language:** `InsertText` from a person takes the language of the character
  before the caret (the one after it at a paragraph's start) when that character's run states one. Text that undo or
  a proposal puts back carries its own runs and is not changed.
* **Split** gives the new paragraph the language of the one it came from. **Join** keeps the first paragraph's
  language; where the second's language differs, its words get it on their runs, so nothing changes language.
* State schema 17 → 18; a document without these fields reads as nothing stated.

## The commands (each one undoable step)

* `SetParagraphLanguage(paragraphs: tuple[str, ...], language: str | None)`: its inverse sets each paragraph back to
  what it had (one command, several paragraphs, for a selection across paragraphs).
* `SetWordsLanguage(paragraph, start, end, language)`, one per paragraph of a selection, in one compound step; its
  inverse is the runs as they were over that stretch.
* Wire methods, people only, editors only: `set_paragraph_language {paragraphs, language}`,
  `set_words_language {ranges: [{paragraph, start, end}], language}`; the document language keeps `set_language`.
  `Context`'s event `TextChanged` (for runs) and a new `ParagraphLanguageChanged` reach the clients and the glasses.

## The glasses and the paragraph gloss

* The glasses read each paragraph with `statement_of(paragraph, model.language)`; the cache key and what each wearer
  was last sent hold that statement beside the text, so stating a language reads the paragraph again on the pass any
  step starts. The region of a word's dictionary is the statement over that word (`en-US` words in a German text).
* Words of "no language" are never glossed (the detector already gives them none, D1848).
* **The paragraph gloss** is left by the spelling glasses on a paragraph the detector is sure is in another language
  than stated: at least 5 words with a language, at least 80 % of them in one language L other than the paragraph's,
  their mean confidence at least `SURE` (0.9), and L installed. Then the paragraph gets one gloss of kind `language`
  covering the paragraph, "This paragraph seems to be {language}", whose action is "Set its language to {language}";
  its words read in the stated language are then not glossed (they are not in it), its words in L are checked in L.
  Words stated on their own are not counted.
  The thresholds sit in `SpellingGlasses` beside `SURE`, to be tuned on the bench's sentences.
* **Taking it** sends `set_paragraph_language`, an ordinary step; the gloss is gone on the next reading. "Dismiss here"
  works as for any gloss (D1842). The popover and the context menu show it like a word's gloss; its "alternative" is
  an action, so the gloss wire gets `action: {label, method, params}` beside `alternatives` (`null` for the others).

## The layout, the print preview and the PDF (D1858)

* `layoutText` hyphenates each paragraph by its stated language, else the document's: `TextParagraph.language`, and
  `TextLayoutOptions.hyphenators` (by the tag as stated) beside `hyphenator` (the document's). The print source loads
  each stated language's patterns once (`PrintAssets.hyphenator`). A paragraph of "no language" is not hyphenated, and
  no note is made of it.
* Words stated in a language other than their paragraph's are not hyphenated: the print document gives each paragraph
  `wordLanguages` (its runs that state a language, at their printed offsets: references read as their words), the
  layout keeps those whose primary language differs from the paragraph's (`de-CH` words in a `de` paragraph are broken
  as it is) and moves them past page numbers it fills in, and `layoutParagraph` takes them as `noHyphenation`
  ranges, where the patterns do not break a word. A soft hyphen typed into one still breaks it. Hyphenating each
  stretch by its own patterns is a later story.
* Shaping takes the paragraph's language (`ParagraphStyle.language`); "no language" is shaped by none.
* The display list names every set of patterns used (`hyphenation`: their ids, the document's first). Layout rules
  version 9.
* The PDF's `/Lang` stays the document's (D1858); per-paragraph `/Lang` comes with tagged PDF.
* The print preview's notes say, once per language, when a stated language has no patterns ("Not hyphenated: there
  are no hyphenation patterns for French"), naming it in the reader's language, as they do for the document's.
* The editor on screen states no `lang` on its paragraphs (nor the document's); the browser's own hyphenation and
  spelling there are not this story's.

## docx and odt (D1844)

* **Import, docx:** the run language that most of a paragraph's letters have (`w:lang` from run, character style,
  paragraph style and defaults, resolved per run by script: `w:val` for Latin, `w:eastAsia`, `w:bidi`) becomes the
  paragraph's language when it is not the document's; runs that differ from it state their own. `w:noProof` is "no
  language". A paragraph or character style's language is stated on what uses it, and the import report says once per
  style "the language of style “Quote” (English) is stated on its 12 paragraphs".
* **Import, odt:** the same from `fo:language` / `fo:country` (and `style:language-asian`, `style:language-complex`)
  of paragraph and text styles, automatic or not; `zxx` is "no language".
* **Export, docx:** a paragraph's or run's stated language goes into `w:lang` on its runs, in the slot of the text's
  script; "no language" is `w:noProof`. The document language stays the default (`w:docDefaults`), so an untouched
  paragraph states nothing. **Export, odt:** an automatic paragraph or text style with `fo:language`/`fo:country` (or
  the Asian or complex attributes by script); "no language" is `zxx`.
* **Kept files:** an untouched paragraph and its runs are written as they were (CODE-145, D2023). In a docx, a
  paragraph whose statement changed (its own language, or which languages its words state in which order) gets
  `w:lang` / `w:noProof` on its runs, over the looks they keep; words typed inside stated words take the run they were
  typed into. An odt whose stated languages changed is written anew (`UnsupportedEdit`, as for references and tables):
  wrapping words of a kept paragraph in new spans is not built.
* **Code:** `_languages.py` (what both share: the kind of script, `stated()` from what the file says per character,
  `restated()`), `_docx_languages.py` (`w:lang` through defaults, paragraph style, character style and run;
  `stated_looks` for writing), `_odt_languages.py` (text properties through span styles, paragraph style and the
  default style; `write_stated` for a new paragraph), `claudia_odf_io.text_holders` (the element each character of an
  ODF paragraph stands in). Exports report a `languages` facet as not written for a format that leaves it out; both
  write it now.
* D454's `zxx` for "unknown" document language: "not stated" writes no language at all; `zxx` means "no language"
  only (D1843). Old files that say `zxx` as the default read as "no language" for the document, as Word reads them.

## Menus (D1858)

* **Format ▸ Language ▸** `Document…` (the document language, every language as the print preview offers),
  `This Paragraph…` and `These Words…` (each opens a short popover: the languages the server has a package for, then
  No Language; the current one marked), `No Language` (the selected words, or the caret's word). Each list starts
  with stating nothing ("The Document's", "The Paragraph's", "Not Set"), so the next one out decides again. The
  popover is the page's `ContextMenu` with the items of `web/app/lib/language-menu.ts`. The menu definition
  has no data-driven entries (`manifest.py`'s note: style names, shape library): a list that differs from server to
  server is a page popover opened by one entry, like Apply Style… (D300, D301).
* Context menu of the text: `Language of These Words…`.
* Editors only (`fits=EDITORS`); a viewer sees them greyed out with the reason.
* The workbook (`claudia-menus.xlsx`) gets the four rows and the context menu rows. Every menu entry has a key (UX-35),
  so keys are proposed for the owner to confirm: These Words… Alt+L, This Paragraph… Alt+Shift+L, Document…
  Alt+Shift+D, No Language Ctrl+Alt+U; on a Mac Cmd+Ctrl (+Shift) and the letter, and Cmd+Option+U.
* The paragraph gloss has no underline (its words' glosses stay visible) but a tick along the paragraph; the popover and
  the context menu offer its step ("Set its language to English") where a word's gloss offers alternatives.

## Slices

1. **The model and the commands:** `Paragraph.language`, `Run.language`, split, join, typing, the two commands, the
   wire, events; tests in core, composes and server.
2. **The glasses:** stated languages into the detector and the cache; "no language" never glossed; the paragraph gloss
   and its action.
3. **The editor and the menus:** Format ▸ Language, the popovers, the context menu, the paragraph gloss in the
   popover, the workbook rows, German.
4. **Hyphenation and the print preview:** a hyphenator per paragraph, no hyphenation for other-language words, shaping
   language, notes.
5. **docx and odt:** import and export as above, the import report, round trips; the specs bound, Chromium, Firefox.

## Not in this build

Hyphenating words by their own language inside a paragraph, and `/Lang` per paragraph or word in the PDF (tagged
PDF), D1858. Languages of computes cells and creates text boxes (the model allows them). "Other…" languages in the
popovers (only installed packages, D1858).
