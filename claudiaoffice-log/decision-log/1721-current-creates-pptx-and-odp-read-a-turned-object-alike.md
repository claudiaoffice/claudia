---
id: D1721
title: "pptx and odp read a turned object alike: nudged in when it sticks out, upright with `turn` when it can never fit"
status: current
applies-to: creates
date: 2026-11-30
round: "Rotation through the office files (branch rotation-files): E10.32, CODE-124, CODE-123"
supersedes: []
superseded-by: []
---

# D1721 · pptx and odp read a turned object alike

**Decided 2026-11-30** by the owner (CODE-124; review question 6).

**Rule.** An odp reads a turned object as a pptx does (D1022): one whose outline sticks out of the slide is moved the
least that brings it in (`nudge_into`), and one whose outline can never fit is read upright and reported as `turn`.
The same deck as odp and as pptx comes in with the same objects at the same places and turning angles. The odp import
no longer leaves out a turned object with `off-slide-object`; that code stays for an upright object of which nothing,
or too little, is on the slide.

This replaces the sentence on ODP in the "Importers" paragraph of D1022; the rest of D1022 stands.

**An empty placeholder is no lost turn** (CODE-123): a title or body placeholder with no words is not read in, so its
turn is not counted. The reading and the report of losses ask one function of each shape (`_read_turn`), so the two
cannot disagree again.

**Notes.** The `turn` loss of an odp is counted per object the model holds; it is not one of the slide's left-out things
(those become `removed-…` when the slide is taken out, which a turn the model holds upright is not).
