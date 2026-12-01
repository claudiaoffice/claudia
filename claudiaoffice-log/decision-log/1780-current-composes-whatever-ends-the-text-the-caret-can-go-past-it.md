---
id: D1780
title: "Whatever ends a composes text, the caret can go past it"
status: current
applies-to: composes
date: 2026-12-01
round: "UX-104: writing on after whatever ends a composes text (branch ux-104-end-of-text)"
supersedes: []
superseded-by: []
---

# D1780 · Whatever ends a composes text, the caret can go past it

**Decided 2026-12-01** (the owner, UX-104: a container at the very end of the text left nowhere to write after it; open points (a) and (c) and the review of the scenarios).

D1331 made a paragraph after a table that ends the text when the caret is asked to go there. This widens it to every
kind of object a person can put in a text:

- **An object that floats** (text box, shape, picture, container) hangs from a place in a paragraph (D1201). When it
  hangs from the last paragraph, the end of the text is the end of that paragraph: the words typed there go on in the
  *same* paragraph, after the object's place, and are drawn below the object (an object is drawn at the top of the
  line it hangs from, D907).
- **A table or a table of contents** stands in the flow after its paragraph. When one of them ends the text, the end
  of the text is a paragraph still to be made after it, made when the caret is asked to go there, as D1331 says for a
  table; it is one history entry ("New paragraph").
- Every way to the end asks the same thing: Ctrl+End, the down arrow from the last line, the right arrow at the end of
  a table's last box (D1330) or of the paragraph before a table of contents that ends the text (D1784), and a click
  below the end of the text (D1782).
- No paragraph is kept at the end for its own sake (D1331's reason holds for every kind): a text may end with any
  object, and nothing is added at the end by inserting an object, by import or by export.
- Nothing is made for a reader: she has no caret in the words (the text does not take her keyboard), so her
  Ctrl+End only scrolls, as the browser does.
- An object just inserted from a menu takes the keyboard (nothing had it: the menu entry had), so that Esc leads back
  to the words and the keys above work at once.

**How.** `web/app/lib/text-path.ts` (was `table-path.ts`) holds the path of the caret through the text; a table
of contents is on it as `contents`, and `endOfText` says where the end is.
