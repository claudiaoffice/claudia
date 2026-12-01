---
id: D1805
title: "Removing a font collection deletes its files and their copies for browsers, and says so first"
status: current
applies-to: all
date: 2026-12-01
round: "Get open fonts from font sources (E3.13 slice d, branch font-sources)"
supersedes: []
superseded-by: []
---

# D1805 · Removing a font collection deletes its files and their copies for browsers, and says so first

**Settled by the owner on 2026-12-01 (grilling Q21, Q25, Q26).** The owner asked for a way to delete fonts from the
server for real. *Remove collection…* already deletes the collection's folder; from now on it also deletes the WOFF2
copies the server made of its files for browsers, which until now stayed in the server's cache for ever (a cached
copy is deleted only if no other font collection still has a file with the same hash; an assumption of the
board's round, to be confirmed by the owner). This holds for every removal,
not only for got fonts.

The confirmation states in words what is deleted from the disk (the font files and their copies for browsers) and
how many documents open now ask for its fonts and will show a stand-in or a missing font instead (a count, never their titles: the settings page does not tell which documents are on the server, D1804); the safe button has the focus (as board
`fonts-8-manage-files` for one file). What browsers already loaded stays in their own caches; the server cannot reach
it.

**Not decided here:** taking unused font files out of a document on the server, which never shrinks by itself (D1044);
that is a backlog item of E3.13.
