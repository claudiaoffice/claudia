---
id: D2242
title: "Word styles in the editor: a button of their own, Ctrl+I and Ctrl+B by purpose, no underline key, the look changed only everywhere"
status: current
applies-to: composes
date: 2026-12-11
round: "Word styles (grilling of 2026-12-11; E9.35; branch claude/inline-marks-concept-f334da)"
supersedes: []
superseded-by: []
---

# D2242 · Word styles in the editor: a button of their own, Ctrl+I and Ctrl+B by purpose, no underline key, the look changed only everywhere

**A Word style ▾ button sits beside the Style button** in composes' style bar, listing the word styles drawn in their
own look (never at their size, D300) and "None"; the Format menu gets *Apply Word Style ▸*. There is no floating
toolbar over a selection, and the paragraph styles' gallery does not mix the two.

**Keys.** Ctrl+I is Emphasis, Ctrl+B is Strong; Code gets an Alt+letter key by E5.31's rules (D2141). Ctrl+U applies
nothing and shows once a hint that underline is kept for links and that Emphasis and Strong make words stand out.

**Applying.** With no selection, the key or button switches the word style on or off for what is typed next. Typed
characters take the word style of the character before them (as D2023 does for kept office files). Applying a word
style over a selection replaces whatever word styles were there; applying one that already covers the whole selection
removes it.

**Changing the look.** "Look…" on styled words offers only "Change this word style everywhere…" and a way to a new word
style in All styles; there is no deviation from a selection (D306, D75).

**Seeing it.** The button shows the word style under the caret; hovering styled words shows the word style's name and
purpose. Foreign word opens the language chooser for those words (the language stays apart from the style, E17.7).
Built-ins are drawn as what they mean: Emphasis `<em>`, Strong `<strong>`, Code `<code>`, Raised and Lowered
`<sup>`/`<sub>`; other word styles are a `<span>` whose `aria-description` is their name; a tagged PDF tags
Emphasis and Strong alike.

**Notes.** A separate button was chosen so that the difference between a paragraph's style and its words' is visible
at a glance; a floating toolbar invites styling each sentence. The familiar keys are kept but mean a purpose. A view
that tints all styled words to review a document (*View ▸ Show Word Styles*) and finding or replacing by word style
are later stories.
