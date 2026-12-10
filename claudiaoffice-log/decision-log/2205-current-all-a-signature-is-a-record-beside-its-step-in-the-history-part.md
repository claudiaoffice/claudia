---
id: D2205
title: "A signature is a record beside its step in the history part; a redaction drops its salt and keeps its digest"
status: current
applies-to: all
date: 2026-12-10
round: "E2.14 Sign my changes with a PGP key (Taiga #861, #913; branch e2-14-pgp-signing)"
supersedes: []
superseded-by: []
---

# D2205 · A signature is a record beside its step in the history part; a redaction drops its salt and keeps its digest

**Agreed by the owner on 2026-12-10 (Taiga E2.14, #913).**

A signature is kept as a **signature record** `{rev, fingerprint, content, salt, signature}` (`content` the digest
of D2204), appended to the **history part** after the step it signs, sealed with the history key like the steps
(journal and packed file alike). The step itself does not change, so the log format (D15) and every existing document
stay as they are. The server stores the record without reading or checking it.

- A reader checks a step by recomputing `content` from the command and `salt`, then the signature over the
  statement.
- **Redaction** removes `salt` from the record and keeps `content`: the signature still checks against the
  statement, and the step shows as "signed, content redacted".
- **Export** writes no signature records (D2203).
- A viewer whose slot holds no history key (D1270) sees no steps and so no signatures.
- Public keys are kept with each person in the document's list of people (D2207); a record carries the fingerprint,
  not the key.

**Notes.** Rejected: a field in the step (changes the format of every step for a feature most people leave off, and the
signature can only be made after the step exists); a part of its own (a new key domain for data that is exactly as
secret as the history).
