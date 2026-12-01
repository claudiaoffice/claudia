---
id: D1782
title: "A click below the end of any text puts the caret at the end"
status: current
applies-to: composes
date: 2026-12-01
round: "UX-104: writing on after whatever ends a composes text (branch ux-104-end-of-text)"
supersedes: []
superseded-by: []
---

# D1782 · A click below the end of any text puts the caret at the end

**Decided 2026-12-01** (the owner, questions 4 and 5 of the UX-104 review).

Below the end of every text a person may write in, there is a space to click in (it was there only after a table
that ends the text, D1331). A click there goes to the end of the text (D1780): the end of the last paragraph, or a
paragraph made after a table or a table of contents that stands last. The space begins below the lowest object of the
text, whatever its wrap, so a click below an object never lands on the object and never misses the text. It is
hidden from a screen reader: the keys reach the same place (D1780).
