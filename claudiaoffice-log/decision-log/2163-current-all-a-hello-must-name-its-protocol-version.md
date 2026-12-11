---
id: D2163
title: "A hello must name its protocol version: no backward compatibility yet"
status: current
applies-to: all
date: 2026-12-06
round: "E3.2 Protocol schema as one source (branch e3-2-protocol-types)"
supersedes: []
superseded-by: []
---

# D2163 · A hello must name its protocol version: no backward compatibility yet

**Agreed by the owner on 2026-12-06 (Taiga E3.2, #848):** "We are not yet building any backward compatibility. We
should fix the clients to the new protocol in this session!"

**Rule.**

- `hello` must carry `protocol`. A hello without it is refused like one with a version the server does not support:
  error `unsupported_protocol`, close code **4426**, before the password is looked at and without counting as a wrong
  try.
- Every client of the server protocol sends the version: the web page (`PROTOCOL`, generated from the server's
  description), the installers' smoke check (`packaging/smoke_server.py`, held to the server's version by a test) and
  the end-to-end tests' clients (`tests/e2e/live.py`). The GTK and Neutralino apps do not speak the server protocol
  themselves: they host the web page.
- The page does not check the welcome's version: a server lets in only a page that speaks its own. A page kept open
  across an update of its server is refused at its next connect and tells the person to reload it.

**Notes.** Supersedes D2162 in part: D2162 let a hello without a version in, so that clients that did not send one yet
kept working, and had the page warn when the welcome named another version. Nothing outside this repository speaks
the protocol yet, so there is nothing to stay compatible with. Accepting older versions again, when the protocol
changes and clients cannot all be updated at once, is a decision of that change.
