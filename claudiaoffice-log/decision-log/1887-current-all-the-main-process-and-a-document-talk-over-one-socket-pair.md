---
id: D1887
title: "The main process and a document process talk over one socket pair; a document's frames pass unread"
status: current
applies-to: all
date: 2026-12-04
round: "E3.15 Module workers and offloading: crash isolation (grilling with the owner, 2026-12-04; branch e3-15-crash-isolation)"
supersedes: []
superseded-by: []
---

# D1887 · The main process and a document process talk over one socket pair; a document's frames pass unread

**A document process is linked to the main process by one socket pair carrying length-prefixed messages. A window's
frames go through as text, and the main process does not parse them. Control messages are small JSON: enter (a hello),
close, hang up, heartbeat, the count of open documents, changed settings, job tokens, and the calls a document makes to
the main process (adding a font to the server, D1057; getting a font from a font source, D1800).**

**Notes.** Owner, 2026-12-04 (Q15). The seam is already there: `_Live` (`app.py`) treats a document as frames in
(`handle`) and frames out (`send`, `hang_up`). The first slice makes it explicit in one process (the gateway and the
administration reach documents only through enter and a session) before any process is started.
