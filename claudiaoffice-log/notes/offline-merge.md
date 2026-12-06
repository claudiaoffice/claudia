# Offline merge — summary of the discussion and mock-ups

Discussion of 2026-11-16 between the owner and Claude, written up on 2026-12-06 on branch `offline-merge`. **Nothing
here is built or decided.** No decision numbers have been handed out for it (`decision-log/ranges.md`). The references
were checked against `main` at `bc22816`.

## 1. The question that started it: is the command log a CRDT?

No. The log is an append-only event log with **one server as the sequencer**:

* the hosting server gives every command its revision `(branch, seq)` (D45); clients and replicas replay accepted
  entries in exactly that order and never merge on their own;
* conflicts are **prevented**, not merged: cursor-zone locks (D11, D47) refuse an edit in someone else's zone;
* concurrency is **detected and refused**: a stale edit after a restore or line switch (D49), an undo that a colleague's
  later change would cross (D46);
* commands do not have to commute. The only reordering is `Command.shifted_by`, which moves an undo past later edits
  and gives up (`None`) when it cannot do so safely.

In textbook terms: event sourcing / state-machine replication with pessimistic concurrency control. Restore forks
(D48) branch the history, but lines are never merged back; one switches between them.

What follows: deterministic replay, simple per-author undo and redaction, no merge metadata inside the encryption.
What is given up: editing offline and merging later, peer-to-peer editing without a server, and live typing depends on
the round trip to the server.

## 2. The owner's follow-up: can two authors still merge, like Word does?

Yes. Word's compare-and-merge is not a CRDT either: it compares two states and shows the differences as tracked
changes to accept or reject. Claudia can do the same, and better, because both copies carry their history back to the
moment they split. Two ways, best combined:

1. **Replay the source's commands on the target** (like `git rebase`): move each command past the target's changes
   since the split with `shifted_by`; where it gives up, the two touched the same thing and a person decides. This keeps
   authorship, times and the individual steps.
2. **Compare states** (like Word): diff the source's final state against the common ancestor, per app (paragraphs and
   words, cells and names, objects by id). The fallback where replay is impossible, and the only way when there is no
   shared history.

It is closer to git than to Google Docs: occasional, deliberate merges with a person deciding conflicts.

## 3. The scenarios (the owner's)

* anna copies a document from a server to her own computer (localhost), works offline, and later merges back.
* anna downloads the document as a `.claudia` file and sends it to bob; bob edits and sends it back; anna merges it.

So: *a `.claudia` file from disk into a document on a server*, or *one server's document into another's* (usually
localhost and a remote one). **A merge is directional**: the open document is the target and changes, the source is only
read. **Where the source comes from does not matter**: the same steps follow for a file and for a server document.

## 4. The mock-ups

| File | Shows |
|---|---|
| `mockups/merge-01-source.svg` | File ▸ Merge Changes From… (Ctrl+Alt+M, all three apps); the dialog with a file or a server document as the source; the lineage check at once ("a copy of this document, split on 12 Nov at checkpoint X") with a first count of clean changes, review items and conflicts; insets for no shared history and a sealed file |
| `mockups/merge-02-review-composes.svg` | Review in composes: the source's changes as suggestions in bob's colour, a conflict card with both versions of a sentence, the dock listing the incoming line with a status per change, the merge bar with progress, Cancel and Finish |
| `mockups/merge-03-conflicts-computes.svg` | Conflicts in computes with a server document as the source: original, yours and bob's value with the totals each gives (hover previews it in the sheet), a deleted row anna had changed, bob's offline chat beside his change |
| `mockups/merge-04-after.svg` | After the merge: one merge entry with bob's line joining it, expandable to his changes and the decisions; Undo merge as one step; Show Who Wrote What; a second merge from the same copy brings only what is new |
| `mockups/merge-05-architecture.svg` | Where the parts go: client, server, kernel, app adapters, and the flow between them |

## 5. Proposals shown in the mock-ups

For the owner to accept, change or reject.

