---
id: D1752
title: "A selected object wears its name as a chip; a click on a shown name opens a field with the rules of E1.13"
status: current
applies-to: creates
date: 2026-12-01
round: "Stack order, groups and names of objects (E10.33 to E10.35, CODE-136; branch e10-1-order-and-groups)"
supersedes: []
superseded-by: []
---

# D1752 · A selected object wears its name as a chip; a click on a shown name opens a field with the rules of E1.13

**A selected object shows its name above the top-left corner of its frame; the name's own text is a button ("Rename Picture 1"), shown by an underline and a pencil when pointed at. The same click zone is the name in a row of the *Objects here* list, in the bar inside a group and in the row of a group just made.** A click opens a field with the whole name selected. Enter saves; a name that is taken is refused with the name of the thing that has it, and the field stays open with the entry; Esc cancels; a click elsewhere saves a name that is fine and otherwise puts the old one back with a notice; in a list Tab saves and opens the next row's name. 1 to 60 characters, with a counter from 50. One entry "Rename Picture 1 → Logo" with an exact undo (`RenameThing`), and # references follow (E5.20). F2 opens the field in a list only; on a selected object it stays Edit text (D561), and Name & describe… (Ctrl+Alt+D, D1317) renames by keyboard. A held object shows no pencil and says who holds it; a viewer sees the name as text. The rules are the server's existing ones for things (`rename_thing`, D550); no name logic is added.

**Notes.** The owner's idea of 2026-11-30, kept on 2026-12-01; answers to `object-names.review.md` (defaults). Computes and composes get the chip with their stories.
