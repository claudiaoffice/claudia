# E2.14 Sign my changes with a PGP key: the basics (#913, D2201–D2206, branch `e2-14-pgp-signing`)

Taiga story #861, task #913. Nothing is built yet: this note records the spike behind the decisions and the threat
note the coding standards ask for (§7) before any code that signs. The idea's first note and its screenshots are on
branch `pgp-keys` (`notes/pgp-document-signing.md`).

## The shape

```
 desktop app (shell process)              web frontend (the page)                 server
 ───────────────────────────              ───────────────────────                 ──────
 private key (openpgp.js)                 sends a command  ──────────────────────▶ appends the step
                                          ◀────────────────────────── the step, as stored
                                          builds the signed statement (D2204)
 signs the statement  ◀── "sign" ──────── (shell contract)
                     ─── signature ─────▶ sends the signature record ───────────▶ stores it beside the step
                                                                                  (history part, D2205)
 every reader:                            checks statement + signature against
                                          the author's public key (openpgp.js)
```

A browser without the key asks the paired desktop app over the server (#917); the shape is the same, only the "sign"
arrow crosses the server.

## The spike (2026-12-10)

Run in a scratch folder, not in the repository: pysequoia 0.1.36 (wheel for CPython 3.14), openpgp.js 6.3.3 on Node 26,
GnuPG 2.4.8.

| Check | Result |
|---|---|
| pysequoia signs, openpgp.js checks; and the other way round | both good; one changed byte refused on both sides |
| openpgp.js imports a passphrase-protected GnuPG export and signs: Ed25519, RSA 3072, NIST P-256 | all good |
| pysequoia imports the same exports and signs | RSA and P-256 good; **Ed25519 failed for 3 of 6 keys** ("Malformed MPI", after a correct passphrase); the same keys without a passphrase are good |
| pysequoia checks a signature openpgp.js made with a GnuPG Ed25519 key | good |
| PGPy | not tried: last release 2022, no wheel |

The Ed25519 failure decides D2206: GnuPG makes Ed25519 keys by default, so a signer on pysequoia would refuse about
every second key people already have. pysequoia stays fine for checking.

## Threat note

What a signature should prove: the person who holds this key put this step at this place in this document. What it
should survive: a server that is curious, broken or taken over.

| Threat | Answer |
|---|---|
| The server forges a step in somebody's name | It cannot sign it: the private key is never on the server (D2201). The step shows unsigned. |
| The server changes a signed step (content, time, order) | The statement covers revision, parent, time, author, kind and the content digest; any change breaks the signature. |
| The server copies a signed step into another document | The statement covers the document id. |
| The server drops a signature record | The step shows unsigned, not "failed". Not detected: a server can make a signed step look unsigned. A person who always signs could later be shown as "should be signed" (open, #916). |
| The server drops whole steps or reorders history | Each statement names its parent, so a gap shows where a signed step's parent is missing. Not detected for unsigned steps. |
| The server serves a page that asks the shell to sign something false | The page can ask the shell to sign any statement, but cannot get the key. **Open for #915:** the shell should sign only statements whose author is the signed-in person and whose document is the one open in that window, and rate-limit; it cannot see whether the command is what the person did. |
| The server serves a page that lies about verification | The badge is shown by the page the server serves, so a taken-over server can show a false badge to people who use its page. The signatures stay checkable by any other tool (a command-line verifier with pysequoia, later). This is the limit of checking in the frontend. |
| A redacted step's digest gives away what it held | The digest is salted, and the salt goes with the redaction (D2204, D2205). |
| A contact's key is swapped | Trust on first use pins the first key per person (D2202); a different key later is shown, not trusted silently (#916). |
| The device with the key is stolen | The key is passphrase-protected at rest on the device (#914); revocation and rotation (Change…) are #914. |
| A signature record from outside is hostile (huge, malformed) | Records are size-limited and parsed by openpgp.js; a record that does not parse shows as a failed signature, never as an error that stops the document. |

Logs never contain keys, statements or signatures (coding standards §6); signing is an audit event only when the key
changes (rotation), not for every step.

## #914, first layer: the public key in the document (D2207)

- **Document file** (`claudia-document-file` 0.14.0): `Person.signing_key` in the sealed list of people, written only
  when a person has one, so files without keys are byte-for-byte what they were and the format stays 3.
  `set_signing_key(path, keys, name, key)` keeps the first key (`True`), takes the same key again without writing
  (`False`), refuses another (`SigningKeyTaken`). Needs only the content key, so a viewer gives her own key too.
- **Only a public key is kept.** `signing_key.check_public_key` walks the OpenPGP packet framing (RFC 9580 §4.2, old
  and new headers: GnuPG writes the old, openpgp.js the new) and refuses a secret-key or secret-subkey packet anywhere,
  armored text, cut-off or partial-length packets and more than 64 KiB. It reads no packet's contents: no
  cryptography of ours. The same check runs when a file is read, so a hand-made file cannot slip a secret key in.
- **Server** (`claudia-server` 0.55.0): the wire method `set_signing_key "key:str"` (base64). The name is the
  connection's person, never a parameter; the ai is refused. Errors: `signing_key_taken`, `bad_request`,
  `unavailable`.
- **Found while building:** `recover_access` (the recovery key) rebuilds the person it lets back in, so her signing key
  is dropped with her old key pair, and the next key given is trusted as the first. Whoever holds the recovery key can
  already take a person's place, so this adds no power, but #916 should show "new key since recovery" rather than
  nothing. Left as it is for now.

## #914, second layer: the key on a Mac or Windows device

- **`clients/neutralino/src/signing/keys.ts`** (openpgp.js, nothing of Node's): `importKey(file, passphrase)` reads an
  armored or binary private key, checks the passphrase and that the key can sign, and locks a key that had no
  passphrase with the one given; `createKey(person, passphrase)` makes an Ed25519 key (v4, `ed25519Legacy`, what
  GnuPG makes) with no expiry. Both give `{info, locked, publicKey}`: `publicKey` is the binary public key a document
  gets, `locked` the armored private key still under its passphrase. Refusals are `KeyRefused` with a `problem`
  (`not_a_key`, `no_private_key`, `wrong_passphrase`, `cannot_sign`, `no_passphrase`) for the dialog. The fixture
  `ed25519-gnupg.sec.asc` is one of the GnuPG keys pysequoia refused, kept as the case behind D2206.
- **`clients/neutralino/src/signing/key-store.ts`**: `macKeychain()` (login keychain, `security`, item
  `de.claudiaoffice.signing-key`) and `windowsProtected(file)` (DPAPI `CurrentUser` through PowerShell, the protected
  key in a file written `0600`). The key is passed on **standard input** only: arguments are visible to every process
  (`ps`). The Mac's key is base64 inside the `security -i` command, so no character in it can end the command.
- **Not run on a real Mac or Windows yet**: the tests fake `security` and PowerShell. The commands are the documented
  ones (`security -i`, `ProtectedData.Protect`), but the first run on each system is still to be done.
- **Dependency (coding standards §7):** openpgp 6.3.3 (exact), for every OpenPGP operation (D2206). Alternative:
  pysequoia, which refused half of GnuPG's Ed25519 keys; the `gpg` program, not on Macs or Windows. Maintained by
  Proton, last release 2026-11-20, no dependencies of its own. Licence LGPL-3.0-or-later, which fits the GPL-3.0 of
  the client.

## #914, third layer: the key on a Linux device

- **`clients/linux/src/claudia_shell_gtk/signing_store.py`**: `SecretServiceKeyStore` keeps the locked key in the
  Secret Service through libsecret (schema `de.claudiaoffice.SigningKey`, label "Claudia signing key"): GNOME's login
  keyring, which the owner knows as "Passwords and Keys", and KDE's wallet alike. No file of ours, no command line.
  A desktop without a Secret Service gets `KeyStoreProblem` with the service's own words.
- **Tests against the real service** run in a child process on the session bus the tests were started with (the test
  process has none on purpose, so GTK applications register locally; `conftest.py` keeps the bus aside in
  `CLAUDIA_TEST_SESSION_BUS`), in the service's **session** collection, which lives in memory until logout: nothing is
  written into the person's login keyring. Without a session bus (CI) they are skipped.
- **Not yet:** the Linux signing page (openpgp.js from keys.ts in a page of the shell's own), which imports and creates
  the key the store keeps.

## #914, fourth layer: the Linux signing page

- **Shared requests** (`clients/neutralino/src/signing/page.ts`): `handleSigningRequest` takes `{id, op: "import",
  file (base64), passphrase}` or `{id, op: "create", name, email, passphrase}` as plain JSON and answers `{id, ok,
  key: {fingerprint, short, created, userIds, locked, publicKey}}` or `{id, ok: false, problem, message}`. The
  Neutralino core will call it directly; the Linux page wraps it.
- **The page** (`tools/build-signing-page.mjs`): `signing-page.html` with `default-src 'none'; script-src 'self'` and
  `signing-page.js` (341 KB with openpgp.js, its licence notice beside it). Built, never checked in: the Debian build
  runs it after the web frontend. Its test runs the built bundle with a stand-in for WebKit's handler.
- **The Linux host** (`signing_page.py`, WebKit; `signing_requests.py`, no GTK): a web view never shown, with a web
  context of its own (its own web process), an ephemeral network session, the scheme `claudia-signing` served from two
  files and registered as secure (openpgp.js needs WebCrypto), navigation refused except to the page, answers taken
  only from it. A request is JSON inside a JavaScript string literal, so nothing in a passphrase can end the call;
  requests and answers are never logged.
- **Run against real WebKit** (WebKitGTK 2.52, under Xvfb): the page loads in a view that is never shown, creates a
  key, imports the GnuPG Ed25519 key with its passphrase through WebKit's own WebCrypto, and answers a refusal
  (`tests/test_signing_page.py`; skipped where WebKit's GObject bindings, `gir1.2-webkit-6.0`, are missing).

## #914, sixth layer: the Linux shell offers signing

- **The flows** (`signing_desk.py`, no GTK, every part injected): `signing_status` describes the kept key without its
  passphrase (`describe`, new in the shared code: OpenPGP keeps a locked key's public parts readable);
  `signing_import` is the shell's Open dialog, its passphrase window, the signing page, the secret storage, then on;
  `signing_create` the passphrase window (twice) and the same; `signing_turn` on (needs a key) or off (keeps it). The
  page is told only what the dialog shows and the public key (D2209); a reply never carries `locked`. One request at
  a time; a second is refused as `busy`. A public key over the contract's 36 KiB is `refused` / `too_large`.
- **The passphrase window** (`passphrase_dialog.py`): an `Adw.AlertDialog` with password entries; for a new key the
  button is enabled only when the passphrase has 8 characters and is typed twice the same; the entries are emptied
  when it closes.
- **Put together** (`signing_window.py`): only where the signing page is built and the secret storage answers; the
  signing page (a web process) starts at the first request and is shared by all windows; a key file over 1 MiB is not
  read.
- **Run:** the chain with the real signing page in WebKit and a GnuPG key (`test_signing_page.py`), the window in GTK
  (`test_passphrase_dialog.py`). Not run: a person clicking through it in the app, because the web page has no
  Signing… dialog yet.
- **Found and fixed while building:** after the secret storage failed, the desk stayed busy and refused every later
  request (a failure was answered like the busy refusal, which must not end the request under way).

## #914, seventh layer: Preferences ▸ Signing… in the web app

- **Menu** (D2208): `config.signing`, "Signing…", in all three apps, key **Ctrl+Shift+S** (Cmd+Shift+S on a Mac),
  chosen by the owner on 2026-12-10 after Ctrl+Shift+Alt+J, the one chord of that family the web table left free,
  turned out to be Format ▸ All Numbering on macOS (`tests/test_menu_keys.py` checks the macOS keys too). Row added to
  the menu workbook after AI…, with the next free `#` (120); its one formula column was rewritten for every row with
  the range grown to 123, and the two conditional formats that cover the rows around it grown by one. Allowed in the
  print preview like the rest of Preferences (UX-103).
- **Shell bridge** (`web/app/lib/shell-bridge.ts`): `canSign` (the shell offers `signing`) and `signing(ask)`, which
  sends a request under a name of its own and resolves with the answer to that name; where the shell cannot sign it
  rejects at once. The page's requests carry no field for a key file or a passphrase (D2209).
- **Dialog** (`SigningDialog.vue`, logic in `web/app/lib/signing.ts`): the switch and its words from the mock-up; on,
  the key's short fingerprint (the full one as a tooltip), its day and owner, and Change…; turning on with no key, or
  Change…, offers Import a key… and Create a key (name and email typed here, since they go into the public key; the
  passphrase is the desktop app's). In a browser the switch cannot be turned on and the dialog says why. The page says
  the known refusals in the person's language; for failures it shows the desktop app's words.
- **Not built:** "Save a copy of my key…" (the spec's proposed default) needs a message of its own in the contract.
- **Used in the running Linux app by the owner, 2026-12-10** (computes, from this branch, `start-linux-client.sh`):
  Ctrl+Shift+S, the switch, Create a key, the desktop app's passphrase window, the key shown with its fingerprint and
  date; it worked as the spec says. Not yet tried there: Import a key…, Change…, turning off and on, a refusal.

## #914, eighth layer: the open document gets my public key

- **`web/app/lib/signing-handover.ts`**: `giveSigningKey(shell, request)` asks the desktop app how signing stands and,
  when it is on with a key, sends the document that key's public part with `set_signing_key`. It never throws: the
  answers are `given`, `had` (the document had it), `off` (off, no key, or a browser: nothing is asked or sent),
  `taken` (the document holds another key of mine; logged for now, what the page says is #916), `unavailable` (no
  signing keys on this server) and `failed` (the document opens all the same).
- **When**: at the end of every `reload()` of a session (opening and reconnecting), not waited for, so a desktop app
  slow to answer holds nothing up; and when the Signing… dialog turns signing on (`signed`), so an open document gets
  it at once.
- **Linux desk**: only import and create, which open the shell's windows, are one at a time; a status asked while such
  a dialog is open is answered, where it had been refused as busy.
- **The shell may answer `welcome` after a session has loaded**, and a handover at the end of `reload()` then finds no
  shell to ask. `DocumentFrame` therefore also hands the key over once the shell can sign and the session is open,
  whichever comes last; at worst the document answers "had it" twice. `giveSigningKey()` uses the live link (not the
  past or a preview, and no unhandled rejection without one).
- **Run in the app by the owner, 2026-12-10** (Linux, computes): with signing on, opening two documents gave each the
  key. Their sealed lists of people grew from 329 to 1068 bytes, the same in both; a document not opened stayed as it
  was. A first try failed because the app served a web build made before the handover was written: rebuild
  `web/.output` before a run (`start-linux-client.sh` does unless `CLAUDIA_SKIP_WEB_BUILD=1`).

## #914, ninth layer: the Mac's desktop app offers signing

- **The flows** (`clients/neutralino/src/signing/desk.ts`): the Linux desk's, in TypeScript, every part handed in. The
  core makes it at the first `signing_*` request and calls openpgp.js (`page.ts`) directly: no signing page is needed
  in a Node process. Key file from the Mac's Open panel (`asc`, `gpg`, `pgp`, `key`; over 1 MiB not read), kept in the
  login keychain (`key-store.ts`), on/off in `shell.json` as on Linux.
- **The passphrase window** (`platform/macos-passphrase.ts`, D2209): an NSAlert with secure fields through `osascript`
  in JavaScript for Automation, brought to the front like the Open panel. What was typed comes back as JSON on standard
  output and goes only to the desk; the arguments are only the window's words. JXA cannot check while the person types,
  so a new key's window comes back with the reason (fewer than 8 characters, not the same twice) until it may go on.
- **What crosses to the core**: the bridge builds each request from its checked fields only, and the core accepts a
  signing request only with exactly those fields (`core-protocol.ts`), so a page that sent a passphrase would not get
  it through.
- **Offered** on macOS only (`platform/page.ts` `canSign`, `platform/host.ts` `signing`); Windows has DPAPI in
  `key-store.ts` but no passphrase window yet.
- **Bundle:** openpgp.js goes into `ext/core.mjs` (797 KB, its LGPL notice kept); a bundle of `page.ts` for Node made and
  described a key.
- **Not run on a real Mac yet**: the tests fake `osascript` and `security`; the core test imports the GnuPG Ed25519
  fixture with real openpgp.js. The client README's "Not verified" lists what the first run must show.

## #914, tenth layer: the Windows desktop app offers signing

- **Where the key is (D2210, owner, 2026-12-11):** `%LOCALAPPDATA%\Claudia\signing-key.dpapi`, DPAPI for the current
  user (`windowsProtected` in `key-store.ts`, written `0600`, through a temporary file and a rename). Credential
  Manager was the obvious store but holds at most 2,560 bytes an entry; the RSA-3072 fixture is 2,706 bytes armored.
- **The passphrase window** (`platform/windows-passphrase.ts`): Windows Forms through PowerShell like the Open dialog,
  top-most, password fields, the words in the environment, the answer as JSON on UTF-8 stdout. The words and the rule
  are now shared with the Mac (`signing/passphrase-window.ts`).
- **Found while building:** the key store's PowerShell had no `windowsHide`, so a console window would have flashed up
  from the core at every load and save.
- **Not run on Windows yet**: PowerShell is faked. The client README's "Not verified" (Windows, 7) lists what the first
  run must show.

## What #913 leaves to the next tasks

- **#914**: where the shells keep the private key (the OS keychain: libsecret, the macOS keychain, Windows' credential
  store), the passphrase prompt, the account's public key on the server, the Preferences card.
- **#915**: the `sign` message in the shell contract and its rules (above), the signature record on the wire and in the
  journal, the step's signature after an undo or redo the server builds.
- **#916**: the badge, failed and missing signatures, a person's key that changed.
- **#917**: pairing.
