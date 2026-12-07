---
id: D2184
title: "A citation key is in the bibliography once, whatever its case; a clash is refused"
status: current
applies-to: composes
date: 2026-12-07
round: "E9.15 Bibliography model in BibTeX, slice 1 (branch claude/dazzling-faraday-kjn3cx)"
supersedes: []
superseded-by: []
---

# D2184 · A citation key is in the bibliography once, whatever its case; a clash is refused

**Proposed by Claude on 2026-12-07 for the first slice; the owner has not confirmed it yet.**

**Rule.** A bibliography holds a citation key once, compared without regard to case, because BibTeX itself does not
tell `Victor2019` from `victor2019`. Adding an entry whose key is taken is refused with a sentence that names the key
the bibliography already has, and nothing changes.

**Notes.** E9.15 asks that a clash be "reported and resolved by the person". For a single pasted entry, refusing it is
the report and changing the key before adding again is the resolution. Importing a whole `.bib` file, or entries from
several sources, needs more: the design note proposes preferring the source's key and namespacing on a clash. That is
for the slice that brings sources.
