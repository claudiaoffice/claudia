---
id: D1785
title: "A table put into an empty paragraph uses it up"
status: current
applies-to: composes
date: 2026-12-01
round: "UX-104: writing on after whatever ends a composes text (branch ux-104-end-of-text)"
supersedes: []
superseded-by: []
---

# D1785 · A table put into an empty paragraph uses it up

**Decided 2026-12-01** (the owner: question 5 of tables.review.md, answered 2026-11-19, and question 6 of the UX-104
review, which found it was not built).

When the caret is in an empty paragraph that has a paragraph before it, a table inserted there takes the empty
paragraph's place: it hangs from the end of the paragraph before, and the empty paragraph is gone, in one step of the
history ("Add table"). Undo gives the empty paragraph back. An empty paragraph that is the first of the text stays,
because a table needs a paragraph to hang from (D1201).

Before, the table hung from the empty paragraph and was shown after it, so a text whose last paragraph was empty did
not end with the table. Floating objects are not touched: they hang from the empty paragraph (D1780).
