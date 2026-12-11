---
id: D2208
title: "Preferences ▸ Signing… is a dialog of its own until there is a Preferences window"
status: current
applies-to: all
date: 2026-12-10
round: "E2.14 Sign my changes with a PGP key (Taiga #861, #914; branch e2-14-pgp-signing)"
supersedes: []
superseded-by: []
---

# D2208 · Preferences ▸ Signing… is a dialog of its own until there is a Preferences window

**Decided by the owner on 2026-12-10 (Taiga E2.14, #914).**

The Preferences menu (Shortcuts, AI…, App language) gets an entry **Signing…**, in all three apps, that opens one
dialog holding the card of the mock-up `pgp-preferences-on`: "Sign my changes with a PGP key" (off by default), and
when it is on the signing key's fingerprint and creation date with Change…. The setting belongs to the person on this
device, not to a document, and is kept by the desktop app.

**Notes.** The mock-ups draw a Preferences window with sections (General, Appearance, AI assistant, Typesetting,
Privacy & security, Advanced). That window does not exist; building it and moving the other entries into it is a
story of its own, and the card moves there when it is built. Same pattern as Preferences ▸ AI… (D1499).
