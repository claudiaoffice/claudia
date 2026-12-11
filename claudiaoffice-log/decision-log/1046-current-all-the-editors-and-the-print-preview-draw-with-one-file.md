---
id: D1046
title: "The editors and the print preview draw a document with one file; the first draw waits a second, late fonts swap in once"
status: current
applies-to: all
date: 2026-11-30
round: "Fonts in the document (E3.13 slices g–k, branch fonts-in-document)"
supersedes: []
superseded-by: []
---

# D1046 · The editors and the print preview draw a document with one file; the first draw waits a second, late fonts swap in once

**Every window registers each `shown_with` file (D1045) with the browser's FontFace API under the name of the family
the styles ask for** (a stand-in's file under the name of the font it stands in for, so lines break with the same
widths), with the file's weight, or the range of its `wght` axis, and its slant. CSS `font-family` in the editors of
composes, computes and creates then draws with it; a font the page does not get is not registered and the style's own
list of families falls back as before. The desktop clients (WebKitGTK on Linux, the system web view of Neutralino on
Windows and macOS) show the same web app and do the same.

**The print preview and the PDF lay out with the same bytes:** for every family a window draws, the layout's catalogue
holds exactly the files the window drew (and no other file of that family on the server), taken from the window's
copy rather than fetched again (`PrintAssets.withDocument`); the other families come from `GET /api/fonts` as before
(D905). When the drawn fonts change, an open preview lays out again.

**Waiting (the owner's rule of 2026-11-30):** the first draw of a document waits for its fonts at most one second
(`WAIT_MS`), then draws with what is there. Fonts that arrive later swap in **together, once** (not one by one), and
the line at the top of a scrolled editor is put back where it was (measured and restored by the page, not left to the
browser's scroll anchoring, which WebKit lacks). A document whose files the page already has waits only for the one
`fonts_in_document` answer. When a style asks for another font or a step pins one (the `styles` and `font_pins`
events), the window asks again and swaps without waiting; when the document is closed its faces leave the page, so
another document may draw the same family with other files.

**Notes.** The files are kept for the life of the page by hash, so each is fetched once per page whichever document
or print asks for it. A face registered under a family name hides a font of that name installed on the computer, as
an `@font-face` rule does: that is the point.
