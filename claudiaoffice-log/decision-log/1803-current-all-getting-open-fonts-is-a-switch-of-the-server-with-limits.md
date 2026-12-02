---
id: D1803
title: "Getting open fonts is a switch of the server, on by default, and has limits"
status: current
applies-to: all
date: 2026-12-01
round: "Get open fonts from font sources (E3.13 slice d, branch font-sources)"
supersedes: []
superseded-by: []
---

# D1803 · Getting open fonts is a switch of the server, on by default, and has limits

**Settled by the owner on 2026-12-01 (grilling Q6, Q14, Q21).**

* **Server settings ▸ Fonts** gets the switch "Get open fonts when a document asks for them", **on by default**, also on
  a public server. Off, the Get buttons are hidden (the "server" reason of the menus that show what fits).
* **The server reaches only the hosts the list names.** When it cannot reach them, the row says so in words and
  nothing changes.
* **Limits:** 16 MB per file (as the starter set's fetch), 64 MB per family, at most 20 families per Get all, and a
  total for fonts got from font sources, **2 GB** by default, which an administrator changes on the page, where a line
  says what is used ("Fonts got from font sources: 140 MB of 2 GB"). Beyond it, Get says that the server's space for
  fonts is full and to ask an administrator.