1. **One menu entry in all three apps**: File ▸ Merge Changes From…, Ctrl+Alt+M, next to Download, for owners and
   editors. Ctrl+Alt+M is free in all three apps in `claudia-menus.xlsx` today; the entry is not in the workbook yet.
2. **Same document = same uid.** A copy keeps the document's uid (D533). The split is the longest common prefix of the
   two logs; after it, the source's commands are known one by one.
3. **The client carries the source.** For a server document, the person's client opens it there with her own
   credentials and hands it to the target server. No server reads another document by itself (D72).
4. **Three kinds of incoming change.** *Clean*: touches nothing the target changed since the split; pre-accepted, can
   be rejected. *Review*: applies, but removes content or lands in a paragraph, cell or object the target also changed;
   waits for a yes. *Conflict*: `shifted_by` gives up; someone picks the original, yours, theirs, or writes a third
   version. Finish waits until review items and conflicts are decided.
5. **The review is a what-if** (D1308): private to the person merging, nothing locked, others keep editing; re-planned
   when the document moves on before Finish. Same look as an AI proposal in suggest mode (D263).
6. **Calculated cells never conflict.** Only inputs (values, formulas, structure) are merged; results are recomputed.
7. **Structure is never deleted silently.** A row, sheet, slide, object or paragraph the source deleted and the target
   changed after the split is always a conflict.
8. **Chat comes along**, tagged *offline*, at the time it was written. Checkpoints only when asked.
9. **Authorship and time stay.** The source's commands keep their authors and times; the decisions on conflicts are
   the merging person's and are recorded as hers.
10. **One merge entry, one undo step.** Finish writes a `core.Merge` entry naming its parent and the source line it took
    up to; the source's commands are kept as a side line with their original ids, like a restore's old future (D48).
11. **Merging again brings only what is new**, from the point the last merge reached. bob can merge the other way into
    his copy by the same rules.
12. **Placing a file that is already on the server** is refused today (D535, "This document is on this server already").
    That refusal is where *Merge changes from it…* should be offered. The merge reads the file as an upload and never
    places it.

## 6. Where it touches existing decisions

* **D1308 / D263**: an AI proposal and a what-if are "not a line", applied as one step or refused as outdated, and
  **never rebased**. The merge reuses the what-if as its preview but moves commands past others on purpose. That is a
  deliberate step beyond D1308, and a merge entry with a second parent is a new kind of log entry.
* **D45**: two copies both continue `main`, so `(main, 130)` can exist in both with different content. The incoming side
  line needs a fresh name (`merge-<random>`); its entries keep their original ids as a record.
* **D108, D110**: a merge with history needs the source's history. An owner's export or full download carries it. An
  editor's download holds only the editor's own key slot, so the target's owner may not open bob's file with her own
  password. Who can merge which copies needs an answer.
* **D533**: "a copy meant to be another document needs a new uid" (not built) is the way out of a lineage; such a copy
  can only be compared, not merged.
* **D46**: how per-author undo works for single merged changes after the merge.
* **Redaction (D720–D726)**: a source with redacted entries must still replay; what happens when the two copies redacted
  different things is open.

## 7. Open questions for the owner

1. May a viewer merge into her own copy, or never?
2. Clean changes pre-accepted (as in the mocks), or waiting for a yes like review items?
3. A source with new users (bob's copy invited carol): do they become users of the target?
4. Merge while others edit the target, or ask them first as a restore does (D51)?
5. creates in the first slice (object conflicts as ghosts on the slide, E10.6), or composes and computes first?

## 8. Not verified

* That `shifted_by` exists for every command that can be merged. Commands without it would count as conflicts
  whenever they meet anything.
* That copies made today (copy between places, D530ff; downloads) keep the whole log next to the uid. Comparing
  entries needs a stable form of an entry; there is no hash chain yet (D45).
* What a what-if costs when it replays many incoming commands on a large workbook.

## 9. Next steps in the work process

Grill the open questions, agree the mocks, then the architecture (the diagram is a first proposal), the Gherkin
scenarios for `specs/`, the menu row in `claudia-menus.xlsx`, a story ID in the backlog, and a decision-id range.
