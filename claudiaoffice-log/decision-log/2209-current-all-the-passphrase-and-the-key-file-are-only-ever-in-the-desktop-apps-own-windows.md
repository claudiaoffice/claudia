---
id: D2209
title: "The passphrase and the key file are only ever in the desktop app's own windows, never in the page"
status: current
applies-to: all
date: 2026-12-10
round: "E2.14 Sign my changes with a PGP key (Taiga #861, #914; branch e2-14-pgp-signing)"
supersedes: []
superseded-by: []
---

# D2209 · The passphrase and the key file are only ever in the desktop app's own windows, never in the page

**Decided by the owner on 2026-12-10 (Taiga E2.14, #914).**

The document's page is served by the server, so whatever it shows or is typed into it, a taken-over server can read.
So the page only *asks* for signing to be set up (the shell contract's `signing_*` messages) and shows the result.
The desktop app itself chooses the key file (its own Open dialog), asks for the passphrase in a window of its own (the
system's own dialog: GTK on Linux, an `osascript` alert on macOS, a Windows Forms window on Windows; none of them is
served by the server, and the passphrase never reaches the shell's page or a command line), and keeps the key.
The page learns what it shows: on or off, the fingerprint, the creation date, the key's user ids, and the public key it
gives documents (D2207).

**Notes.** Rejected: typing the passphrase into the Signing… dialog of the page (one dialog instead of two, but a
taken-over server would learn the passphrase; the key itself would still stay in the desktop app's store). The
person's name and email for a new key are typed in the page: they end up in the public key anyway.
