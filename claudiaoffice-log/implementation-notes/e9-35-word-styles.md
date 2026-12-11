# E9.35 Word styles: implementation notes

Decisions: D2241 (what a word style is), D2242 (the editor), D2243 (paste and files). Mocks: `notes/mockups/ws-1` to
`ws-4`. The story and its tasks are in Taiga (#935).

## Slice 1: the model

**Where a word style lives.** On the run, beside the author and the language (`Run.word_style`), exactly as the
language of a few words does (E17.7). Typing, deleting, splitting, joining, undo and the replica events already carry
runs, so a word style follows all of them without a second list of stretches that could drift from the words (D2241,
amended with the owner). Runs of one author with different word styles are not joined. The plain-data form writes
the word style fifth, with the language written as `None` before it when none is stated; older data reads as none.

**The kind.** `KINDS["word"]` holds the text facet, and `facets.WORD_PROPERTIES` narrows it to how words stand out:
family, weight, slant, decoration, colour, small caps and raised or lowered. `check_kind`, given the values, refuses a
literal colour in a word style and `font-style: opposite` anywhere else. `fits` keeps the slot `paragraph."styled
words"` to word styles, and word styles to that slot.

**CSS 5.** `font-variant-caps` and `font-variant-position` join the text facet (`vertical-align` was a cell box's
already, and a property belongs to one facet only). `font-style: opposite` is the relative slant; `bolder` was valid
before. Nothing resolves `opposite` yet: that is the layout slice (task "Layout, print and the editor draw styled
words"), where it becomes `italic` or `normal` against the paragraph's computed slant, the way a palette role is
resolved before CSS reaches a browser (D200). Until then a browser ignores the unknown value.

**Composes.** `SetWordStyle` (one `(length, word style)` after the other; `of` for one stretch, which replaces what
was there) is modelled on `SetWordsLanguage`, including how it gives way to a colleague's typing inside its words.
`TextModel.set_word_style` refuses anything but a word style; `SetStyle` already refused a word style on a paragraph
(it does not fit the paragraph slot). `word_style_for_typing` gives typed words the word style of the character before
them; an object's words and a table's box get none. `style_in_use`, `style_uses` and `restyle_users` count and move
styled words, so `plan_delete_style` moves them to another word style like any other use. Eight built-ins, roots of
their own (a word style is based on a word style or on nothing). `state_schema` 19.

**The web client.** The paragraph style list (`StyleBar.vue`) leaves word styles out; they get their own button in
the editor slice.

**Not in this slice.** Deleting a word style with "None" for its words: `plan_delete_style` takes a style of the same
kind, and `StyleBook.fallback` would offer Emphasis, not "none". The All styles slice decides whether that is a
`how` of its own or a step before the deletion. The exporters write paragraph styles only, so word styles are not in
an exported file until the ODF and docx slice; nothing that was exported before changes.

## Slice 2: layout, print and the editor draw styled words

**The layout library.** A word look (`WordLook`: face, size, colour, underline, strike-through, rise, small caps) is a
word style resolved over its paragraph's: `css.wordCss` turns `font-style: opposite` into `italic` or `normal` against
the paragraph's slant and `bolder` into CSS's next weight (`relativeWeight`), and `wordLookFromCss` resolves the face.
`ParagraphOptions.styled` gives the stretches of a paragraph in a look; the paragraph shapes each stretch of a word in
its own look, and a word with letters in two looks is placed as two words that touch (`PlacedWord.styled`). Without
styled words the arithmetic is the one it was, glyph for glyph (the table golden changed only by the version,
`claudia-layout-10`). The lines keep the paragraph's height whatever the styled words are; a hyphen drawn at a line end
is in the look of the letters before it.

**Raised, lowered, small caps.** Raised and lowered words are always made, never taken from the font's `sups`/`subs`:
70 % of the paragraph's size, 0.35 em up or 0.2 em down (`SCRIPT_SCALE`, `RAISE_EM`, `LOWER_EM`), so the page and the
editor agree whatever font is used. Small caps take the font's `smcp` where it changes the lowercase letters; otherwise
lowercase letters are drawn as capitals at 70 %, as browsers make them up, and still stand for the letters typed.

**Print.** `print/document.ts` passes `wordStyles` (offsets of the words as they print) and each style's `kind`;
`composes.ts` moves them past page numbers as it does the words' languages, asks for their fonts in `fontsNeeded`, and
leaves the words of a word style the document lacks in the paragraph's look. An underlined or struck word style draws
its line under its words and the spaces between them, in its colour and at its height.

**The editor.** The replica keeps a run's word style (`Run[4]`, `runOf`) through every event and applies the
`word_styles` event. `TextEditor.vue` cuts segments where the word style changes and draws styled words as `em`,
`strong`, `code`, `sup`, `sub` or a `span` with `aria-description` (`word-styles.ts`), with the word style's CSS
resolved against the paragraph's, as print does; the browser's own look for those elements is reset. Hovering styled
words shows the word style's name and purpose.

**The style editor.** `StyleHost.lookAlikes` (the text's host) names each paragraph style a word style is used in
and does not show in, from either side: editing the word style or the paragraph style. It compares the properties a
word style may set, after the relative ones are resolved.

**Not in this slice.**
- The browser draws the generic `monospace` (Code) in its own font, while print takes the server's (JetBrains Mono),
  as for any style that names a generic family; the built-in could name the font first.
- A paragraph style's own small caps or raised letters are not drawn by the layout (only a word style's are).
- No tagged PDF exists yet, so "a tagged PDF tags Emphasis and Strong" waits for one.
- No journey: there is no way to style words in the app until the button and keys (next task).

## Slice 3: the Word style button, Format ▸ Word Style and the keys

**The server.** `apply_word_style` puts a word style on `ranges` (one per paragraph a selection touches) and replaces
what was there; when the word style is already on every character of the ranges it comes off (`null`: none). The
toggle is worked out on the server, from the runs it holds, so two people never disagree about what "again" means.
Typing with a word style chosen at the caret goes with `replace_text`'s `word_style` (`false` none, left out the one
before), which becomes `InsertText.word_style` (by default `TypedStyle.AS_BEFORE`, then not written to the log); a table's box
takes none.

**The web session.** `TextSession.applyWordStyle(id)`: a selection goes to the server; with nothing selected it is a
job (after the words typed so far are sent, so they keep theirs) that keeps `typingStyle` for the caret's place, which
the next words typed there carry (`Unwritten.wordStyle`). After they are sent the words typed on take the word style
of the character before them, on the server, as any typing does. `wordStyle()` reads what the button shows: the
choice at the caret, the words being typed, the character before the caret, or the words selected (`undefined`:
several).

**The button.** `StyleBar.vue` has Word style ▾ beside Style: None, then the document's word styles in the server's
order (hidden ones left out), each in its look but never its size or height (`wordStyleChoices`), with its purpose and
key. A choice goes to `TextWorkspace.applyWordStyle`, which also takes the menu entries and keys; Foreign word then
opens the language list of the words (Format ▸ Language ▸ These Words…).

**Menus and keys.** Format ▸ Apply Word Style ▸, right after Style, in the menu definition and the owner's workbook (Menus rows 61–69):
None Ctrl+Space (Cmd+\ on a Mac), Emphasis Ctrl+I, Strong Ctrl+B, Code Alt+M, Foreign Word… Alt+G, Small Caps Alt+K,
Raised Ctrl+., Lowered Ctrl+, and Link Ctrl+K; proposed, for the owner to confirm. Only the built-ins are entries
(their ids are fixed; a document's own word styles are on the button, as the manifest's rule for data-driven content
says). A built-in the document hides is "not now". `generate_menus.py` and the Windows menus know Space and Backslash.

**Ctrl+U.** The editor takes Ctrl+U (no underline, no page source) and the workspace shows, once in this browser, that
underline is kept for links, with Emphasis, Strong and Got it. A phone's or the browser's own bold and italic
(`formatBold`, `formatItalic`) are Strong and Emphasis; `formatUnderline` is Ctrl+U.

**Not in this slice.** The words typed but not yet sent are drawn in the paragraph's look until they are sent. A
document's own word styles have no menu entry (the button has them). Nothing was tried in a browser: a journey for
the button, the keys and the hint is the next thing to run, with the owner's go-ahead.

## Slice 4: word styles in All styles

**Making one.** `create_word_style(name, purpose, set)` is the only way a word style is made (D2242): All styles ▸
Word styles ▸ "+ New word style…" asks for a name and what it is for, then opens its editor. Look… on styled words
offers "Change This Word Style Everywhere…" (All styles, its editor open), "New Word Style…" and the paragraph's own
look; there is no "these words only".

**Tabs and the editor.** All styles has a tab per kind of style the document has (paragraph, word, box, outline).
A word style's editor (`WordStyleSpec.vue`) is a row of choices per property a word style may set, each starting on
"as the paragraph" (unset): weight (bolder, bold, normal), slant (opposite, italic, upright), font (monospace, sans,
serif), letters (small caps), position (raised, lowered), line (underline, strike) and the palette's colours. It says
where the word style would look like the paragraph around it (`lookAlikes`).

**Kept few.** Past six word styles in use (Link and unused ones not counted, `wordCeiling`), the Word styles tab says
how many, names the two used least, and offers "Merge … into…": the least used one is deleted by assigning the one
chosen, one step. A use of a word style is a stretch of styled words (`wordStyleUses`), counted as "uses".

**Deleting.** `plan_delete_style(how="none")`: the words take no word style, one step; only for a word style that no
other word style is based on. `style_deletion` says `none`, and the dialog then asks only "Their words take:", with
"None (plain paragraph words)" first, or another word style (assigning it).

**Not in this slice.** A word style's purpose is given when it is made and cannot be changed yet (no command changes
a style's purpose). The "waiting for a name" filter shows the ceiling note only on the Word styles tab.

## After the code review

- `InsertText` lost its `styled` flag: `word_style` is one value with three meanings, a word style, `None`, or
  `TypedStyle.AS_BEFORE` (CONTRIBUTING §2, no flag arguments). On the wire `replace_text`'s `word_style` is `false` for none (a parameter sent as `null` reads as left out).
- Merge into… past the ceiling offers the least used of the document's own word styles: a built-in can only be hidden,
  so merging one was refused (`wordCeiling(…).mergeable`).
- Foreign Word… at a caret in a word takes that word and asks its language (`selectWordAtCaret`, `wordAround`); between
  words it is switched on for what is typed next, like any word style.
- The Word style button reads the word style chosen for the words being typed wherever the page has put the caret
  among them.
- Not changed: the review's "stale offsets" finding. No method rebases a request onto later revisions; every text
  method, typing included, applies the client's offsets to the document as it is, so the on/off check and the step it
  decides look at the same characters.

**Second round.**
- One walk over styled stretches: `claudia_core.paragraphs.styled_stretches` (and `word_styles_of` from it) in Python,
  `stretchesOf(runs, wordStyleOf | languageOf)` in the web (the session, print, the use counts).
- Names for what was spelled out: `WORD_KIND` (Python and web, with `isWordStyle` and `usesNounOf`), `wordStyleOf`
  and `languageOf` for a run's slots, `LINK_WORD_STYLE`, and `scriptOf` in the layout library for how raised and
  lowered words are made (the layout and the editor both use it).
- The built-ins are listed once by the server: the web takes them from the generated key table, and
  `tests/test_word_styles_agree.py` holds the menu entries and the web's `TAGS` to the composes style book.
- The menu is Format ▸ Apply Word Style ▸, right after Style (the spec's and ws-2's words and place); the workbook's
  rows moved there (Menus rows 61–69), and the Read me's row numbers after them moved with them.
- The Word style ▾ list ends in "New word style…" (ws-1). The Look… button on styled words offers only "Change This
  Word Style Everywhere…" and "New Word Style…" (D2242); the paragraph's look is Format ▸ Style ▸ Edit… and the
  paragraph's menu, which are always the paragraph's.

**Left as they are, on purpose.**
- The web counts uses of word styles itself, as it counts paragraph uses (`styleUses`); the server's counts are for
  deleting. The caret's on/off for typing is the client's (nothing is sent until words are typed); the selection's is
  the server's.
- History summaries ("styled 5 characters as …") are built the way every command's summary is; making them
  translatable is a question for all commands, not this story.
- For the owner: the six keys beyond the spec's (proposed), Foreign word drawn in the opposite slant (as foreign words
  are set), and a phone's or the browser's own bold and italic meaning Strong and Emphasis (D2242's keys by purpose).

**Third round (a second review of the whole).**
- Layout: shaping in a word look is a module of its own (`text/looks.ts`: `LookShaper`, made-up small caps) instead of
  closures in `layoutParagraph`, and `spans` is the one "group while equal" walk (pieces by look, placed words, made-up
  small caps, underlines). `WORD_KIND`, `wordStyleIn` and `wordInParagraph` are the layout's, which the web takes;
  `fontsNeeded` and `Styles.word` find a word style the same way.
- `check_kind` takes a style's CSS only (no mapping-or-names switch); `TypedStyle.AS_BEFORE` is the one name of the
  sentinel; `TextModel.takes_word_styles` is where "an object's words and a table's box take none" lives.
- The web names the built-ins it uses (`EMPHASIS`, `STRONG`, `FOREIGN_WORD`) and builds menu ids with
  `wordStyleAction`; `tests/test_word_styles_agree.py` also holds those names and `LOOK` to the server's lists. The
  tooltip and the least-used line are translatable sentences.
- Fixes: a phone's or the browser's B and I go through the workspace's checks (no word style in a table's box, none
  that is hidden); the word style chosen for typing lapses when the caret goes elsewhere or its paragraph changes;
  while words are typed with none chosen, the button reads the word style they will take; Look… reads the words'
  own word style, never the one chosen for typing; Merge into… offers only word styles that are shown and not based
  on the one merged; the hidden and waiting-for-a-name filters count the tab that is open; deleting a word style with
  None works when others are based on it too (they move up and keep their look).
