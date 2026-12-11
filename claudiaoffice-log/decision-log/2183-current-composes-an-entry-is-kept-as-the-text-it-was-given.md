---
id: D2183
title: "A bibliography entry is kept in the document as the BibTeX text it was given"
status: current
applies-to: composes
date: 2026-12-07
round: "E9.15 Bibliography model in BibTeX, slice 1 (branch claude/dazzling-faraday-kjn3cx)"
supersedes: []
superseded-by: []
---

# D2183 · A bibliography entry is kept in the document as the BibTeX text it was given

**Follows D86 (BibTeX is the inner form) and the snapshot-plus-link model of the design note of 2026-11-14; agreed by
the owner on 2026-12-07 as the key risk of E9.15 ("an added entry keeps its BibTeX text unchanged").**

**Rule.**

- An entry belongs to the document and is stored as **the very text it was given**, whitespace, braces and fields
  Claudia does not know included. Type, key, fields and their decoded values are worked out from that text whenever
  they are needed and never written back over it.
- `composes.AddBibliographyEntry` carries that text (and, as the undo of a removal, the place the entry had); it is one
  step in the history and its inverse is `composes.RemoveBibliographyEntry`. Both are commands a person's change makes
  (D2007). Redacting the step leaves a tombstone without the text (D720).
- The state of a text holds the entries' texts in the order they were added, under `bibliography`, and only when it
  has any: a text without one writes what it wrote before, so no state schema changes.
- The clients learn every entry from `bibliography` and from the event of the same name, which carries all of them:
  key, type, family names, whether there are more authors, year, title and the text. Adding is `add_bibliography_entry`
  (`bibtex`, `base`), for owners and editors; the ai does not add entries (its citations are proposals, E9.16).
