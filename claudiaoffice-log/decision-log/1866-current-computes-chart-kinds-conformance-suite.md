---
id: D1866
title: "Every chart kind passes one conformance suite; moving bar is guarded by recordings"
status: current
applies-to: computes
date: 2026-12-02
round: "Charts: the catalogue of chart kinds (E6.33, task #605, branch e6-33-charts)"
supersedes: []
superseded-by: []
---

# D1866 · Every chart kind passes one conformance suite; moving bar is guarded by recordings

**Every entry of the catalogue (D1860) joins one parametrised suite without code of its own.** It checks that the entry
is complete and translated; that its sample data gives a figure Plotly's validator accepts; that the preview equals the
inserted chart's figure; that empty, single-row, text and error cells do not break it; that the definition survives
saving, undo and reload; that each file format gives a native round trip or a reported loss; and that it prints.

**Bar moves with no change in behaviour**: the same definition gives the same figure, the same xlsx and ods and the same
import, and insert, undo, history and printing stay. Recordings of today's figures and files, made before the
refactoring, guard it. The visible changes are the panel (D1865) and the colours from the fifth series on (D1864).

**Notes.** Settled by the owner on 2026-12-02 (grilling Q1, Q9). The test that must not break (E6.33): a bar chart draws
and exports exactly as before.

**Named exception, 2026-12-03, by D1872:** a bar chart over a date column shows dates as the sheet does, with a recording of
its own.
