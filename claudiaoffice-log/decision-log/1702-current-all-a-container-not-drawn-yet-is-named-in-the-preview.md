---
id: D1702
title: "A container that has not been drawn yet is named in the print preview, in every app"
status: current
applies-to: all
date: 2026-11-30
round: "Rotation drawn and printed alike (E10.31; UX-51, CODE-115 to CODE-118; branch `rotation-drawn`); agreed with the owner on 2026-11-30"
supersedes: []
superseded-by: []
---

# D1702 · A container that has not been drawn yet is named in the print preview, in every app

**A container with no drawing yet is not printed, and the preview says so: "An object cannot be printed: its
container has not been drawn yet."** The same note in all three apps, translated with the others (D1708). A drawn
container prints as its drawing (D390: the text is the truth, the drawing a cache) and gets no note.

**Notes.** Before this a container without a drawing was left out silently, in all three apps, and in composes and
computes even a drawn one was (CODE-117). Owner, review answer 6 of `turning-drawn.feature`, 2026-11-30.
