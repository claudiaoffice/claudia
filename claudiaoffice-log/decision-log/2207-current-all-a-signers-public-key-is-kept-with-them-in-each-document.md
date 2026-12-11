---
id: D2207
title: "A signer's public key is kept with them in each document, not in a store of the server's"
status: current
applies-to: all
date: 2026-12-10
round: "E2.14 Sign my changes with a PGP key (Taiga #861, #914; branch e2-14-pgp-signing)"
supersedes: []
superseded-by: []
---

# D2207 · A signer's public key is kept with them in each document, not in a store of the server's

**Decided by the owner on 2026-12-10 (Taiga E2.14, #914).**

Claudia has no server-wide people: a person is a name in a document (D20, D35). So a signer's PGP **public** key is kept
where the person is, in each document's list of people (`people.bin`, beside the person's inbox key), sealed like the
rest of it. When someone with signing turned on opens a document, their desktop app gives the document their public
key if the document does not have it yet; the first key a document has for a person is the one it trusts for them
(D2202). A copy of the document carries the keys with it.

**Notes.** Rejected: a store on the server of name → public key, outside documents. It would need a server-wide
identity that does not exist, and a central list of people is what D20 and D35 rule out. Accepted cost: a person's
key is registered once per document, not once per server; and rotating a key (Change…) has to reach every document
the person works in, as the next time they open it (#914). What happens when a document already holds a different
key for the person is #916.
