---
id: D2023
title: "Words written again into a kept file keep the look the file gave them; new words take the look of the words before them"
status: current
applies-to: all
date: 2026-12-04
round: "Bug eater, batch 9 (branch batch-9)"
supersedes: []
superseded-by: []
---

# D2023 · Words written again into a kept file keep the look the file gave them; new words take the look of the words before them

**Taken in batch 9 for CODE-145 (docx) and CODE-134 (pptx); the owner chose the batch on 2026-12-04. Refines D217 and
D456.**

**Rule.** When a paragraph of a kept office file is written again because its words changed, every character the edit
left alone keeps the properties its run had in the file: its look (bold, size, a character style) and what it is (its
language, "do not check"). A word typed over another takes the properties of the first character of the word it
replaces, as Word gives a word typed over a selection. A word typed in takes the properties of the character before
it; at the start of the paragraph, those of the character after it, as a person typing in the other program would
get them. A run's properties are written again only where the person changed them through the model: in a pptx, a look
the person gave the whole box is written over every run of it, the kept ones too. A pptx field (a slide number, a
date) whose words are all still there, as they were, stays the field it was (CODE-163); one whose words were typed over
becomes those words, as in PowerPoint.

**Why.** The model holds none of these properties, so writing the words again as plain runs dropped them without a
word in the report of losses: an English quotation in a German text was checked as German, and names the author had
silenced were underlined again. The odt patch already changed only the characters that differ.

**How.** Which characters stayed is found by matching the old words against the new word by word
(`claudia_office_io.carried_over`; past 2000 words, by what the text starts and ends with). A link's or a picture's
characters have no run of words of their own and are filled from their neighbours.
