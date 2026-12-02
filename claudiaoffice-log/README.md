# claudiaoffice-log

The project's own memory, kept next to the code and opened as an Obsidian vault. Agents read it instead of the
claude.ai project context.

| Where | What |
|---|---|
| `Projects/claudia-office/` | The backlog: one file per epic and per story, for the dotpm ("project-manager") plugin |
| `decision-log/` | The decision log: one file per decision; its `README.md` has the rules, `ranges.md` the numbers |
| `bugtracker-open.md` | Open bugs and QA findings (UX-, SEC-, PERF-, PROC-, DOC-, CODE-, WEB- numbers): the *Open* table, how to add a bug, and the section of each open item |
| `bugtracker-fixed.md` | Fixed items: the *Fixed* table and the record of every round. Until 2026-11-25 both files were `bugtracker.md`, as older notes call it |
| `implementation-notes/` | What was built and why it looks the way it does, per feature |
| `notes/` | Design notes, spike results, mock-ups |
| `taiga/` | The sync with the Taiga project: `sync.py pull` brings Taiga's changes into the backlog and the tracker |

## The backlog

`Projects/claudia-office/claudia-office.md` is the project; `_tasks/` holds one file per epic (`type: "task"`,
`e10-claudia-creates.md`) and per story (`type: "subtask"`, `e10.8-images-and-figures.md`). Read only the files a
piece of work touches; the epic file lists its stories.

**Taiga is the master** (owner, 2026-12-02): the owner works in Taiga and almost never opens these files. The files are
a mirror for the tests and for agents, kept by `taiga/sync.sh`.

| In Taiga | Holds |
|---|---|
| **Description** | what and why, acceptance, open questions; about one screen. No dates, no "built", no history |
| **Tasks** | the slices, each a piece the owner could accept on its own |
| **Comments** | what was done and why, gaps found, questions |
| **Attachments** | the mocks (PNG), on the task they belong to, or on the story when no task fits |
| **Issues** | bugs, with the same rules for comments |

**How an agent works on a story** (the `taiga` MCP server, signed in as the user "Claude"; project 1816065):

1. *Start:* read the description, the tasks and all comments; set the story and its task to *In progress*. Name the
   branch after the story (`e3-13-fonts-on-import`), and the sync writes it into the story; add any other branch to the
   *Branches* line in Taiga's footer by hand.
2. *During:* comment only on what matters: a surprise, a changed plan, a question. For a question set the task to
   *Needs Info*, assign it to the owner and ask in a comment.
3. *End of a slice:* one comment of about ten lines (done, why this way, not done, commit), and the task to *Ready for
   test*. The owner closes it.
4. *Mocks:* a new or changed mock goes onto its task as a PNG in the same step, and the copy it replaces is removed; the
   task's description names it. The source stays in `notes/mockups/`.
5. The description is the owner's. Propose changes to it in a comment; change it when the owner agrees.

Decisions, specs and implementation notes stay in the repo; a comment sums them up in a line. History still in an old
story moves into a comment when the story is next worked on, not before. Without a connection to Taiga, give the owner
the comment's text in the answer; do not write it into the story's file.

**A story's file.** The front matter is dotpm's; the body is the description in Taiga, then `## Tasks in Taiga` (written
by a pull, never by hand), then `Parent: [[…]]`. A story the owner closes without a test that must not break (coding
standards §2) says so in its body, in a line of its own: `**Must not break:** none — <reason>` (an em dash, an en dash
or a plain hyphen; the reason is required; `tests/test_must_not_break.py` checks it).

| Front-matter field | Meaning |
|---|---|
| `title` | `"E10.8 Images and figures"` — always starts with the story's E-number |
| `status` | `todo`, `in-progress`, `blocked`, `review`, `done` or `cancelled` |
| `progress` | 0–100, an estimate from the code, not from hope |
| `parentId` | `"[[e10-claudia-creates\|E10 claudia creates]]"`, the epic |
| `customFields.y349wfjfmw2k7pty` | **use cases**: `ALL`, `PLATFORM`, `PM`, `FIN`, `SCI`, `DATA`, `EDU` |
| `customFields.p4t0cldrmw2k8l7j` | **decisions**: `"D67, D66"` — numbers only, never file names |
| `customFields.lejp26ewmw2k8c89` | **risks**, free text |
| `customFields.b7r4nchesw2k5h1e` | **branches** the story's work is on: `"font-server-ui, font-sources"`; kept after a merge |

The opaque keys are dotpm's ids for the project's custom fields (`claudia-office.md`, `customFields`).

**Adding or moving a story** means editing both sides: the story's `parentId` and the epic's `subtaskIds` and its
`## Subtasks` list; a new epic also goes into the project's `taskIds` and `## Tasks` list. Creating the story in
Obsidian does this by itself; an agent writing files has to do it by hand. `id` is 16 random lowercase letters and
digits, unique across the folder.

**Status follows the code.** A story is `done` when the tree shows it and the owner accepted it; the comment that closes
a slice names the commit. `tests/test_notes_claim_built_files.py` fails a paragraph that says "built" about a path that is not in the tree
(name a path that lives on another branch as `branch:path`).

## What the gate checks

* `tests/test_backlog.py` — every task file is a valid dotpm task; ids and E-numbers are unique; a story and its
  epic name each other; a story sits under the epic its number says; the project lists exactly the epics.
* `tests/test_decision_log.py` — the decision files follow their naming rule, no number is used twice, every number
  comes from a handed-out range, and every `D<n>` cited in the code, in a story's decisions field or in another
  decision exists.
* `tests/test_taiga_sync.py` — the sync loses nothing either side wrote and takes no formatting for a change.
