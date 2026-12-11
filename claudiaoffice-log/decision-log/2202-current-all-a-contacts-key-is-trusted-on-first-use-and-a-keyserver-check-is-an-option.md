---
id: D2202
title: "A contact's key is trusted on first use; checking it against a keyserver is an option"
status: current
applies-to: all
date: 2026-12-10
round: "E2.14 Sign my changes with a PGP key (Taiga #861, #913; branch e2-14-pgp-signing)"
supersedes: []
superseded-by: []
---

# D2202 · A contact's key is trusted on first use; checking it against a keyserver is an option

**Decided by the owner on 2026-12-10 (Taiga E2.14, #861).**

By default, the first key seen signing for a person is the key trusted for that person (trust on first use). An option
checks keys against a keyserver instead. What a client shows when a known person signs with a different key is open
(with "what a failed verification looks like", #916).

**Notes.** A keyserver for everyone by default would send the names of every author of every document to a third
party, and it would fail offline.
