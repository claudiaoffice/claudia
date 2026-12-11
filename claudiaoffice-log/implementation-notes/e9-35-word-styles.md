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
