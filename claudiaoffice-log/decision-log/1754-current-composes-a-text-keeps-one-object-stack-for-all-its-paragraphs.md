---
id: D1754
title: "A text keeps one object stack for all its objects, whatever paragraph they hang from"
status: current
applies-to: composes
date: 2026-12-01
round: "Stack order, groups and names of objects (E10.33 to E10.35, CODE-136; branch e10-1-order-and-groups)"
supersedes: []
superseded-by: []
---

# D1754 · A text keeps one object stack for all its objects, whatever paragraph they hang from

**The object stack of a text is one, for the whole text; a paragraph is only what an object hangs from.** Any two objects of a text have a front and a back, wherever their paragraphs are and on whichever page the layout puts them; the *Objects here* list (with its story) shows only what lies under the pointer, or on the page shown. A new object lies in front of all the text's objects. Moving an object to another paragraph (D1351) or joining two paragraphs keeps its place in the stack. The editor and print draw the objects in the stack's order (CODE-136). docx's `relativeHeight` is read and written as this order; odt's `draw:z-index`, which counts per page, is read as the order within a page, the file's order between pages.

**Notes.** The owner, 2026-12-01: "I'm fine with single stack", after it was explained that the stack is an order and not what the list shows. Built in this work only as far as CODE-136 needs it; Arrange, the list and groups in composes come with its story.
