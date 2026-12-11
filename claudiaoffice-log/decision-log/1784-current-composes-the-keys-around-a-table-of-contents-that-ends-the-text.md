---
id: D1784
title: "The keys around a table of contents are those around a table"
status: current
applies-to: composes
date: 2026-12-01
round: "UX-104: writing on after whatever ends a composes text (branch ux-104-end-of-text)"
supersedes: []
superseded-by: []
---

# D1784 · The keys around a table of contents are those around a table

**Decided 2026-12-01** (the owner, questions 3 and 7 of the UX-104 review).

A table of contents is something the caret steps over. Around it the keys do what D1330 says for a table, as far as a
table of contents has no boxes:

- the down arrow on the last line, and the right arrow at the end, of the paragraph before a table of contents that
  ends the text go past it, into a paragraph made there (D1780);
- Backspace at the start of the paragraph after a table of contents joins nothing: the caret goes to the end of the
  paragraph before the table of contents, as the left arrow does.
