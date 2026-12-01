---
id: D1804
title: "A got font is a font collection of its own, Anywhere, that names neither the document nor the person who asked"
status: current
applies-to: all
date: 2026-12-01
round: "Get open fonts from font sources (E3.13 slice d, branch font-sources)"
supersedes: []
superseded-by: []
---

# D1804 · A got font is a font collection of its own, Anywhere, that names neither the document nor the person who asked

**Settled by the owner on 2026-12-01 (grilling Q8, Q15, Q21).** Every family got from a font source becomes a font
collection of its own, "Lato · Google Fonts", with the licence record *Anywhere* (D1041), its licence (OFL-1.1,
Apache-2.0 or UFL-1.0, with the licence file got along), its source (the pinned commit) and "got on request,
2026-12-01". It names neither the document nor the person: nothing links a document's people to the server (D151),
and the settings page does not tell which documents are on the server. It is an ordinary added font collection on
Server settings ▸ Fonts: an administrator may remove it, and documents that pinned it then show a stand-in or a
missing font again, and offer Get again.

Other documents that ask for the family see it *As written* (or *Other version*, D1049) the next time they ask; they get
no step of their own.