- Left as they are: Foreign word applied over words all in Foreign word takes it off and asks nothing (D2242's
  "again removes it"); All styles has a tab for each kind the document has (box and outline styles were in the one
  list before); the Ctrl+U hint's Emphasis and Strong buttons are those of ws-2.

**Tried in a browser after the third round** (Chromium, the local server built from the branch): the word style chosen
for typing lapses when the caret leaves and comes back; Strong switched on shows on the button while typing and after
the words are sent; Look… on styled words offers the two choices; New Word Style… opens All styles on Word styles with
the name field; Key term made, set to Bolder and Accent, put on a word (a `span` described "Key term", bold, in the
accent colour), deleted with None (the word plain again) and the deletion undone. Found and fixed then: the tabs sat in
the 240 px list column and pushed the list over the editor (they are above both panes now, on one line); word styles
in the list were not drawn in their look (Emphasis upright: `opposite` reached the browser as it is); the Look… menu
wrapped its entries (wider now).

## Slice 5: paste (D2243)

**Reading a paste** (`web/app/lib/paste-words.ts`). The paste's `text/html` is parsed by the browser and read as a
small tree (`PasteNode`, so the reading is tested without a DOM): block elements are paragraphs, white space is
collapsed outside `pre`, and each character gets at most one word style (D2241) — a claudia document's own id
first, then a link's look, Code, Raised, Lowered, Strong, Emphasis. Bold is `b`/`strong` or a weight of 600 and more
(a `font-weight: normal` around everything, as Google Docs writes, is no bold); italic `i`/`em`/`cite`/`dfn` or an
italic slant; monospace `code`/`kbd`/`samp`/`tt`/`pre` or a monospace family; `sup`/`sub` or `vertical-align`; a link
an `a` with `href`. Colours (but a link's own), sizes (and headings), other font families and highlights are dropped
and counted, distinct values each, for the note. A paste never makes a word style.

**Sending it.** `TextSession.pasteWords` sends `replace_text` with `word_styles` (code points) and, for words from
another claudia document, `styles`; the server (`apps/composes/pasted.py`) lays the word styles on the lines the plan
put in, adds a word style the document lacks (one of the same name is the document's own; one that says what no word
style may is left out), all in the one step of the paste. The note under it says what was kept and what was not, with
Undo paste and Paste as plain text (ws-4). A paste with no look at all goes as plain text, as before.

**Copying.** Copy and Cut write `text/html` besides the words: a `<p>` per paragraph, each styled stretch the element
other programs read (`<strong>`, `<em>`, `<code>`, `<sup>`, `<sub>`, else `<span>`) with `data-claudia-word-style`,
and a `<meta name="claudia-word-styles">` with what the word styles are.

**Not in this slice.** Edit ▸ Paste (the menu, through the async clipboard) reads plain text only, as before; Ctrl+V
is the paste that keeps looks. A paste into a table's box keeps no word style (the server leaves its words plain).

**Tried in a browser** (Chromium, a paste event with the ws-4 page as `text/html`): the words came in as four
paragraphs with Strong, Emphasis, Lowered and Link where the page had bold, italic, a subscript and a link; the note
said "Kept as word styles: Strong · Emphasis · Lowered · Link. Not kept: 2 colours, 2 sizes, 1 font, 1 highlight",
and Paste as plain text took the paste back and put the words in plain. Copying Strong words wrote
`<strong data-claudia-word-style="strong">` and the word style's definition.

## Slice 6: ODF and docx (D2243)

**docx** (`_docx_word_styles.py`). A word style the text uses is a character style under its own name (Emphasis,
Strong and Hyperlink for the built-ins Word has), its look in `w:rPr`, and its words carry `w:rStyle`; in a kept file
the character styles are added or rewritten and only the paragraphs whose word styles changed (which ones, in which
order: `restyled`) are rewritten. Word's bold and italic in a character style are toggles, which is what one step
bolder and the opposite slant mean, so they need no fixing per use. Reading, a character style is the built-in of
its name, a word style of the same name, or a new word style of what it says that a word style may hold (a colour
of its own stays behind, D2241; one that says nothing a word style holds leaves its words plain). A run's own bold,
italic, monospace font and super- or subscript are the built-ins, and no longer a counted `formatting` loss.

**odt** (`_odt_word_styles.py`). A word style is a text style of `styles.xml` (LibreOffice's Emphasis, Strong Emphasis,
Source Text and Internet link for the built-ins it has), its words a span of it. OpenDocument has no toggle, so the
named style says italic and bold, and where a paragraph is italic or bold already the span's style is an automatic one
based on the word style that says upright, or 900 (D2243: fixed values at each use); with a language of their own the
two are one automatic style. A kept odt whose word styles changed is written anew, as one whose languages did. Reading
mirrors docx: a named text style (or an automatic one based on one) is a word style; an automatic style of a plain
look is a built-in.

**Tried** with LibreOffice (headless, files written by `text_to_docx` and `text_to_odt` converted to HTML): Emphasis
came out as `<em>`, Strong `<strong>`, Code `<code>` (odt) or Courier New (docx), Lowered `<sub>`, and Key term bold
in the accent colour.

**Not in this slice.** Provisional word styles for a file's other direct formatting (E9.8, D2004); a docx's character
style that sets only a colour or a size stays a counted loss.

**After the review of slices 5 and 6.**
- docx: a word style taken off words of a kept file is taken off in it (`styled_looks` drops an old `w:rStyle`); a
  kept file's own character style is left as it is when its word style did not change (`unchanged_word_styles`); bold
  or italic runs in a paragraph style that is bold or italic already are no Strong or Emphasis; a character style that
  is no word style (a colour only) is a counted `formatting` loss again.
- odt: words in a word style keep it beside an open proposal that replaces other words (`_body_word_styles`, as the
  languages go through proposals).
- Paste: table cells are kept apart by a tab; the reading is linear (no reading back of the text being built, which
  made a 40 000-node paste take 1.9 s); `\r\n` becomes `\n`; the note's Undo paste and Paste as plain text act only
  while the paste is the last step; word style definitions come only from a copy this browser made (`copyToken`), so
  a page that writes claudia's markers adds no word style; the copy's `meta` is read from the head it lands in.
