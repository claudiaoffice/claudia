---
id: D1860
title: "A chart kind is an entry of the catalogue of chart kinds; the client and the files read the entry"
status: current
applies-to: computes
date: 2026-12-02
round: "Charts: the catalogue of chart kinds (E6.33, task #605, branch e6-33-charts)"
supersedes: []
superseded-by: []
---

# D1860 · A chart kind is an entry of the catalogue of chart kinds; the client and the files read the entry

**Every chart kind is one entry, in a Python module of its own in `claudia-computes`.** The entry says the kind's
purpose and name, its channels, its options with their types and defaults, the axes it needs, its colour policy, its
sample data, and for xlsx and ods whether the kind is a chart of that format ("native") or a picture. The client reads
the entries through the read-only method `chart_kinds`, with the texts in the person's language, and builds its picker,
channel dropdowns and options from them: there is no client code for a single kind.

**The writers of files stay in `claudia-computes-io`**, which depends on `claudia-computes` and not the other way round;
a test checks that a kind called native has a writer.

**Notes.** Settled by the owner on 2026-12-02 (grilling Q3, Q7). Bar is the first entry (#605). Maps and WebGL kinds are
not part of E6.33.
