---
id: D2162
title: "The welcome and the hello carry the protocol version; the server refuses one it does not support"
status: current
applies-to: all
date: 2026-12-06
round: "E3.2 Protocol schema as one source (branch e3-2-protocol-types)"
supersedes: []
superseded-by: []
---

# D2162 · The welcome and the hello carry the protocol version; the server refuses one it does not support

**Agreed by the owner on 2026-12-06 (Taiga E3.2, #801).**

**Rule.**

- The web client knows the version it was built for (`PROTOCOL` in `protocol.generated.ts`, from the server's own
  description). If the welcome names another one, the page tells the person once that it does not match its server
  and should be reloaded, and goes on working: most methods do not change between versions.
- `hello` takes an optional `protocol`, the client's version; the web client sends it. A server refuses a version it
  does not support with the close code **4426** ("upgrade required"), and the web client says so in words. A hello
  without `protocol` is accepted as a current client, so clients that do not send one yet (GTK, desktop) keep working.
- `/api/protocol` and `/api/<app>/protocol` name the versions the server supports, as `supported` (coding standards
  §4: the server states which client versions it supports).
- For now the server supports only its own version (3). Widening it, when a version changes, is a decision of that
  change.

**Notes.** Before this the version was in the welcome and the description but nobody read it. A page cached across a
server update is the usual mismatch; a refusal is kept for a version the server knows it cannot serve.

Superseded in part, 2026-12-06, by D2163: a hello without `protocol` is refused, not taken for a current client, and
the page no longer checks the welcome's version. What stands: the hello carries the version, the server refuses one it
does not support with 4426 before the password, and the description names the supported versions as `supported`.
