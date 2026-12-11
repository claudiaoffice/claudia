---
id: D2261
title: "An undo is refused by footprints: what a command writes and needs, and what holds what in the document as it is at the undo"
status: current
applies-to: all
date: 2026-12-11
round: "Architecture review of 2026-12-11 (AR-37; grilling of 2026-12-11; Taiga story #959; branch ar-37-footprints)"
supersedes: []
superseded-by: []
---

# D2261 · An undo is refused by footprints: what a command writes and needs, and what holds what in the document as it is at the undo

**Every command declares a footprint:** the parts of the document it *writes* and the parts it *needs* to still be
there. A part is a spot: a space, an id, optionally a trait (an object's frame, its words, a style's property) and an
extent (the characters 3 to 7, a block of cells). A spot without a trait is the whole thing: writing it makes, removes
or replaces the thing. Writing a thing's identity takes it away while what it held lives on (a paragraph joined into
the one before): what points at it then counts as needing it, as for a thing removed whole.

**One rule refuses an undo** (D46) when a colleague's later step wrote what the undo writes, at the same, an outer or an
inner level; when the undo removes what the colleague's step needs; or when the undo needs what the colleague's step
removed. A step that only read what the undo changes does not refuse it: undoing a style's colour after a colleague
typed in that style goes through. The rule says which of the three it found, so that a merge (E1.21) sorts changes
with it.

**What holds what** comes from the document as it is at the undo, not from the commands: an object lies in its slide,
sheet, group or paragraph; an object's words in the object; a table's entry in its row and its column; cells in their
sheet. Removing a thing therefore covers all work inside it, without a list of kinds.

**Whose work counts:** a value worked out again (a calculated cell, a pinned font) is nobody's work and never refuses;
the AI is a colleague; one's own later steps move an undo but never refuse it.

**An undo of several steps at once** (a row delete's undo puts the rows back and then their formulas) is compared part
by part, the colleague's step moved through each earlier part first, so that both sides are read in the same places.

**Positions:** a command that names things by place (a span of characters, a row index) is moved through later steps
(`Command.through`); one whose place nothing moves (a field's index, a place in a stack or an order) declares a coarse
footprint and is refused rather than landing in the wrong place.

**Notes.** Replaces about 70 pairwise `shifted_by` lists, of which an audit found about 30 incomplete and 33 commands
without any (AR-37 in `notes/architecture-reviews.xlsx`). The locks (`regions()`) stay as they are; they may later be
derived from footprints. The refusal names the colleague and the step, as D46's always did; when the undo would not even run any more and the document says why in words for people (the slide it was on is gone, a colleague took the name), it says that instead, as before footprints (the undo is tried on a copy nobody sees).
