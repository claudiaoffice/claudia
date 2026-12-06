# Review notes for `scrapbook.feature` (E16.7)

For the owner to read before the scenarios are agreed. Each question has a proposed answer; cross it out or change
it. Decided already and not asked again: D1117 (floating panel, folder view, text and pictures), D1118 (no scrapbook
for a viewer), D1119 (the keys), D1120 (where it opens; with Search & replace), D1920 (what a note holds and the
limits), D1923 (sharing a copy).

## What the scenarios protect

| Scenario | Runs in | What it protects |
|---|---|---|
| View ▸ Scrapbook opens the panel over History & Chat | Chromium, Firefox | D1117, D1120: the place, the page not covered |
| The scrapbook opens in every app | Chromium, Firefox, all three apps | the key and the panel in composes, computes, creates |
| Search & replace opens in the same place; the one opened last is on top | Chromium, Firefox | D1120 |
| I jot a note, and only I see it (must not break) | Chromium, two windows | the story's key risk: a note shown to somebody else, or written to the history or the chat |
| Picture notes, folders, pins, Go, lost places, search | Chromium | D1117, D1108, D1920 |
| I share a note into the text | Chromium, two windows | D1923: a plain edit of mine; the mark only I see |

Not in this draft: the desktop clients (GTK, macOS), which follow when their shells frame the panel (`@desktop` later);
computes and creates beyond opening the panel (pinning to a cell or a slide object comes with their own scenarios).

## Questions, each with a proposed answer

1. **Removing a note.** It goes at once, and the panel shows "Note removed · Undo" for 10 seconds. *Proposed: yes, no
   confirmation dialog.* (The server keeps no undo for private notes; the panel puts the note back on Undo.)
2. **Adding a picture.** Three ways: drop a file on the panel, paste a picture into the jot field (Ctrl+V), and
   ⋯ ▸ Add picture… *Proposed: all three.*
3. **The ⋯ menu of the panel.** New folder…, Add picture…, Export my private notes… (D1922). *Proposed: these three.*
4. **Moving a note into a folder.** By dragging its row onto the folder, and with "Move to…" in the note's card (for
   the keyboard and small screens). *Proposed: both.*
5. **The Media folder.** It lists every picture note, wherever it is filed; the Inbox lists every note that is in no
   folder of mine. A picture note can therefore show in the Inbox and in Media at once. *Proposed: yes.*
6. **Alt+P with no note selected.** The panel opens and says "Select a note to pin it to the words you selected". It
   never makes a note by itself. *Proposed: yes.*
7. **Pin to selection on the Mac.** Option+P types "π". *Proposed: Control+Option+P (⌃⌥P); the menu shows it.*
8. **Esc.** Closes the panel when the focus is in it, as with Search & replace. *Proposed: yes.*
9. **Opening the panel again later.** It opens where it was last put, in this window, until the window closes; a new
   window opens it over History & Chat again. *Proposed: yes (remembered per window, not per document or person).*
10. **What the card shows.** The whole text, the picture, when it was made, its places with Go, "shared on …" if it
    was shared, and the buttons ＋ Place, Share into document, Move to…, Remove. *Proposed: these.*
11. **The "Here" filter** of the old design (only the notes pinned to the chapter I am in) is not in this version
    (D1117). *Proposed: confirmed, not built.*

## Not decided here

The look of the panel's content for the first version (folders only, no Here/By place) is to be drawn on the Penpot
page before the panel is built (task "Mocks: the scrapbook as a floating panel of folders"); the review of these
scenarios does not wait for it.
