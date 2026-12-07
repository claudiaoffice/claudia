---
id: D2185
title: "A bibliography entry has an id the server makes and a name worked out from it until somebody chooses one"
status: current
applies-to: composes
date: 2026-12-07
round: "E9.15 Bibliography model in BibTeX, slice 1 (branch claude/dazzling-faraday-kjn3cx)"
supersedes: []
superseded-by: []
---

# D2185 · A bibliography entry has an id the server makes and a name worked out from it until somebody chooses one

**Decided by the owner on 2026-12-07** (names worked out by default, renaming allowed, no letters after the year; a
namespace of the bibliography's own).

**Rule.** Every entry has three ways of being told apart, each for one purpose:

- its **id**, made by the server (`e` and random hex) and never given twice. Citations and undo steps hold the id,
  as pointers hold ids everywhere else (D550), so a changed key or name breaks nothing.
- its **citation key**, BibTeX's own name, once in the bibliography (D2184) and written out unchanged on export.
- its **name**, what people find and call it by. Until somebody chooses one it is worked out from the entry: one
  author "Meadows 1999", two "Meadows & Randers 1999", three or more (or a list ending in `and others`) "Victor et
  al. 2019"; without authors the first five words of the title; with neither, the key. A person may rename an entry
  (`rename_bibliography_entry`; an empty name gives back the worked-out one), as one step in the history.

**Clashes.** Names are a namespace of the bibliography's, not the things' of D550: an entry may be called what a
heading is called. Within the bibliography a name is there once, whatever its case. A chosen name that another entry
has now is refused. Worked-out names step aside: entries whose worked-out names would be the same all get the longest
word of their title ("Victor 2019, Accelerating", "Victor 2019, Ladder"), and " (2)" when even that does not tell them
apart; one that meets a chosen name does the same.

**Not "2019a".** Letters after the year are what reference styles print, and nobody remembers which is which; a name
says what the work is. A citation style may still print letters: that is the style's business, worked out when the
text is shown, never stored.

**Notes.** Citation keys were considered as names (they are what BibTeX users type), and rejected as the default
because they are often machine-made (`victor2019accelerating`, `10.1038/…`) and say little to a co-author. The key is
still shown in the panel and will be found by search.
