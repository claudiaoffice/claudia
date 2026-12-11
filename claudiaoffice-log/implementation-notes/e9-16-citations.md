# E9.16 Citations: slice 1

Decision D2186 (and D2185 for the entry ids citations hold); the bibliography itself is `e9-15-bibliography.md`.

## Where it lives

| Layer | What |
|---|---|
| `claudia_core/fields.py` | `CiteField` (kind `cite`): `entries` (ids, one or more, each once) and `mode` (`CITE_MODES`). `Field` is `RefField \| CiteField`; `SetField` says "Change a citation" for one. |
| `claudia_core/structure.py` | `TextStructure.shown()` reads references itself and every other field with the host's `field_resolver()`, made once per reading; a host without one shows them `broken`. |
| `claudia_composes/citations.py` | `CitationStyle` (a protocol: `id`, `title`, `resolver(bibliography)`), `AuthorYear`, `CITATION_STYLES`, `citation_style(id)`. |
| `claudia_composes/model.py` | `TextModel.citation_style` (state key `citation_style`, only when not the default) and `field_resolver()`. |
| `claudia_composes_io` | `.odt` and `.docx` write a citation as its words (`reference_item`, `reference_runs`); the files' own bibliography fields come with the reference list. |
| `claudia_server/composes.py` | `insert_citation` (`paragraph`, `offset`, `entries`, `mode`, `base`), a `Batch` labelled "Insert a citation"; the ai's method list does not have it. |
| `claudia_menus/manifest.py` | Insert ▸ Citation… in composes, `insert.citation`, Ctrl+Shift+Alt+K (D1617, shared with Style ▸ Clear in computes), a group of its own as the workbook has it. |
| web | `lib/references.ts` (`CiteField`, `CiteMode`, `Field`, `fieldTarget`), `lib/bibliography.ts` (`findEntries`), `TextSession.insertCitation`, `CitationPicker.vue` mounted by `TextWorkspace.vue`. The reference-only code (`referenceAt`, `referenceIn`, the reference menu, page references in print) skips citations. |

## Choices worth knowing

- **Resolution is pluggable per model, not per kind.** The core cannot know bibliographies, and a style needs the
  whole bibliography before it reads one citation (letters after the year). So the host makes one resolver for each
  reading; `shown()` already runs once per settle, so the cost is one pass over the entries.
- **Nothing a style writes is stored.** Renaming an entry, adding a second "Meadows 1999" or (later) changing the
  style changes every citation through the `fields` event, as a renumbered heading changes its references.
- **The picker searches on the client.** The session already holds the whole bibliography (`bibliography` event), so
  `findEntries` filters it as one types, without case or accents; the reference picker asks the server because the
  document's headings are not all in the page's state.

## Not in this slice

Choosing a style, several entries from the picker (Shift+Enter), page locators, a citation's own menu (Go to Entry,
Stands as), the list of works cited, "cited / not cited" in the bibliography panel, bibliography fields in `.odt` and
`.docx`, citations proposed by the ai.
