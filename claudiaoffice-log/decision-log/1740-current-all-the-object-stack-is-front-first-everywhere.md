---
id: D1740
title: "The object stack is front first: in the model, the file, the wire and everything that shows, steps through or reads it"
status: current
applies-to: all
date: 2026-12-01
round: "Stack order, groups and names of objects (E10.33 to E10.35, CODE-136; branch e10-1-order-and-groups)"
supersedes: []
superseded-by: []
---

# D1740 · The object stack is front first: in the model, the file, the wire and everything that shows, steps through or reads it

**An object stack is kept front first: the first object lies in front.** The model (`ObjectStacks`), the document file and every event and snapshot keep it in that order, and everything that shows or steps through it follows it with no reversal: the *Objects here* list, Tab and Edit ▸ Select next / previous object (next goes toward the back; with nothing selected the first press takes the front-most object, wrapping round), the status line ("2 of 4 from the front") and the history's places ("3 → 1 of 4"). **What is read follows the same order:** search results, what the ai reads of a slide, a screen reader's reading order, the order in which list items in several boxes of one slide are counted, a tagged PDF and the reference picker all read the objects of a slide front first. Computes' Select next object (Ctrl+Alt+PgDn) therefore walks front to back.

**Notes.** The owner, 2026-12-01, in three steps: front first in everything that shows the stack (after the mock-ups), then the model too ("so that everything is consistent"; the design note had said the model stays back to front), then search, the ai and screen readers too ("flip them too"). This replaces creates' reading order "bottom first, as PowerPoint reads a slide" (the owner's decision of 2026-11-16, in `claudia_creates/model.py`, never written as a decision). Consequence accepted with it: the numbers of one list spread over several boxes run from the front box to the back one. pptx and odp write their shapes back to front; the readers and writers turn the order at the file's edge.
