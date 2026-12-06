# PGP document signing (idea, nothing built or decided)

From the very start of the conversation that later produced the server-settings work
(`e3-server-and-security.md` and the connection-indicator notes): before any of that was scoped, four screens were
mocked to think through what it would mean to let people sign their own changes to a document with a PGP key. No
story was opened, no decisions were taken, and no code exists for it — this note exists only to keep the idea and
its mock-ups findable, as asked, rather than leaving them stranded in a design canvas. Screenshots stand in for
agreed mock-ups, as in `e9-hyphenation-and-svg.md`: `mockups/pgp-preferences-off.png`,
`mockups/pgp-preferences-on.png`, `mockups/pgp-history-panel.png`, `mockups/pgp-pairing.png`.

## The idea

Some people collaborate with others whose changes they cannot otherwise vouch for — a shared document crossing
organisations, a filing that may need to prove later who wrote what. For them, each change already recorded in a
document's command history could additionally carry a cryptographic signature from its author, so that "tobi wrote
this" is something a third party can verify independently of trusting the claudia server.

Four things the mock-ups establish together:

- **Off by default, and per person.** Nothing changes for anyone who does not opt in; each person signs or doesn't,
  there is no document-wide requirement. `mockups/pgp-preferences-off.png` shows the resting state: Preferences ▸
  Privacy & security ▸ "Sign my changes with a PGP key", described as "Adds a verifiable signature to entries you
  create. Off by default — most people don't need this."
- **The key lives on one device, never copied.** Once turned on (`mockups/pgp-preferences-on.png`), the same card
  grows a "Signing key" row showing the key's fingerprint (truncated, standard PGP grouping) and its creation date,
  with a "Change…" action to rotate it. The helper text is explicit about scope: "This device can sign your changes
  in any document you open." The key is bound to the device it was created or imported on, not to a document or an
  account record on the server.
- **A browser proves it's you without the key leaving the desktop.** Signing from the web app is a problem the
  moment the key is device-bound — the private key cannot simply travel to a browser session. `mockups/pgp-pairing.png`
  mocks the answer: the desktop app shows a short-lived 6-digit code ("482 931", expiring in under two minutes) in
  an "Allow this browser to sign?" dialog that the key's owner approves or denies there; the browser side asks for
  that same code under "Pair with your desktop app". The pattern is the same shape as pairing a browser session to a
  phone app elsewhere — a code typed in one place, approved in another — applied here to delegate signing rather
  than to log in.
- **Verification shows up where the history already is.** `mockups/pgp-history-panel.png` mocks the computes
  document's History & chat panel with entries from three authors (tobi, anna, the `ai` user). Entries written while
  signing was on carry a small checkmark badge ("Signed and verified") right next to the entry; entries from authors
  who never turned signing on simply have none — signed and unsigned entries sit side by side in the same list, so
  a verified change is something collaborators notice in passing rather than a separate screen they have to go
  look at.

A fifth control appears on the same Preferences page but is a separate idea, not part of signing: "Let owners
redact history entries" ("Permanently remove entries from the document's command history."), also off by default.
It was mocked alongside signing only because both are privacy/trust controls over the same history list; redaction
and signing do not depend on each other, and nothing here settles whether or how redaction should actually work.

## What this note deliberately leaves open

Everything past the four screens: which other apps than `computes` would need this, whether per-document signing
is possible or only per-device-covers-every-document as drawn, how the web client would hold the short-lived pairing
session, what verification failure looks like, where key fingerprints would be checked against (a keyserver? a
contact's previously-seen key, TOFU-style?), import/export implications for signed history when a document leaves
claudia, and whether this becomes its own epic or a slice of E3 (server & security). None of that was discussed yet
— the idea stopped at "here is roughly the shape of it" before the server-settings work took over the conversation.

## Next step, if the owner wants to pursue it

This has not been through `/grill-with-docs` or `/domain-modeling`, has no backlog story, and has no decision-log
entry (nothing here was decided, per the convention in `notes/README.md` and `composes-tables.md`) — it is parked
exactly as a proposal note, the same way `composes-tables.md` and `organisations-entry-continuity-exit.pdf` are. If
the owner wants to move on it, the usual path applies: grill it into shared understanding, decide whether "signing"
belongs in the glossary as a domain term, and open a story in Taiga before any mock-up or architecture work starts.
