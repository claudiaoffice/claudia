# E9.15 The bibliography of a composes text: slice 1

Decisions D2181–D2184; design note `notes/bibliography-design-2026-11-14.md`, mock-ups `notes/mockups/bib-*.svg`.

## Where it lives

| Layer | What |
|---|---|
| `claudia_composes/bibtex.py` | `read_entry`, `BibEntry`: Claudia's own reader of one entry (D2182). A `_Reader` cursor reads and refuses (each refusal a `Refusal` with a literal template and the line, so the server says it in the person's language); decoding for display is separate (`decode`, `_latex_to_text`), and so are the family names (`_split_top` masks what is inside braces, then splits). |
| `claudia_composes/bibliography.py` | `Bibliography`, the book on `TextModel.bibliography`, written into the state only when it has entries (no state schema change); `BibliographyChanged`, the event `bibliography` with every entry. |
| `claudia_composes/commands.py` | `AddBibliographyEntry(text, at)` and its inverse `RemoveBibliographyEntry(key)` (D2183); a taken key in any case is a `Refusal` (D2184). The default redaction (a tombstone) keeps no text. |
| `claudia_server/composes.py` | `bibliography` (declared answer `BibliographyView`) and `add_bibliography_entry` (owners and editors, not the ai). The event is content (`audience.EVENT_RULES`), declared in `protocol.EVENT_DATA`, answered for past revisions (`replay`). |
| `claudia_menus/manifest.py` | Tools ▸ Bibliography… in composes, `tools.bibliography`, Ctrl+Shift+Alt+O (D1617), anyone. |
| web | `lib/bibliography.ts` (the entry type from the generated protocol; `entryLine`, "Victor, Geels & Sharpe · 2019"), `TextSession.addBibliographyEntry` (gives back the refusal's sentence instead of a notice), `BibliographyPanel.vue`, `AddBibliographyEntryDialog.vue`, mounted by `TextWorkspace.vue`. |

## Choices worth knowing

- **The text is the entry.** The book keeps each entry read once (`BibEntry`), and nothing derived is ever stored or
  written back (D2183). The decoded summary is worked out again for every event, which is cheap for the few entries a
  text has; when a `.bib` import brings thousands, cache the summaries and send what changed rather than the whole list.
- **The dialog is the workspace's, not the panel's.** A `Modal` inside the panel would bubble its Esc into the panel's
  own key handler and close both; `TextWorkspace` opens it (`dialog === 'bibliography-add'`) and gives the keyboard
  back to the panel when it closes.
- **`Told` may answer `false`** (`base-session.ts`): a change whose failure the caller says in its own words, here a
  refusal shown under the field, without a second notice.
- The panel is not in the stack of `floating-panels.ts` (Search & replace and the scrapbook open in the same place);
  it opens on the right, the outline on the left.

## Not in this slice

Sources (`.bib` files, Zotero), link states and updates, citations and the reference list (E9.16), removing or
editing an entry, search, sort and "cited / not cited", import and export of `.bib`, ODT and docx. The Gherkin
scenarios come later (the owner, 2026-12-07).
