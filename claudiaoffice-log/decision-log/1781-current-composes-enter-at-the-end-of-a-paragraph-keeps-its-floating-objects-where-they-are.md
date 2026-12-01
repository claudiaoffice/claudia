---
id: D1781
title: "Enter at the end of a paragraph keeps the floating objects that hang from its end where they are"
status: current
applies-to: composes
date: 2026-12-01
round: "UX-104: writing on after whatever ends a composes text (branch ux-104-end-of-text)"
supersedes: []
superseded-by: []
---

# D1781 · Enter at the end of a paragraph keeps the floating objects that hang from its end where they are

**Decided 2026-12-01** (the owner accepted open point (b) of UX-104 and question 2 of its review).

Enter at the end of a paragraph from whose end an object that floats hangs starts a new paragraph after it, and the
object stays in the paragraph it hangs from, where it is on the page. This holds anywhere in the text, not only at its
end. Before, the object went along into the new paragraph (D1331: an ordinary split takes along what hangs at the cut)
and jumped on the page, because it is drawn at the top of the line it hangs from.

**Tables do not change**: Enter at the end of the paragraph a table hangs from still gives a new paragraph above the
table. In both cases the new paragraph appears right below the line the caret was on, and nothing else moves.

Backspace at the start of the paragraph after such an object joins the two paragraphs as before: the joined words are
drawn below the object, so nothing goes above it (question 3 of the review).

**How.** `TextSession.newline()` sends D1331's `add_paragraph_after` (a split with `keep`) instead of a newline
when the caret is at the end of such a paragraph and no table hangs there. No new wire method, no change to
`SplitParagraph`.
