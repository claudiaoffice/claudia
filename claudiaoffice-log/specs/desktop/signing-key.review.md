# signing-key.feature: what to review (E2.14 #914)

Defaults proposed in the scenarios: the owner only has to veto. Open questions need an answer before they are built.

## Open: needs the owner

1. **The key of Signing….** Every menu entry has a key (coding standards §12). AI… is Ctrl+Shift+Alt+E. A free
   chord in all three apps has to be found in the menu workbook before proposing one; until then the scenario is
   `@needs-decision`.
2. **Change… and documents that already hold the old key.** D2207: a document trusts the first key it holds for a
   person. After Change…, the next document I open holds my old key. Proposal: the app offers the new key, signed
   with the old one (a standard OpenPGP way to say "this is my new key"), and the document replaces the old key only
   when that signature checks. Without the old key (lost device), the new key is shown to others as a different key
   (#916). Decide in #916 or here?

## Proposed defaults

- **Where the private key is kept:** in the operating system's keychain (libsecret on Linux, the macOS keychain, the
  Windows credential store), still locked by its own passphrase. None of the shells uses a keychain today; this adds
  one dependency per shell.
- **The passphrase is asked once per start of the app**, the first time something is signed, and kept in the
  app's memory until it quits. Not in the page, not on disk.
- **Create a key** makes an Ed25519 key (openpgp.js's default, the same type GnuPG makes) with no expiry date, and
  asks for name, email and a passphrase. It does not upload the key to a keyserver.
- **Save a copy of my key…** writes the key, still locked by its passphrase, to a file the person picks. It is the only
  way the private key leaves the app, and only to where the person saves it.
- **Turning signing off keeps the key**; removing it is Change… or a later "Remove key". No "Remove" in #914.
- **Which name goes into a document with the key:** the name I have in that document (Tobi), not the name inside the
  key; the key's own user id is shown next to the fingerprint for others (#916).
- **The fingerprint** is shown as the mock-up draws it: the first and last eight hex digits in groups of four
  (`9F3A E2B0 … B271 008A`), and in full in a tooltip and when copied.
