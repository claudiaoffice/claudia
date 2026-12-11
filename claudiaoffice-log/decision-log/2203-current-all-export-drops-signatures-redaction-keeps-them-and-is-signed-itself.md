---
id: D2203
title: "An export drops signatures; a redacted step keeps its signature, and the redaction is signed by the owner"
status: current
applies-to: all
date: 2026-12-10
round: "E2.14 Sign my changes with a PGP key (Taiga #861, #913; branch e2-14-pgp-signing)"
supersedes: []
superseded-by: []
---

# D2203 · An export drops signatures; a redacted step keeps its signature, and the redaction is signed by the owner

**Decided by the owner on 2026-12-10 (Taiga E2.14, #861).**

- **Export.** An exported file (Office formats, PDF, an unencrypted export) carries no signature information.
- **Redaction.** A redacted step keeps its signature information: that the step was signed, by which key, and that the
  signature was good. The redaction itself is a step (`core.Redaction`, D720) and is signed like any other, by the
  owner who redacts.

**Notes.** For a redacted step to keep a signature that can still be checked, a signature must not cover the step's
content directly: D2204 has it cover a salted digest of the content, which survives the redaction while the content
and the salt do not.
