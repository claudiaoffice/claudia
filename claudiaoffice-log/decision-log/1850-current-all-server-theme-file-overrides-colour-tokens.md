---
id: D1850
title: "A server's theme file overrides interface colour tokens, light and dark"
status: current
applies-to: all
date: 2026-12-02
round: "E17 Writing tools (map notes/e17-wayfinder, branch e17-wayfinder)"
supersedes: []
superseded-by: []
---

# D1850 · A server's theme file overrides interface colour tokens, light and dark

**A server's administrator may put a `theme.css` beside the server's settings that overrides interface colour tokens
for light and dark (for example the gloss colours); the server sends it to every client that connects. Only colour
tokens are accepted, checked so the file can inject nothing else; there is no UI for it.** The gloss tokens start as:
gloss-spelling #c01c28 / #ff7b72, gloss-prose #9a6700 / #e3b341, readability tint from #e8f0fa / #26324d (easy) through
no tint to #fae6e2 / #40263a (hard); every pairing passes contrast in both schemes. A person's own theme file waits for
the vault.

**Notes.** Today interface colours are compiled into `web/app/assets/tokens.css`, and 21 components hold literal
colours (PROC-78). The document's palette (D200) is a different thing: it belongs to the document. Mock:
`notes/mockups/e17-gloss-palette.svg`. Detail: ticket "How glosses look in composes".
