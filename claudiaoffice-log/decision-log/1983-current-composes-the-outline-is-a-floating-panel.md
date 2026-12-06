---
id: D1983
title: "The outline is a floating panel on the left; sections are dragged there, not in the text"
status: current
applies-to: composes
date: 2026-12-05
round: "E9.12 Outline view (branch claude/e9-12-composes-build-12a9ac)"
supersedes: []
superseded-by: []
---

# D1983 · The outline is a floating panel on the left; sections are dragged there, not in the text

**View ▸ Document Outline (Ctrl+Alt+O) opens a non-modal panel that floats over the left of the text and is moved by its title bar, as Search & replace is (D282). It lists the headings of the main text by level, the title not among them; marks the section the caret is in; folds lower headings in the panel only (the text never folds) and says how many a folded heading hides; filters the headings; shows a colleague's initial on the section they are writing in. A click on a heading shows it in the text with the caret at its start, and the row keeps the keyboard, so that its keys work at once; Enter or a double click goes into the text, to write. Sections are dragged in the panel; the text stays as it is during the drag and changes on the drop, for everybody. Where the panel was left is remembered per person and per document, in this browser, as every view setting is.** In the panel, Alt+Shift+↑/↓ move the chosen section, as in Word's outline.

**Notes.** The owner, 2026-12-05: a floating panel like Search & replace (Q3), headings only with folding in the panel (Q5), drag in the panel and not in the editor, and the three defaults of the mock-up `notes/mockups/composes-outline-panel.svg` (no live preview of the text while dragging, a filter field, the place remembered per person and per document). The entry is called Document Outline, not Outline as in the mock-up: the catalogue has one translation per English text and "Outline" is already the outline of a shape (German "Kontur"); the outline of a text is "Gliederung". Rejected: a docked pane (it would narrow the text) and folding sections in the editor (it touches the caret, search and locks; a story of its own if wanted).

Changed on 2026-12-05 with the owner, who found that after a click on a row Alt+Shift+arrows did nothing: the click had sent the keyboard into the text.

Changed on 2026-12-06 with the owner: the key is Ctrl+Alt+O, the house pattern for an app's own commands (D360), not Ctrl+Shift+Alt+O, which D360 keeps for rare, weighty entries. Plain Alt+O was rejected: on a Mac it is Option+O, which types "ø". Ctrl+Alt+O is computes' Outcomes of This Cell…, and keys differ by app.
