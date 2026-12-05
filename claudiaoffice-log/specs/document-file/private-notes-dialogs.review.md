# Review: what the dialogs say about private notes (E16.8)

Questions the draft `private-notes-dialogs.feature` raises. Each has a proposed default: cross it out or change it.

1. **What is the file you get when you export your private notes?**
   *Proposed:* one HTML page, `<document> – my private notes.html`, that opens in any browser and prints: the notes by
   folder (Inbox first), each with its text, its pictures shown inside the page, the time it was made, and the words
   it was pinned to. Nothing else of the document is in it.
   *Alternatives:* a ZIP with a Markdown file and the pictures; a composes document.

2. **Where else can you export your private notes, besides the leave dialog?**
   *Proposed:* in the scrapbook panel too, when it is built (E16.7), as "Export…" in its menu. Not in File ▸ Export:
   exporting the document never takes private notes along (the last scenario), so that nobody exports them by mistake.

3. **What does the leave dialog say exactly?**
   *Proposed:* under the sentence it has now, a box: "Your private notes in “plan” are deleted when you leave. Nobody
   can get them back afterwards." and the button "Export my private notes…". The box is there whether or not you have
   notes, so the dialog looks the same for everybody.

4. **A viewer has no scrapbook (D1118). What does her leave dialog say?**
   *Proposed:* "Any private notes you had in “plan” are deleted when you leave.", without an export: a viewer cannot open
   them (an editor who became a viewer keeps them unreachable, D1118). The sentence is there for every viewer, so it does
   not tell whether she has any.

5. **What does "I forgot my password" say?**
   *Proposed:* above the fields: "The recovery key gives you a new password and keeps your role. It cannot open your
   private notes: your scrapbook in this document starts empty again." Nothing is asked to be confirmed.

6. **Changing one's own password keeps the private notes** (the slot keeps its key, D1265). No dialog changes;
   the scenario only pins down that it stays so.
