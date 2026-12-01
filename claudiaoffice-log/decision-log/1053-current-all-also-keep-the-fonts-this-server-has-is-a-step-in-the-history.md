---
id: D1053
title: "\"Also keep the fonts this server has\" is a step in the history, off by default, and never keeps a This-server font"
status: current
applies-to: all
date: 2026-11-30
round: "Fonts in the document (E3.13 slices g–k, branch fonts-in-document)"
supersedes: []
superseded-by: []
---

# D1053 · "Also keep the fonts this server has" is a step in the history, off by default, and never keeps a This-server font

**Settled by the owner on 2026-11-30 (E3.13 slice i).** The checkbox in Fonts… is off by default and shows, before it is
ticked, what turning it on would add in MB. Turning it on or off is a **command** (`core.KeepServerFonts`), so the
history says who did it, and it can be undone. While it is on, the document keeps the server's files of the fonts it
asks for: at once those shown *as written* from the server, and later every font a step first asks for, each through
the one door of D1048 (`DocumentFonts.keep`) and pinned *kept*. A font of a *This server* collection is never kept
(D1041; the dialog says such a font may only stay on this server); a font the server lacks is always kept (D1048).
Turning it off keeps nothing new; what is kept stays, and what a download carries follows D1044.

**Where.** The flag is part of the document's pins (`FontPins.keep_server`, written in the state as
`keep_server_fonts` only while it is on); the server's pinner is told it (`FontPinner` takes it as its second
argument). Turning it on is `WithFontPins((KeepServerFonts(True), PinFonts(...)))`: one history line, one undo. A file
the door refuses leaves its family pinned not kept, with the reason (`problem`, as D1049 does for an import).

**Assumptions.** A font in *another version* is not kept by turning it on: "Use this version" (D1054) comes first. A
*stand-in* is never kept: it is not the font the document asks for.
