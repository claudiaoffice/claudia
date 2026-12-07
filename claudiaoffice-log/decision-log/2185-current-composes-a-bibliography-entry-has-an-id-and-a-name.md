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

**Decided by the owner on 2026-12-07** (names worked out by default, with letters after the year where they would
clash, "like 2026b - it's just that it's renamable"; a namespace of the bibliography's own).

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
has now is refused. Worked-out names step aside: entries whose worked-out names would be the same all get a letter
after the year ("Meadows 1999a", "Meadows 1999b"), and so does one that meets a chosen name. The letters go in the
order of the titles, the order the author-year style letters its citations in (D2186), so that an entry is called
what its citation prints. Entries without a year get " (2)" instead.

**Renaming is the way out.** Letters say nothing about the work, and nobody remembers which is which; that is why a
person can rename any entry (to "Meadows, Leverage points"), and a chosen name never changes by itself. The letters
of a worked-out name can change when an entry with the same authors and year is added or removed; citations hold
ids, so nothing in the text breaks.

**Notes.** Citation keys were considered as names (they are what BibTeX users type), and rejected as the default
because they are often machine-made (`victor2019accelerating`, `10.1038/…`) and say little to a co-author. The key is
still shown in the panel and found by search. The longest word of the title was considered in place of the letters
and given up for them (the owner, the same day).
