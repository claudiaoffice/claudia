---
id: D1743
title: "Objects lie over the text and the cells, so a click selects them; a covered object is reached by the Objects here list or Select next object; only an object behind the text needs Ctrl"
status: current
applies-to: all
date: 2026-12-01
round: "Stack order, groups and names of objects (E10.33 to E10.35, CODE-136; branch e10-1-order-and-groups)"
supersedes: [D1222]
superseded-by: []
---

# D1743 · Objects lie over the text and the cells, so a click selects them; a covered object is reached by the Objects here list or Select next object; only an object behind the text needs Ctrl

**Text and cells are always at the bottom of the stack; an object lies over them, so a click on it selects it. An object that another object covers is reached by the *Objects here* list (D1742) or by Tab and Edit ▸ Select next object (D1740), not by moving what covers it.** The one exception stays composes' wrap *behind the text* (D1061), where the words are above the object: a plain click is for the words and **Ctrl+click takes the object** (D1063, for exactly that case; Tab and Select next object reach it without a pointer).

**Notes.** Replaces D1222, whose "to reach what is under it, a person moves the object" the list makes unnecessary; everything else of D1222 is kept word for word. The list comes to computes and composes with their stories; until then they reach a covered object by Select next object.
