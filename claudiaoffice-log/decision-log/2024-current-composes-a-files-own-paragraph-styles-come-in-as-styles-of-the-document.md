---
id: D2024
title: "A file's own paragraph styles come in as styles of the document, docx and odt alike"
status: current
applies-to: composes
date: 2026-12-04
round: "Bug eater, batch 9 (branch batch-9)"
supersedes: []
superseded-by: []
---

# D2024 · A file's own paragraph styles come in as styles of the document, docx and odt alike

**Decided by the owner on 2026-12-04 for CODE-138 ("docx and odt"); built in batch 9.**

**Rule.** A paragraph of an imported docx or odt keeps its style. A style the text app has (Body text, Title, the
headings, Quotations, the contents) is found by the name the program knows it by, as before. Any other paragraph style
of the file a paragraph uses -- a custom one, or one of the program's own like "Footer" or "List Bullet" -- becomes a
style of the document (`origin: document`) with the name a person sees for it (Word's name; an odt style's decoded
name). It is based on the style of the text its file style is based on, and on Body text when that is none. It takes
the font it names itself; the rest it inherits from the style it is based on. A file style whose name is that of one of
the text's styles ("Body text" spelt in another case) is that style. A style no paragraph uses does not come in,
unless a style that one does is based on it.

**Not read.** Only the font of such a style is read, as for the built-in styles: its size, weight, spacing and
indents are the ones it inherits in the text app. A kept file keeps the style as it had it (it is written only when the
person changes it), so another program still sees the file's look.

**What it replaces.** Every such paragraph used to become Body text with a `style` loss, so a "Footer" in Segoe UI lost
its font, Fonts… never listed it, and a person could not tell those paragraphs apart. An odt heading (`text:h`) whose
style is not one of the text's stays a heading of its outline level, and keeps its style (D2025).

**Its name in a new file.** A new docx keeps the name: python-docx's template has a "Footer" of its own, which the
text's "Footer" takes over. Only a template style that gives a paragraph its place in the document (an outline level,
a list) keeps its name for itself, so a style of the text called "Heading 7" or "List Bullet" is written as
"Heading 7 2" or "List Bullet 2" and its paragraphs do not become headings or items.

**Where it shows.** `_own_styles.OwnStyles`, used by both readers; the losses of an import no longer list a `style`
for a paragraph style of the file (an odt automatic style that names no style of the file still is).
