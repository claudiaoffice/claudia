# E3.2: the web client's protocol types come from the server's own description

Branch `e3-2-protocol-types`. Decisions D2161 (answers and events are declared on the server and typed from it),
D2162 (the welcome and the hello carry the protocol version) and D2163 (a hello must name its version: no backward
compatibility yet). The first two were numbered D1960 and D1961 at first, a range E3.15 had already reserved.

## What was wrong

`web/app/lib/protocol.ts` and the sessions were a hand port of the server's protocol: method names and parameters as
strings and `Record<string, unknown>`, answers typed by each caller (`request<T>`), events as `(name: string, data:
any)`. A method or parameter renamed on the server, or a field added to an answer, showed nowhere until a person's
request was refused. The page also never said which protocol version it spoke, so a page kept open across an update
of its server could not be told apart from a current one.

## What changed

* `scripts/generate_protocol.py` also writes `web/app/lib/protocol.generated.ts` from `/api/<app>/protocol`: each
  app's methods with their parameters, what the declared methods answer, its events and what the declared events
  carry, and `PROTOCOL`. `--check` and `tests/test_protocol_generated.py` fail when it is not what the server says.
* The server declares answers and event data as closed shapes (`wire_shapes.py`; `result` and `event_data` in the
  description). The server tests' conftest checks every answer and event a test sends against its declaration.
* `LinkLike.request`, and the session's `write`, `attempt`, `changed` and `asked`, take a typed `Call`. A declared
  answer is typed by the server, not by the caller. Event handlers take the event's name and its data as one tuple
  (`EventArgs`), so the data is known by the name, and the link passes on only the events the description has.
  `tests/nuxt/protocol-types.test.ts` holds this to the type check with `@ts-expect-error` cases. A ratchet
  (`tests/wire-data-ratchet.test.ts`) holds the uses of `WireData`.
* The hello must carry `protocol` (D2163). The server refuses a hello without it, or with a version it does not
  support, with `unsupported_protocol` and the close code 4426, before the throttle and the password. Every client of
  the server protocol sends it: the web page, the installers' smoke check (`packaging/smoke_server.py`, held to the
  server's version by `tests/test_smoke_server.py`) and the end-to-end tests' clients (`tests/e2e/live.py`). The GTK
  and Neutralino apps host the web page and do not speak the server protocol themselves.

### After the review (2026-12-06)

* The page warned when the welcome named another version, and let a hello without a version in. With no backward
  compatibility (D2163) neither can happen any more, so the warning and the exception went.
* A refused hello showed the server's sentence ("This server speaks version 3 …"), which does not say what to do. The
  page now says "This page is too old or too new for the server. Reload it.", and 4426 is a final close.
* `CheckpointInfo` and `BranchInfo` were hand-written next to the generated answers, and `CheckpointInfo` lacked
  the server's `entry`. Both are now derived from the generated shapes. `Step` and `ChatMessage` stay hand-written,
  for their field comments; a type-level check holds their fields to the declared ones.
* The generated file's header said answers and events were not described. The `$ref` lookup in the generator is
  written once.

## Assumptions

* Nothing outside this repository speaks the protocol yet, so nothing has to stay compatible (the owner, D2163). A
  page kept open across an update of its server is refused at its next connect and told to reload. The session's
  `sheets` case went, because no app describes a `sheets` event.
* `Welcome` and `RestoreProposal` stay hand-written: the welcome is not a method's answer, and the server does not
  declare it yet.

## Bugs found

* Size 1: the refusal of a version did not tell the person to reload (found in review, before merge).
* Size 1: `CheckpointInfo` lacked `entry` (the drift E3.2 is about; nothing read it yet).

## Not covered

* Types for the GTK client (Python), which the story also asks for.
* The method and event types are unions over the three apps. A text session can still call a method that only
  computes has, and a method removed from one app but kept in another still type-checks.
* 6 methods and 3 events declare their shape. The rest are typed by their callers (`request<T>`).
* The shape checks run in the server package's tests only, not in the app packages' tests.

## What could not be run

No e2e journeys were run, and there was no "use it before delivery" run in a browser.
