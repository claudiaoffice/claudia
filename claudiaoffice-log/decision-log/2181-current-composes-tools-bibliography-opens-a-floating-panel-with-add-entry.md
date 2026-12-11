---
id: D2181
title: "Tools ▸ Bibliography… opens a floating panel of the text's entries, with Add Entry…; composes only for now"
status: current
applies-to: composes
date: 2026-12-07
round: "E9.15 Bibliography model in BibTeX, slice 1 (branch claude/dazzling-faraday-kjn3cx)"
supersedes: []
superseded-by: []
---

# D2181 · Tools ▸ Bibliography… opens a floating panel of the text's entries, with Add Entry…; composes only for now

**Agreed by the owner on 2026-12-07 (chat about the first slice of E9.15).**

**Rule.**

- The bibliography is **composes only** for now, as D86 and E9.15–E9.17 say. Whether citations reach computes and
  creates (the mock-ups `notes/mockups/bib-*.svg` draw all three) is still open.
- The menu entry is **Tools ▸ Bibliography…**, with the key D1617 gave it, **Ctrl+Shift+Alt+O** (Cmd+Shift+Option+O
  on macOS); anyone may open it. The View ▸ Bibliography submenu and the keys of the design note of 2026-11-14
  (`notes/bibliography-design-2026-11-14.md`) are not used: those keys belong to Reference in Chat (Ctrl+Alt+X, D551,
  D1607), Replay History (Ctrl+Alt+Z, D551), Rotate By… (Ctrl+Shift+Alt+Z, D1024) and Number Headings
  (Ctrl+Shift+Alt+B).
- It opens a **floating, non-modal panel** over the right of the text (as the mock-up `bib-2-panel-composes.svg`),
  moved by its header like Search & replace (D282) and the outline (D1983), where it was left kept for the document in
  this browser; Esc closes it. Each entry shows its citation key, who wrote it and when ("Victor, Geels & Sharpe ·
  2019") and its title.
- **Add Entry…** at the foot of the panel opens a dialog where one entry is pasted or typed as BibTeX. What the server
  refuses is said under the field, and the dialog stays open until the entry is added. Someone who may only look sees
  a line saying so instead of the button.

**Notes.** The first slice has no sources, citations, link states, search, sort or removal. The panel is not in the
stack of Search & replace and the scrapbook (`floating-panels.ts`); the movable-panel component of the design note is
still a proposal.
