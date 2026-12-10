---
id: D2204
title: "A signature covers a signed statement of a step: its place, its author and a salted digest of its command"
status: current
applies-to: all
date: 2026-12-10
round: "E2.14 Sign my changes with a PGP key (Taiga #861, #913; branch e2-14-pgp-signing)"
supersedes: []
superseded-by: []
---

# D2204 · A signature covers a signed statement of a step: its place, its author and a salted digest of its command

**Agreed by the owner on 2026-12-10 (Taiga E2.14, #913).**

A signature is an OpenPGP **detached signature** (binary, RFC 9580 v4 or v6) over the **signed statement** of a step:
the bytes `CLAUDIA-STEP-1\n` followed by the JSON canonicalisation (RFC 8785, JCS) of

| Field | From |
|---|---|
| `doc` | the document's id |
| `rev`, `parent` | the step's revision and parent (`Revision.to_data()`) |
| `author` | the step's author, the name in this document |
| `time` | the step's time, as the server stamped it |
| `kind` | the command's kind (it survives a redaction) |
| `origin`, `of`, `via` | as in the step; absent when the step has none |
| `content` | base64 of SHA-256(`salt` ‖ JCS(`encode(command)`)), `salt` 32 random bytes chosen by the signer |

- **The step is signed after the server appended it.** The server decides the revision, the time, the pins
  (`_with_pins`) and the command of an undo; the author's client only knows the step once it comes back. The client
  signs what came back and sends the signature; until it arrives, the step is shown unsigned.
- **The digest is salted** so that a redacted step's digest cannot be used to guess what it held (a cell that held
  a four-digit number would otherwise be found by trying all ten thousand).
- **`redacted` is not covered**: redaction changes it, and the redaction is a signed step of its own (D2203).
- **`doc` is covered** so that a signed step cannot be copied into another document and still show as signed.
- **The statement is built in one place**, the web frontend's TypeScript (`web/app/lib`), for signing and for
  checking: all clients are that frontend, and JCS is exactly JavaScript's own number and string output, so no second
  implementation in another language has to agree with it byte for byte.

**Notes.** Rejected: signing the command the client sends (the server may change it before it is stored, and an undo
is built by the server); signing the content unsalted or uncovered (a redacted step would lose its signature, against
D2203); a signature over the whole history (one change would break every later signature, and a reader could not
check one step alone).
