---
id: D2206
title: "openpgp.js is the one OpenPGP implementation: it imports and signs in the desktop app and checks in the frontend"
status: blocking
applies-to: all
date: 2026-12-10
round: "E2.14 Sign my changes with a PGP key (Taiga #861, #913; branch e2-14-pgp-signing)"
supersedes: []
superseded-by: []
---

# D2206 · openpgp.js is the one OpenPGP implementation: it imports and signs in the desktop app and checks in the frontend

**Proposed on 2026-12-10 (#913); blocks #914 and #915 until the owner agrees.**

**openpgp.js** (6.3.3, LGPL-3.0-or-later, maintained by Proton, released 2026-11-20) does every OpenPGP operation:

- **checking** signatures, in the web frontend, so every client shows the badge from the same code;
- **importing and creating keys and signing**, in the desktop app's own process, out of reach of the page that the
  server serves: in the Neutralino shell's Node core (macOS, Windows), and in the Linux shell in a page of its own,
  served by the shell, with no network and no access from the document's page (WebKitGTK, which the shell already has).

The page asks the shell to sign a statement through the shell contract (`clients/contract`), a new message.

**Notes.** The spike of 2026-12-10 (implementation note `e2-14-pgp-signing.md`):

- openpgp.js and pysequoia 0.1.36 check each other's detached signatures, and both refuse a changed byte.
- openpgp.js imported and signed with every key GnuPG 2.4.8 exported (Ed25519, RSA 3072, NIST P-256, with a passphrase).
- **pysequoia failed to import three of six passphrase-protected Ed25519 keys from GnuPG** ("Malformed MPI"), while it
  imports them without a passphrase. Ed25519 is GnuPG's default key type, so a Linux signer on pysequoia would refuse
  every second existing key.
- PGPy is out: no release since 2022 and no wheel. The `gpg` program is out: not on macOS or Windows, and GPL-only.

pysequoia (Apache-2.0) stays useful for checking signatures in Python tests and, later, a command-line verifier.
Rejected: two implementations (pysequoia on Linux, openpgp.js elsewhere), because of the import failure and because
two implementations would each need to produce and check the same bytes.
