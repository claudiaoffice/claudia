---
id: D2025
title: "An odt heading's own style comes in based on the heading of its outline level"
status: current
applies-to: composes
date: 2026-12-04
round: "Bug eater, batch 10 (branch batch-10)"
supersedes: []
superseded-by: []
---

# D2025 · An odt heading's own style comes in based on the heading of its outline level

**Decided by the owner on 2026-12-04 for CODE-164 ("keep it, as a heading"); built in batch 10.** It adds to D2024.

**Rule.** An odt heading (`text:h`) whose paragraph style is one of the file's own and is based on none of the text's
headings (a "Chapter heading" based on Standard, which sets no outline level) keeps that style. The style comes in as a
style of the document, as D2024 says, but based on the text's heading of the paragraph's outline level, not on the
style its file style is based on. So the paragraph stays a heading of its level, with its name and the font it names.

**Edges.** A heading of a level the text has no heading for comes in as body text with a `heading-level` loss, as
before. A file style that both headings and plain paragraphs use comes in once, based as the first paragraph in it
asks; LibreOffice keeps headings and body text in separate styles, so this is rare.

**What it replaces.** The heading came in as the text's heading of its level and its own style was dropped, with no
`style` loss: the person could not tell the style had been there, and its font never reached Fonts….

**Where it shows.** `odt._heading_base` and the `base` of `_own_styles.OwnStyles.of`.
