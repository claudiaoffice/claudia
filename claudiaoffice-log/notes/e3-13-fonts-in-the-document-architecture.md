# Fonts inside the document: where the pieces go (E3.13 slices g–k) — proposal, 2026-11-30

Story: [[e3.13-font-management-ui|E3.13]], slices g–k · screens: `mockups/fonts-3-fonts-in-this-document.svg`,
`fonts-9-add-font.svg`, `fonts-10-replace-and-notice.svg` · diagram: `mockups/e3-13-architecture-slices-g-k.svg`
(iris: new, teal: changed, grey: kept). **Nothing is built.** The owner agrees to this or changes it before the
Gherkin scenarios and the code.

## 1. What the owner decided that shapes the code

Server first; fonts the document keeps live outside the history, so they can really be removed; pins are automatic
inside the command that first asks for a family; compression only on download and export; administrators are never
recognised on a page (D151); fonts reach a document's people through the document's own connection; the editors wait one
second for the fonts. The full list is in the story.

## 2. What I checked in the code (main at `c5e4cb5`)

- **A document asks for fonts through its styles only.** `StyleBook.font_families()` reads the first family of each
  style's *own* `font-family` (a style stores only what differs from its base), so a style that only inherits a font is
  not in the list. `Model.requirements()` in the three apps turns it into `FontRequirement(family)`: a name, no hash.
- **The server already says what is missing.** `font_report` (E1.9, D1306) answers `{checked, missing}` from
  `Catalogue.resolve`; the web app draws it as `FontReportBanner.vue`. Nothing shows a font that is *not* missing.
- **Assets are not the place for font files.** An asset enters through `DefineAsset`, whose `data` (an image's bytes)
  is part of the command, so it sits in the sealed history blocks and in the snapshot for good; the redaction notes say
  redaction does not rewrite packed blocks. A font stored like that could never be removed.
- **The file has parts with their own keys** (`Part.CONTENT`, `HISTORY`, `CHAT`; `slots.py`) and entries such as
  `content/snapshot.bin`; reader limits are in `file.py` (`MAX_ENTRIES`, `MAX_ENTRY_BYTES`, `MAX_TOTAL_BYTES`,
  `MAX_RATIO`). A viewer holds the content key and not the history key.
- **Fonts for clients come only from public routes** (`claudia_server.fonts`: `/api/fonts`, `/{sha256}`,
  `/{sha256}.woff2`), and only for fonts that may go anywhere or to the server's people with the access secret, which the
  web app cannot send yet (E5.22).
- **The editors draw with the computer's fonts.** `FontFace` is used by the print preview (`lib/print/paint.ts`) and
  the admin page only.
- **Menus have one definition** (`clients/contract/src/claudia_menus/manifest.py`) that generates
  `web/app/lib/menus.generated.ts`, the Neutralino `menu.*.json` and the GTK menus. `Ctrl+Shift+F` is unused there.
- **Administrator sign-in is a separate identity** (D151): a bearer token in `sessionStorage` (D153), checked by the
  server on every admin route.

## 3. Where each piece goes, and why

| Piece | Goes in | Why there |
|---|---|---|
| `FontPins` (family → files by hash and axes), the five `FontStatus` values, `KeepPolicy` (what may be kept, 8 MB and 24 MB) | `claudia-core` | A pin is part of the document's state, replayed from the history, so the kernel owns it; the limits and the rule are the same for all three apps, so they are written once. |
| `StyleBook.font_usage()` | `claudia-core/styles.py` | It resolves `based_on` the way the book already does; "Used by" and "Replace… changes the styles that set it" both read it, and a second copy of the walk in a client would drift. |
| Pinning inside the style commands | `claudia-core` (the commands that set a font, and the importers' style creation) | The owner's rule: one history line ("Quote now uses Source Serif 4"). A separate pin command would show two. |
| `ReplaceFont`, `UseThisVersion`, `KeepFonts` | `claudia-core` commands | Each is a step of its own that can be undone (Q10). |
| Font parts `content/fonts/<sha256>` | `claudia-document-file` | Sealed with the **content** key, so every role that can read the document can read its fonts, and the history stays free of bytes. Reader limits join the existing ones. |
| Compression on download and export | `claudia-document-file/export_file.py` | It already decides what a copy holds (history and chat only for owners); "fonts nobody asks for" is one more rule there. With history, fonts used by named checkpoints stay. |
| `embedding_rights(bytes)`, `Catalogue.with_kept(files)` | `claudia-fonts` | The catalogue already answers "may this font be used"; a document's kept fonts are an overlay for that document only (the server adds them to layout for this document alone). |
| Methods `fonts_in_document`, `font_file(sha256)`, `add_kept_font`, `replace_font`, `keep_fonts` | `claudia-server`, on the document's own connection, in each app's method table like `font_report` | No new public route: a This-server font never leaves through the public routes. `font_file` answers only for hashes the document pins, only to people inside the document. |
| Moving a font to the server | the existing `admin_fonts` check and add, called with the administrator's token | The licence record, the check step and the scope sentence already exist; the document's side only adds the pin and drops its kept copy. |
| Embedded fonts: ODF and docx | `claudia-odf-io`, `claudia-opc-io` | The packages that already know those containers; the importers of the three apps call them, as they call the font readers of CODE-43 and CODE-44. |
| Dialog, Add font, Replace…, notice, `lib/fonts-in-document.ts` | `web/app` | The statuses and the one sentence are computed in one TypeScript module (tested without a browser) from `fonts_in_document`'s rows; the dialog only draws them. |
| Loading fonts into the editors | `web/app/lib/document-fonts.ts` and `layout/` `FontSet` | `FontSet` already holds font bytes by hash for print; the editors register the same files with `FontFace`, so screen and print use one file. |
| `format.fonts`, Ctrl+Shift+F | the menu manifest, `claudia-menus.xlsx` | One entry reaches the web app and the three desktop clients; the shell contract is unchanged because it is a page action. |

## 4. Why not the other places

- **Fonts as assets** (like images): undo is exact, but the file can never shrink. Rejected by the owner's compression
  rule.
- **Fonts on the public routes with the access secret:** the web app cannot send it yet; and a This-server font would
  rest on a route anyone on the network can try.
- **Pins derived on the fly, never stored:** the status "Other version" needs to remember which file the document was
  written with; only a stored pin can say that.
- **The checkbox as a document flag:** it is a command, so the history shows who turned it on.

## 5. Risks and what the build must show

- **A font dropped by a download leaves history that used it:** that moment shows in a stand-in; named checkpoints keep
  theirs. A scenario covers it.
- **The server's copy never shrinks by itself** (owner's rule). The patch notes say so.
- **A This-server font pinned in a document that moves:** Missing on the other server; the dialog says the document
  relies on the first server's copy.
- **Loading cost:** each family is loaded once per session; the one-second wait must not block typing in documents that
  use only shipped fonts.
- **Seams that are tested:** statuses and the sentence in `lib/fonts-in-document.ts`; pins and policy in the kernel;
  parts and limits in the file package; the methods through the document connection that the web app really uses (not
  through a route no client calls).

## 6. Build order

g (kernel, file, server methods) → h (editors) → i (dialog, notice, menu) → j (import/export) → k (Add font…, Add to
server…). Slice d follows. Each slice starts with its failing scenarios from `specs/fonts/`.
