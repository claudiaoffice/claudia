# Review of `computes/move-to-sheet.feature` (draft of 2026-12-03)

How to answer: "ok" accepts my proposal; anything else replaces it. When all are answered I move the answers into the
feature file and D1867, take `@draft` and `@needs-decision` off, and delete this file.

Already settled (not asked again): the sheet and place of the source, the nearest sheet to the left when the source is
gone, 480 × 300, the sheet is shown, one undo step, name and source kept, the empty slide goes (D1867).

| Q | Question | Proposal | Answer |
|---|---|---|---|
| 1 | The source is gone and no sheet stands to the left of the slide. Or the workbook has no sheet at all. | The nearest sheet to the right. With no sheet at all the entry is greyed with "This workbook has no sheet." Not: making a sheet. | |
| 2 | The source is gone: where on that nearest sheet? | One empty column to the right of what is written there, in row 1; A1 on an empty sheet. No notice: the sheet is shown with the chart on it. | |
| 3 | What counts as "gone"? | Only a name that no longer exists, also one that was renamed, since a chart does not follow a rename (D609). A `SQL()` result that fails at the moment is not gone: the cell of its query stands for its cells. A range is never gone, since a sheet with a chart's range on it cannot be removed. | |
| 4 | The source ends at the right edge, so there is no room beside it. The sheet goes to column XFD, but the web client shows it to ZZ only. | "Room" means that the whole chart can be seen in the sheet as shown. Otherwise one empty row below the source, as far to the left as the whole chart needs; with no room there either, at the source's first cell, over it. Not: at column XFD, where nobody can see it. | |
| 5 | Something lies there already. | Cells: the chart floats over them, as an inserted chart does. Objects: it goes in front of them; only when an object hangs at exactly that cell does it step one row down and one column right until it finds one that is free, so that two charts of the same cells do not lie exactly over each other. | |
| 6 | Selection and focus afterwards. "Move to Slide" shows the slide with nothing selected (D1473); a chart inserted on a sheet is selected (D1475). | Selected, scrolled into view, the sheet has the focus: a sheet is large, so she sees which chart it was and can drag it at once. | |
| 7 | Undo when a colleague has since taken the slide's name, or has emptied and so removed the slide that had stayed. | Refused, and nothing changes, as when undoing a deleted slide today. Only the words of the second case need work: today it says "unknown holder 'p5cc79f8b'". Not: bringing the slide back under another name. | |
| 8 | The key, the place in the menu, the word. | No key, as "Move to Slide" has none (D1475; the gap waits for the menu work, for both at once). A context menu of its own in the menu definition, "Chart on a Slide", the sister of "Chart on a Sheet", with the one entry `edit.move-to-sheet`, editors and owners, last in the object menu. No new condition of D1601. German: "Auf Blatt verschieben". | |
| 9 | The history line. | "Move to sheet", English as all history labels are (UX-22), like "Move to slide". | |
| 10 | A chart in an object group on a slide. Groups are E10.34 (creates only), so there are none in computes yet and no scenario. | Not offered for a member of a group, like the other moves between holders; the story that brings groups to computes writes the scenario. | |
| 11 | A chart with several subplots (later) whose sources are on different sheets. | The source of the first subplot decides. No scenario yet: a chart has one subplot (D1861). | |
| 12 | The mark "must not break". `tests/test_must_not_break.py` reads story numbers only, so `@must-not-break:UX-119` would be ignored without a word. | `@must-not-break:E6.33` (the story #606 belongs to) on "The chart is beside its cells and is the chart it was", in addition to the one in `charts.feature`. | |

Not asked, because a rule that exists answers it: a slide with other objects stays and one left empty goes (D1472); a
colleague whose slide goes sees the tab before it (D1473); a chart a colleague holds is not moved; undo after a
colleague moved, resized or deleted the chart is refused; a viewer's object menu has only its greyed line (D1603).
