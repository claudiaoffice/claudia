---
id: D2161
title: "What a method answers and what an event carries are declared on the server, described, tested and typed from it"
status: current
applies-to: all
date: 2026-12-06
round: "E3.2 Protocol schema as one source (branch e3-2-protocol-types)"
supersedes: []
superseded-by: []
---

# D2161 · What a method answers and what an event carries are declared on the server, described, tested and typed from it

**Agreed by the owner on 2026-12-06 (Taiga E3.2, #800).**

**Rule.** The server is the one source of the wire's shapes, for answers and events as it already was for parameters:

- A method declares what it answers as the return annotation of its handler, a `TypedDict` (or a list of one, or
  `None` and plain JSON types). `MethodTable.method` reads it when the method is registered, and
  `MethodTable.describe` gives it as `result`, a JSON Schema, next to the method's parameters.
- An event declares what it carries as a `TypedDict` in `protocol.EVENT_DATA`, next to its text in `EVENTS`, and the
  description gives it as `event_data` (name → JSON Schema) next to `events` (name → text). `EVENTS` itself stays a
  map of texts: it is public API (`claudia_server.__all__`), and readers of `events` see no change.
- A shape is a `TypedDict` in `claudia_server.wire_shapes`, marked `closed`. A handler annotated with a loose `dict`
  or `Any` declares nothing. A declared shape is closed: a field the server sends must be declared
  (`extra="forbid"`), so a client cannot miss one.
- While the server's tests run, every answer of a method that declares a result and every pushed event that declares
  data is checked against its declaration; a mismatch fails the test that caused it. In production nothing is checked:
  the cost would be paid on every frame for a fault the tests catch.
- `scripts/generate_protocol.py` writes the declarations into `web/app/lib/protocol.generated.ts`; a request's answer
  and an event's data are typed from them in the web client, and `WireData` is left for what is not declared yet.

Declaring is done method by method and event by event: a method or event without a declaration has no `result` or
`data`, and the client keeps its own type or `WireData` for it (the ratchet in `web/tests/wire-data-ratchet.test.ts`
counts what is left).

**Notes.** Rejected: types written by hand in each client (they drift, which is what E3.2 is about); answers described
in the prose `doc` only (nothing can check prose); checking every answer in production. The JSON Schemas come from
pydantic (`TypeAdapter`), which the server has through FastAPI. The first declared are what a session reads at every
load (`log`, `history`, `checkpoints`, `branches`, `ping`) and the events `command`, `history` and `chat`.
