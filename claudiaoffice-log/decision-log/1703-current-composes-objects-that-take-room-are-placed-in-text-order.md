---
id: D1703
title: "In composes the objects the words give way to are placed in the order of the text, in print as in the editor"
status: current
applies-to: composes
date: 2026-11-30
round: "Rotation drawn and printed alike (E10.31; UX-51, CODE-115 to CODE-118; branch `rotation-drawn`); agreed with the owner on 2026-11-30"
supersedes: []
superseded-by: []
---

# D1703 · In composes the objects the words give way to are placed in the order of the text, in print as in the editor

**An object the words give way to (*around*, *above and below*, D1061) stands where the text, with the objects
before it in the text already in place, puts its character, moved by its offset (D1023). Its own wrap never moves
it.** Print and the print preview do this as the editor does (`measureFloats`, D1068): the objects are placed one
after the other in the order of their characters (paragraph, offset, id), and the text is settled again after each.

**Where a character is, is where the editor measures it:** an object hangs from the top left of its character's
letters (the line's top plus half its leading, where a browser's text starts), in print as on screen; print took the
line's top, so every object printed a few points higher than Page view showed it. **Page view shows the text on the
document's page**, as wide as the paper lies and with its margins, so that its lines break where print's do (it was
a Letter page with an inch of margin whatever the page setup said).

**The band an object keeps free is computed once**, by `bandOf` of `layout/src/flow/exclusions.ts`, and the editor
uses it too, so the editor and print agree on where the band starts and ends (before, the editor's band of an
*above and below* object started one gap lower).

**Notes.** CODE-116: print placed every object from the text laid out without any, so objects in paragraphs 2 to 5
all landed in one gap after the first paragraph. The cost is one more settling of the wrapped paragraphs per object;
paragraphs no object reaches are laid out once and kept.
