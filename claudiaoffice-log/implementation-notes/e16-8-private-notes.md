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

## Threat note (coding standards §7)

Nothing in the container changes: the scrapbook is a payload of the existing private domain, sealed with the
person's own key (D1265). What a reader of the file learns is unchanged from D1283: the size of each person's chain,
which now grows with her notes and images. The record is parsed as untrusted input: its JSON is checked field by
field, images are matched against their sha256, and the limits of D1920 hold on reading as on writing.

## Assumptions

- The words "note" and "pin" (glossary, D1920) wait for the owner's confirmation; they replace "item" and "place",
  which the glossary already uses for other things.
- An image is kept as the bytes `decode_image` returns (an SVG sanitised), so a picture is checked once, when it comes in.

## Not run

The browser journeys (`tests/e2e`) were not run: this slice has no user interface.
