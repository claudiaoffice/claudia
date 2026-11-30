---
id: D1054
title: "Use this version re-pins a family to the files here, as a step of its own"
status: current
applies-to: all
date: 2026-11-30
round: "Fonts in the document (E3.13 slices g–k, branch fonts-in-document)"
supersedes: []
superseded-by: []
---

# D1054 · Use this version re-pins a family to the files here, as a step of its own

**Settled by the owner on 2026-11-30 (E3.13 slice i).** On a row in *another version*, editors and owners get "Use this
version". It pins the family to the files here (the document's own when it keeps the family, else the server's; kept
by the document too while D1053's checkbox is on), so the row reads *as written*. It is a history line of its own
("Fraunces: the version on this server is used"), undone as one. Any other row has no such button, and the server
refuses the method for a family that is not in another version.

**Where.** `DocumentFonts.use_this_version` makes a named `Batch` of one `PinFonts` (a server-made command, D2007);
the server method is `use_this_version`.
