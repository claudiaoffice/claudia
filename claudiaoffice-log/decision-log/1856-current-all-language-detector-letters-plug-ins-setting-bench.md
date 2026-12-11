---
id: D1856
title: "The detector's letter patterns are built into each package; other detectors come from a folder; the admin picks one; CI runs the bench"
status: current
applies-to: all
date: 2026-12-06
round: "E17 Writing tools (map notes/e17-wayfinder, branch e17-wayfinder)"
supersedes: []
superseded-by: []
---

# D1856 · The detector's letter patterns are built into each package; other detectors come from a folder; the admin picks one; CI runs the bench

**The letter patterns the first detector scores a word with (D1848) are counted from the words of a language's
dictionary when its package is built, and kept in the package as `letters.tsv`. Another detector is a `.py` file in
`STATE_DIR/detectors` that defines a detector class; the server loads those files when it starts, trusted as the
server itself (D38), and leaves out, and names in its start-up banner, a file that cannot be loaded. The administrator
picks the detector on the Server settings page, in a section "Writing tools"; the change takes effect at once,
without a restart. The test bench runs in a CI job of its own on the real German and English packages, and fails when
the first detector gets any of E17.2's examples wrong.**

**Notes.** The owner's answers of 2026-12-06 to the questions before E17.2's specs, each the recommended option: the
letter patterns built into the package over counted at first use from the frequency list (which holds foreign words);
the folder now over built-in detectors only until E17.10; the Server settings page over the settings file only; CI
over a bench run only by hand. A package without `letters.tsv` (built before) still reads; the detector then scores
its words by dictionary and neighbours alone. Detail: `notes/e17-2-architecture.md`.
