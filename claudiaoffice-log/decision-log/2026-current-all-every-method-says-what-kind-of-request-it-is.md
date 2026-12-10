---
id: D2026
title: "Every method says what kind of request it is, in one field of its description"
status: current
applies-to: all
date: 2026-12-10
round: "Architecture track of the bug eater: AR-22 (branch e11-12-method-effects)"
supersedes: []
superseded-by: []
---

# D2026 · Every method says what kind of request it is, in one field of its description

**Decided by the owner on 2026-12-10 for AR-22 ("one kind field per method").** The code follows in E11.12.

**Rule.** Every method of the protocol declares one **effect**: what running it does to the document. The server
describes it next to `write` (`/api/<app>/protocol`), the web client's types are generated with it, and every place
that today keeps its own list of names asks the effect instead. A method that declares none does not register.

| Effect | What the request does | Takes `base` (D1432) | Refused while the disk is busy (D2014) | Refused in the print preview (D1762) | A replay may ask it |
|---|---|---|---|---|---|
| `read` | shows something; changes nothing | no | no | no | no |
| `view` | a read that a view of the document is built from | no | no | no | yes |
| `command` | adds a command to the history | yes | yes | yes | no |
| `print` | adds a command that belongs to printing (page, print setup, language) | yes | yes | no | no |
| `history` | moves through the history or rewrites it: undo, redo, a restore or its proposal, a switch of branch, redaction | no | yes | yes | no |
| `shared` | changes what the others in the document see without a command: the chat, locks, checkpoints, the restore policy, the AI's consent | no | yes | no | no |
| `people` | changes who may use the document, or the document as a file: roles, the owner, the recovery key, the details, deleting it | no | yes | no | no |
| `private` | changes a person's own things only: her scrapbook and private notes (D2121), her glasses, her window's language, her what-ifs (D1308) until one is committed | no | no | no | no |

`write` keeps its one meaning: the method needs a role that may write (D1261). It no longer stands for "changes the
document"; that is the effect's to say.

**What goes.** In the web client `PRINT_CHANGES`, `HISTORY_MOVES` and the test `'base' in params`
(`base-session.ts`) and its own `VIEW_READS` (`replay.ts`), for the generated `EFFECTS`; on the server the hand-kept
`VIEW_READS` (`replay.py`), `NOT_TRIED` (`what_if.py`: a what-if tries a `command` or a `print` change and nothing
else) and `MethodTable.writes()` as the test of the disk-busy check, which reads the effect in the one door,
`Connection.run` (E11.11).

**Notes.** Found by the architecture review of 2026-12-02 (AR-22), a leftover of AR-04: four hand-kept lists stood for
one missing fact, and they had already drifted (`redact` was missing from `HISTORY_MOVES` until it was added by hand;
`add_user`, `change_role`, `remove_person`, `new_recovery_key`, `propose_owner`, `delete_document` and `set_details`
skip the disk-busy check today because none of them is `write=True`).

Rejected: separate flags next to `write` (`changes`, `history`, `print`, `replay`). They allow combinations that mean
nothing (a print change that is also a history move), and every new method has to set each one right; one field with
eight values cannot be half set.

The field is called `effect` and not `kind`, because a method table's `kind` already names a parameter type
(`MethodTable.kind`).

Behaviour that changes: a `people` request is refused while the disk is busy, as a command is; renewing the keys is a
turn of the journal queue (D1969) and waits behind the same records. A `private` request no longer waits: it
writes nothing to the journal. A what-if may try `set_role` (a colour role's colour, a command), which `NOT_TRIED`
refused as if it were a person's role. In the window, the print preview now refuses `withdraw_restore`, a move through the
history that `HISTORY_MOVES` had left out, and a replay asks `bibliography` and `tabs` for the past, views that the
window's own copy of `VIEW_READS` had left out. Which effect each of today's methods has is
listed by the test that holds every method to one, in E11.12.
