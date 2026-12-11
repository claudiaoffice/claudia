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
