---
id: D2505
title: "Stack puts the objects edge to edge in the order they were picked"
status: current
applies-to: creates
date: 2026-12-11
round: "E10.37 Arrange bar: align, distribute and size objects on a slide (branch `e10-37-arrange-bar`, 2026-12-11)"
supersedes: []
superseded-by: []
---

# D2505 · Stack puts the objects edge to edge in the order they were picked

**The arrange bar's *Stack across* and *Stack down* put the selected objects in a row or a column, touching, in the
order they were picked: the first picked comes first (leftmost or topmost). The row keeps the anchor where it is;
relative to the selection the first picked stays; relative to the slide the row is centred on the slide.**

* Only the one direction changes: a row keeps each object's height on the slide, a column each one's place across.
  Lining them up the other way is an alignment, one more click.
* A row that would run off the slide is moved back onto it, the anchor or the first picked with it: the server keeps
  every object on the slide and would refuse the whole step. A row longer than the slide is refused, saying why.
* Objects touch by the box around their outline, as they are aligned (a turned object by what is seen).
* The gap is none, whatever the spacing chosen for distributing: a row with gaps is *Distribute* with a fixed gap
  (D2503), which keeps the order they lie in.

**Notes.** Claude, 2026-12-11, while building task 5 (Taiga #932); for the owner's review with the spec. The note
`creates-slide-alignment.md` takes Stack from Efficient Elements: "touching, in selection order". Which object stays
follows D2503's fixed gap, so the two read alike; stacking is that distribution with no gap, in the order picked
instead of the order on the slide. Rejected: also lining the row up at the anchor's top (two steps in one button, and
no way to keep the heights).
