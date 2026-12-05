# Implementation note: private notes (E16.8)

Written 2026-12-05, branch `e16-8-private-notes` (from `claude/binder-stories-clarify-2f99da` at `81abe3c1`, which
holds D1117–D1119). Decisions D1920–D1939 are this branch's; D1920 is used.

## Slice 1: what a scrapbook holds, in the kernel (task #760)

`claudia_core.scrapbook` (D1920) is the scrapbook as a value: `Scrapbook` holds `Note`s, the person's own `Folder`s and
the bytes of the images her notes show, by the sha256 of the bytes (as in the asset store). A `Note` has a text, an
optional image, at most one folder (`None`: the Inbox) and its `Pin`s (element id, optional quote, D1108). The Inbox
and Media are views (`inbox`, `media`), as are `in_folder`, `pinned_to` and `search`. Every change (`jot`,
`add_image`, `edit`, `remove`, `make_folder`, `rename_folder`, `remove_folder`, `file`, `pin`, `unpin`) returns a
new scrapbook or raises `ScrapbookRefusal` (a `Refusal`, so the server can say it in the person's language).

The kernel makes no ids and reads no clock: the caller passes the note's id and the time.

**The kept form** is the list of blocks `read_private` and `write_private` take (D1265, D1283): block 1 is one JSON
record (`format: "claudia-scrapbook"`, `version: 1`, notes, folders, the image ids in order), then one block per image,
its bytes as they are. `from_payloads` checks every image against its id and reads the record through the same
operations a person uses, so a record that breaks a rule (a folder that is not there, a name twice, too many pins) is
refused as `UnreadableScrapbook` and never half read. A newer version is refused, not rewritten. Empty private notes
(no blocks, which is what every new person has) are an empty scrapbook.

`tests/test_scrapbook_in_the_document_file.py` writes a scrapbook into a real document file and reads it back after a
fresh login, and shows that another person's key does not open it.

## Slice 2: the server path (task #761)

D1921. Until now the server dropped the key to a person's private notes at every login (`SealedDocuments.verify`
kept only the document's keys). Now each login path (`verify`, the first owner's `_start`, `recover`) goes through
`_admitted`, which keeps the document's keys as before and, unless she is a viewer, the key to her private notes
under her name for `key_ttl` seconds. `HostedDocument.connect` gives it to the new window (`take_private`, once); the
window holds it (`Connection.private`) and drops it in `close`. `Context.private` hands it to a method. After a
recovery the recovery slot holds no private key, so `recover` unlocks her own new slot once more to get the key to
her new, empty private notes.

`scrapbook_methods.add_scrapbook_methods` registers the twelve methods in composes, computes and creates (and in the
tests' list app). They check, in this order: the store keeps private notes (`private_notes.PrivateNotesStore`, else
`unavailable`), the asker is an owner or editor and not the ai (else `forbidden`), her window holds a key (else
`forbidden`, "log in again"). The work runs in a thread (`Later` around `asyncio.to_thread`): reading private notes
reads the document file, and writing rewrites it. `SealedDocuments.change_scrapbook` makes one person's changes one
after the other (a lock per private-notes id), so two of her windows lose nothing. The server makes the ids
(`secrets.token_hex`) and the time (`utc_now`). A what-if copy is dispatched with `private=None`, so a preview never
reaches private notes.

## Slice 3: what the dialogs say (task #762)

The scenarios `specs/document-file/private-notes-dialogs.feature` were reviewed and approved by the owner (D1922; a
viewer's leave dialog says nothing about private notes). `scrapbook_export` (`scrapbook_page.py`) makes the page of a
person's own notes in her window's language: an image is shown inline as a `data:` URL of the type `decode_image`
finds; all text is escaped. It is not recorded in the audit chain. The web app's leave dialog
(`LeaveDocumentDialog.vue`) shows the box and "Export my private notes…" to owners and editors, and the open
dialog's "I forgot my password" form says what the recovery key cannot give back (`OpenDialog.vue`).

The steps (`tests/e2e/specs/test_private_notes_dialogs.py`) jot a note and read a scrapbook through a WebSocket the
person's page opens with her name and password, because the scrapbook has no panel yet (E16.7). Three scenarios are
checked by unit tests: the recovery, the password change, and that exporting the document leaves private notes out.

## Slice 4: sharing a note as a copy (task #763)

The owner chose where a shared note goes: into the text at the cursor, as an ordinary edit (D1923). The kernel keeps
the time of the last share with the note (`Note.shared`, `Scrapbook.mark_shared`; a record kept without it reads as
never shared), and `scrapbook_mark_shared` sets it. The copy itself is made by the window with the requests it
already has for pasting text and inserting a picture, so it is in the history, redactable and attributed with no new
code on the server; the button that starts it belongs to the scrapbook panel (E16.7), which is not built yet. There
are no browser scenarios for this slice until the panel exists.

## Slice 5: the AI and private notes (task #764)

D1114 has two halves. The first is in place since slice 2 and now has a test of its own: the ai never holds a key to
anyone's private notes (its connection takes none, D1921), and every scrapbook method refuses it three times over (its
requests carry no store, no key, and an ai account). A test lets an engine, asked by Ann in a sealed document, try
to read, export and write her scrapbook: each is refused, her note stays as it was, and its text is in no chat
message. That holds for "acting for" a person too (D261): her role is lent to the ai, never her key. The second half,
asking the ai about one of her notes with its answer kept in her private notes, needs "@ai" on a note, which D1117
keeps out of the first panel; no story holds it yet.

## Threat note (coding standards §7)

**Slice 5.** Nothing new reaches the ai. Were "@ai" on a note built carelessly, the note's text would go to the
model, and to a remote provider if the owners allowed one (E7.11); that is for the story that builds it to settle.

**Slice 4.** The mark is a field of the note inside her private notes, so it is as private as the note. The copy
goes through the ordinary edit requests, which carry only the text and the picture; nothing names the note, and the
server does not link the edit to the mark.

**Slice 2.** The key to a person's private notes is now in the server's memory: in the pending place for at most
`key_ttl` seconds after her login, then in each of her open windows. It is never written, logged or kept per
document, a viewer's and the ai's are never kept, and a window's copy goes when the window closes. Whoever can read
the server process's memory while she is connected can read her notes; that was already true of the document's own
keys (D101), and D1265 accepts it ("the server holds the domain's key only while that person is connected"). The
methods answer only the window that asked, so no event carries a note to anyone else, and the test that is marked
"must not break" for E16.8 checks exactly that, and that her text is nowhere readable on disk.

**Slice 1.** Nothing in the container changes: the scrapbook is a payload of the existing private domain, sealed with the
person's own key (D1265). What a reader of the file learns is unchanged from D1283: the size of each person's chain,
which now grows with her notes and images. The record is parsed as untrusted input: its JSON is checked field by
field, images are matched against their sha256, and the limits of D1920 hold on reading as on writing.

## Assumptions

- The words "note" and "pin" (glossary, D1920) were confirmed by the owner; they replace "item" and "place",
  which the glossary already uses for other things.
- In German the scrapbook is the **Sammelmappe** (owner, 2026-12-05); a note is a *Notiz*, a pin a *Pin*, a folder a
  *Ordner*.
- An image is kept as the bytes `decode_image` returns (an SVG sanitised), so a picture is checked once, when it comes in.

## Not run

The browser journeys (`tests/e2e`) of slice 3 were not run before the owner allowed it (they open browser windows).
`web/tests/print-assets.test.ts` fails in this worktree only: the main checkout's `layout/node_modules`, linked
here, has no `harfbuzz.wasm`.
