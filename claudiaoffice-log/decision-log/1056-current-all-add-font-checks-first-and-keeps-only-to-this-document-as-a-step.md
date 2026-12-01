---
id: D1056
title: "Add font… checks the files first, and keeping them only in this document is a step of its own"
status: current
applies-to: all
date: 2026-11-30
round: "Fonts in the document (E3.13 slices g–k, branch fonts-in-document)"
supersedes: []
superseded-by: []
---

# D1056 · Add font… checks the files first, and keeping them only in this document is a step of its own

**Settled by the owner on 2026-11-30 (E3.13 slice k, `fonts-9-add-font.svg`).** Add font… is on the lines of a
*missing* font and of one shown in a *stand-in*, for editors and owners (a viewer gets no button). It is two steps, and
nothing changes before the second:

1. **Check.** Every chosen file gets one line: family, style, kind of outlines, size, and whether the document may keep
   it, a refusal in words. The reasons are those of the one door (D1048: `unreadable`, `forbids-embedding`,
   `preview-and-print`, `too-large`, `document-full`) and `other-family`: a font of another family than the line asks
   for ("is Arial, not Segoe UI"; the way on is Replace…). A file over 8 MB is refused by the page before it is sent.
2. **Only to this document.** The checked files are kept through `DocumentFonts.keep` and the family is pinned
   *kept* to every file of it the document keeps, as a step of its own (`core.KeepFont`, history line
   "Segoe UI: kept in this document"). Nothing is kept unless every file passes the check again.

**Undo.** Undone, the family stays pinned to those files, not kept (or gets back the pin it had, an import's refused
pin say): the document was written with them and no longer keeps them, so the line says *missing* again, and no later
step keeps the files by itself (a plain unpin would let the next step pin the document's copy, D1043). The copies stay
in the document's file until a download leaves them out (D1044).

**Where.** Methods `check_font_file` (one file, base64; editors and owners; changes nothing; a file of the family is
held a while, by its hash, at most what a document may keep) and `add_font` (the hashes) in the three apps;
`DocumentFonts.check`, `keep_step`; `claudia_core.KeepFont`. Web: `lib/add-font.ts`, `AddFontDialog.vue`. The desktop
clients show the same dialog; their own Open dialog picks the file (D501), one at a time.

**CFF fonts are accepted (owner decision, 2026-11-30).** A file with CFF (PostScript) outlines, as many `.otf` files
are, may be kept like any other (Add font…, an import) and the screen draws it. Print and PDF cannot lay it out yet
(the layout library reads TrueType outlines, `FontSet.add`, and `FontResolver` passes CFF files over), so print lays
the family out in its stand-in. That is said in words: the check of Add font… accepts the file with the note "shown on
screen; printed in a stand-in until Claudia can print this kind of font", and the line of Fonts… of a family whose shown
files are all CFF says the same (`fonts_in_document` rows: `screen_only`). A family that also has a TrueType file is
printed with that file. Nothing was refused before this; only the words are new.

**2026-12-01 (owner):** Server settings ▸ Fonts says the same words under an accepted CFF file in its Add fonts… check
(one string, `screenOnlyWords` in `web/app/lib/fonts-in-document.ts`), instead of its older note.

**2026-12-01 (owner):** where the CFF words start a line or a sentence, their first letter is capitalised: "Shown on
screen; printed in a stand-in …" in Add font…'s check and under the file in Server settings ▸ Fonts. It is still one
translated string; `atStart` (`web/app/lib/fonts-in-document.ts`) capitalises its first letter when it is shown, in
German too. Add font…'s check says only "✓ may be kept", without the embedding rights in brackets; a refusal keeps its
reason in words. In Fonts…, the words stay in lower case among the other lower-case lines of the column "Laid out
with" (to be confirmed by the owner).

**Supersedes D1306 in part** (owner, 2026-11-30; with D1051): the way to get a missing font is Add font… and Add
to server… in Fonts…, not D1306's one-click offer.
