# Implementation note: bug eater, batch 7

Written 2026-12-03, branch `batch-7` (from `main` at `cd8a1fcb`, which holds batch 6). The owner chose clusters A (security)
and B (caret and typing in composes), each item checked first and started with a failing test.

| Item | Still there? | Why it escaped | Change | Tests seen red |
|---|---|---|---|---|
| SEC-30 (rest) | yes; office imports already sanitise (`decode_image`), document files did not | missing test | `ImageAsset.from_data` sanitises an SVG, refuses data not of its format | `test_assets.py`: 8 of 10 (the other two guard that nothing else changes) |
| SEC-19 | yes, measured: 45 times the worksheet | missing test | `memory_cap.py` (D2017) | `test_server_import.py`: the file was taken; `test_server_memory_cap.py` is new with the code |
| UX-111 | yes | test used ASCII only | `paragraphs.ts`: letters, marks and digits of any script | `paragraphs.test.ts` |
| UX-109 | yes, three faults; also found: words typed after the down arrow out of a table's last box went into the box and were lost | missing test (steps waited) | `TextSession.addParagraphAfter`, `type`, `TextEditor.land` | 5 E2E scenarios, 2 unit tests |
| UX-108 | yes | spec gap | `InsertText.keep` (D2018) | 5 E2E scenarios (run without the fix: all red); server test. The other unit tests name the new field, so they could not run before it |
| UX-91 | yes; not what the tracker guessed | no scenario pressed Ctrl+Home in Firefox | In Firefox, Ctrl+Home put the caret in an empty text node before the first paragraph, so words typed next went to another paragraph, and Ctrl+Shift+Home selected nothing. `TextEditor.vue` takes the key, and reads a place between paragraphs | 5 Firefox scenarios in `caret.feature`, and the one of UX-91, whose `@firefox` tag is back |

## Assumptions (the owner may veto)

- The numbers of D2017, and lower package limits on macOS and Windows.
- D2018 in the middle of words: the object stays.
- Keys typed before a paragraph is made, and then a click elsewhere before it is: those words go where the click was (the
  queue's rule for every change; not changed).
- `<use>` inside an SVG read from a document file stays, because claudia's own typeset pictures are made of it.

## Kept right while fixing

- UX-109: an arrow key pressed while the caret waits for its paragraph acts once the caret is there (it raced the landing).
- "… stays where it is": compared to within a pixel. The object no longer moves, so Firefox's shaping of the written words
  (0.2 px) decided a rounded comparison.

## Found (logged as PERF-21, CODE-159, CODE-160)

| Size | What | How known |
|---|---|---|
| 2 | Importing a docx takes time that grows much faster than its length: 1 MiB of short paragraphs took 62 s, 3 MiB more than 110 s. One such file holds a worker for minutes | measured |
| 3 | An import's reader error that cannot be pickled (lxml's `XMLSyntaxError`) comes back as a `TypeError` in the log; the person reads "cannot be read" either way | measured |
| 3 | `test_names.py`, "Export offers a paragraph's description as a comment", compares a UTC date with a local one, so it fails between local midnight and midnight UTC | seen; passes after 01:00 CET |
