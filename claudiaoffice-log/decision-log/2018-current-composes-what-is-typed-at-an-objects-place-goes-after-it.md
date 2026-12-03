---
id: D2018
title: "What a person types at the place an object floats from goes after it, and the object stays"
status: current
applies-to: composes
date: 2026-12-03
round: "Bug eater, batch 7 (branch batch-7)"
supersedes: []
superseded-by: []
---

# D2018 · What a person types at the place an object floats from goes after it, and the object stays

**Proposed default of batch 7 (UX-108), built; carries out what D1780 says. The owner may veto the middle-of-words case.**

**Rule.** Words typed (or pasted) at the very place an object that floats hangs from go on after its place: the object
stays where it is on the page. This holds at the start, in the middle and at the end of a paragraph, and through undo and
redo. Words typed before the place take the object along as they always did (D179). Words put *in place of* others stay in
front of an object that hung behind those. A table does not float: it goes along, so that Enter at the end of its
paragraph still takes it along (D1781).

**How.** The rule is part of the step: `InsertText.keep`, set by `replace_text` when nothing is replaced, and not written
when false (as `SplitParagraph.keep`, D1331). `DeleteText.keep` is that of the words it takes back, so redo does the same.
Steps of older logs have no `keep` and replay as they did; an undone deletion puts its words back in front of the object
they were in front of. Cursors, zones and proposals follow the text as before.
