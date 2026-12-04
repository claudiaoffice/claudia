---
id: D1042
title: "A document pins the font files it was written with, and says in five words what it is shown with"
status: current
applies-to: all
date: 2026-11-30
round: "Fonts in the document (E3.13 slices g–k, branch fonts-in-document)"
supersedes: []
superseded-by: []
---

# D1042 · A document pins the font files it was written with, and says in five words what it is shown with

**A document asks for fonts by name, through its styles (D1306), and from now on it also records, for every family
that has files here, the very files it was written with: their SHA-256, style, weight and slant (a *pin*,
`claudia_core.FontPin`).** The pins are part of the document's state (`font_pins` in each app's state, written only
when there are any, so a document without pins writes what it wrote before), and they come into the state through the
history (D1043), so going back in the history gives the pins of that moment.

With the pins, the server says for every family the styles ask for what it is shown with here
(`fonts_in_document`, the list of the Fonts… dialog), in five words the owner chose on 2026-11-30:

* **As written** — the pinned files are here (or the family was never pinned and the server has it);
* **Kept** — the document holds the pinned files itself (D1044);
* **Other version** — the family is here, but not the files it was written with;
* **Stand-in** — not here; a font with the same widths is shown, so lines and pages break the same;
* **Missing** — not here, and nothing with its widths either.

A kept font is never *Other version*: what the document holds is what it was written with. A pin whose kept files the
document no longer holds (a copy that left them out) is judged like any other: by what is here.

**Notes.** The glossary has *Stand-in font*, *Missing font*, *As written* and *Kept font*; "pin" stays a word of the
code. Fonts that only charts, LaTeX, Mermaid or Typst containers use are not tracked yet (E3.13 assumption). No state
schema change: `font_pins` is optional on reading.
