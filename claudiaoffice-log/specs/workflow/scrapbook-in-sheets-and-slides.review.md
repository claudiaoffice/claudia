# Review notes for `scrapbook-in-sheets-and-slides.feature` (E16.7)

For the owner to read before the scenarios are agreed. Each question has a proposed answer; cross it out or change
it. The behaviour is built as proposed (branch `e16-7-scrapbook-panel`), and runs in a browser once agreed.

## What the scenarios protect

| Scenario | Runs in | What it protects |
|---|---|---|
| Pin to the cells selected; Go; a lost place | Chromium (pinning also Firefox) | D1108 in computes |
| Share into the cell selected | Chromium, Firefox | D1923 in computes: a paste of mine |
| Pin to the object or the slide; Go; a lost place | Chromium (pinning also Firefox) | D1108 in creates |
| Share onto the slide on show | Chromium, Firefox | D1923 in creates: a text box of mine |

## Questions, each with a proposed answer

1. **What a place in computes is.** The cells selected, as the sheet and the range in A1 form ("Sheet1!B2:C4"). The
   sheet is kept by its id, so renaming it keeps the pin. *Proposed: yes.*
2. **A range when rows or columns are inserted above it.** The pin keeps its address (B2:C4 stays B2:C4); it does not
   move with the cells. Following the cells needs the named-range machinery and comes later. *Proposed: yes, for now.*
3. **A place in creates.** The object selected; with nothing selected, the slide on show. Words selected inside a text
   box pin the box, not the words. *Proposed: yes.*
4. **Flags.** composes shows a flag in the margin beside a paragraph with pinned notes. computes and creates show none
   in this version; the ring on a note's row and Go find the places. *Proposed: none for now.*
5. **Sharing in computes.** The text goes in from the selected cell, a line to a row and a tab to a column, as a paste
   does; a picture is placed at that cell as Insert ▸ Image does. With a slide on show in computes, a picture goes onto
   the slide and text is refused with "Select a cell to share the note into." *Proposed: yes.*
6. **Sharing in creates.** The text becomes a new text box on the slide on show, in one step; a picture is placed as
   Insert ▸ Image does. *Proposed: yes.*
