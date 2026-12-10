---
id: D2201
title: "A signing key stays on its device, and only its public key goes to the server"
status: current
applies-to: all
date: 2026-12-10
round: "E2.14 Sign my changes with a PGP key (Taiga #861, #913; branch e2-14-pgp-signing)"
supersedes: []
superseded-by: []
---

# D2201 · A signing key stays on its device, and only its public key goes to the server

**Decided by the owner on 2026-12-10 (Taiga E2.14, #861).**

A person's PGP private key is created on, or imported into, one device, and it never leaves it: not to the server,
not to a browser. The desktop app on that device signs the person's steps in every document opened there. The server
keeps only the person's **public** key, in each document they work in (D2207), so that others can check signatures and
add a PGP key slot for them (#918).
A browser session signs by asking the paired desktop app (the pairing mock-up), never by holding the key.

**Notes.** Rejected: the private key on the server, locked by a passphrase and unlocked in the browser (simpler, no
pairing, but a server that serves the page could take the key the moment it is unlocked), and the private key on the
server, used by the server (a signature would then prove only that the server signed). Both undo what the story is
for: verifying who wrote a change without trusting the server.
