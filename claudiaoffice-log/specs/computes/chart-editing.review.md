# Review of `chart-editing.feature` (draft of 2026-12-03)

How to answer: "ok" accepts the proposal; anything else replaces it. What was settled on 2026-12-03 is not asked again.

| Q | Question | Proposal | Answer |
|---|---|---|---|
| 1 | Does the panel show the chart's name when changing it? Only "Show as" was said to go. | Yes; a changed name is part of the same Update and the same undo step. | |
| 2 | Update when nothing differs. | Greyed, so that there is no empty step. | |
| 3 | The panel is open, and "Chart…" of another chart or Insert ▸ Chart… is chosen. | Unchanged: it shows the other. Changed: it stays, takes the focus and says to update or cancel first. The same for the changed draft of a new chart. | |
| 4 | Deleted meanwhile, and then back by undo. | Update is possible again, with the draft as it was; if the chart came back different, "Load theirs" or "Keep mine". | |
| 5 | Changed by someone else while I changed nothing. | The panel takes the new state without asking. | |
| 6 | Someone inserts or deletes rows or columns, so the stored range moves. | Not a change: the draft and what it is compared with both follow. If all cells went, the panel says so. | |
| 7 | My own undo changes the chart while the panel is open, or the ai does. | Like any change. For my own the panel says "This chart was changed", for the ai that the ai changed it. | |
| 8 | The title of the panel. | "Change chart" (German "Diagramm ändern"); "Insert chart" for a new one. | |
| 9 | A shortcut for "Chart…" in the context menu; does a double-click open it? | Neither for now; "Move to Slide" waits for the menu rework as well (D1475). | |
| 10 | The place in the context menu. | "Chart…", then "Move to Slide" (on a sheet only). The menu "Chart on a Sheet" is called "Chart", since slides get it too. `slides.feature` (lists the entries of that menu) and the menu workbook change with the build. | |
| 11 | Does "Keep mine" mean the whole definition or only the fields I changed? | The whole, as the panel shows it: a mix of the two is what nobody chose. | |
