# Changelog of claudia-fonts

Newest first. The format follows [Keep a Changelog](https://keepachangelog.com/); versions follow the versioning
policy (`docs/versioning.md`). While the major version is 0, a minor version may break the API.

## [Unreleased]

### Added
- `clear_unfinished(root)` (CODE-154): deletes the hidden folders an add left when its server stopped halfway; the
  server calls it for the folder it adds to when it starts.
- `claudia_fonts.sources` and the list of font sources that ships with the package (`sources.lock.json`: Google Fonts
  at one `google/fonts` commit; D1807): `FontSources` (`shipped`, `from_data`, `find`, `sources`), `FontSource`,
  `SourceFamily`, `SourceFile`, and `get_family(family, download, max_bytes=, on_progress=)`, which gets a family's
  files and checks them the way its source provides them (git tree: size and git blob hash; release archive: the
  archive's SHA-256, named members only), or raises `GetRefused` (`unreachable`, `not-expected`, `too-large`).
- The starter set has Selawik, the same-widths stand-in for Segoe UI, taken out of its release archive: a lock entry
  may name a file inside a release archive (`archive`, `archive_sha256`, `member`); `LockedCollection.archives`.
- `to_woff2(data)`, and `WebFontCache(directory, compress=to_woff2)`: how a WOFF2 file is made can be given (CODE-106).
- `python -m claudia_fonts`'s `main(argv, download=)`: the download function, as `fetch` takes it.
- `comes_with_windows(family, data)` and `claudia_fonts.windows`: a font Windows or Office supplies, which a document
  may keep and no server may take (D1806, CODE-148); `check_files` leaves it out with the code `comes-with-windows`
  (`COMES_WITH_WINDOWS`). `claudia_fonts.testing.make_font` takes `vendor`, `copyright` and `trademark`.
- `CollectionRecord.got`, written as `"got": true` only when true: a collection got on request from a font source
  (D1804). `add_collection` takes `source`, `version` and `got` (keyword-only, optional). The record keeps format 1.
- `WebFontCache.forget(sha256)`: deletes the WOFF2 copy of a font file, if there is one (D1805).
- `add_collection(..., licence_file=(name, bytes))`: a got collection keeps its licence file beside its fonts (D1804).
- `windows_family(family)`: whether a family is, by its name, one Windows or Office supplies (D1806).
- `linked_families(name)`: the family names a style's font name may mean ("Open Sans Light", then "Open Sans").
- `MAX_FAMILY_BYTES` and `MAX_FILE_BYTES` (64 MB a Get, 16 MB a download, D1803; the starter set's fetch uses the same
  cap), `get_family(..., max_file_bytes=)`, `SourceFamily.largest_download` and `SourceFamily.fits(...)`; a family with
  a download over 16 MB is refused `too-large` before anything is downloaded. `Download`, the type of a download.

### Changed
- The starter set is at `google/fonts@38f49ace70ad`, the commit of the list of font sources (the files are the same).
- `DEFAULT_SUBSTITUTIONS` (`claudia_core.stand_ins.SAME_WIDTHS`) has Segoe UI → Selawik.
- `collection_folders` skips a hidden folder: an add that never finished (D1802).
- `GetRefused`'s codes are its attributes (`GetRefused.UNREACHABLE`, `NOT_EXPECTED`, `TOO_LARGE`); the module-level
  constants are gone. A git tree's file without its hash is refused when the list is read. Each delivery kind says
  where a family's files lie (`folder_of`) and whether each file is checked on its own (`checks_each_file`).

## [0.4.0] - 2026-11-16

Adding fonts through the server settings, and who may receive them (E3.13 f, D1041).

### Added
- `claudia_fonts.adding`: `check_files` (what each font of an upload, a zip opened into its fonts, would become:
  added, replacing a font of the same family and style, or left out with a reason code), `add_collection`,
  `rename_collection`, `remove_collection` (only under the root of added collections), `AddRefused`, `FileCheck`.
- `CollectionRecord.may_go` (`MayGo`, `MAY_GO`: `anywhere` or `this-server`), `added_by`, `added` and `to_data`; the
  record keeps format 1 (two optional fields were added). `FontFile.to_data` says `may_go`.
- `Problem.code`, `detail`, `family`, `style`, `collection` and `not_usable`; `FontProblem.code`, `detail`, `family`,
  `style`: why a font is not used, as a code a page can put in its own words. `Catalogue.collections` and
  `Catalogue.stands_in_for`.
- `claudia_fonts.testing.make_font` takes `licence` (the name table's licence description).

### Changed
- `redistributable: false` means "the people using this server only" (D1041), not "never handed out":
  `WebFontCache.get` makes the WOFF2 file of such a font with `local=True`.

## [0.3.0] - 2026-11-16

Fonts that take exactly the room of the common office fonts, and the words for how close a stand-in is (E3.13).

### Added
- Arimo, Tinos, Cousine (the widths of Arial and Helvetica, Times New Roman, Courier New, and of Liberation Sans,
  Serif and Mono) and Gelasio (Georgia) join the starter set, pinned at the same google/fonts commit and shipped in
  `builtin/`. Tinos has no `OFL.txt` there; its licence is in each file's name table, which a test checks.
- `DEFAULT_GENERICS`: the font of each CSS generic family and the fallback (Fraunces, Inter, JetBrains Mono, Inter).
- `CLOSENESS` and `Closeness` (`same`, `same-widths`, `other`), and `Resolution.closeness`.
- The starter set ships with the package (D500): `claudia_fonts/builtin/` holds the pinned files of
  `starter.lock.json`, `builtin_folder()` names it. A test checks the files against the lock.

### Changed
- `substitutions.json` is gone: the table, with the generic families, is `claudia_core.stand_ins`, and
  `DEFAULT_SUBSTITUTIONS` and `DEFAULT_GENERICS` are its `SAME_WIDTHS` and `GENERIC_FONTS` (claudia-core is now a
  dependency). `DEFAULT_SUBSTITUTIONS` now names
  Arimo, Tinos, Cousine and Gelasio (before: Liberation Sans, Serif and Mono, which no server had unless an operator
  added them), and Liberation Sans, Serif and Mono get the same stand-ins. The layout library's copy is generated
  from it (`scripts/generate_font_stand_ins.py`).
- `LockedFile` is `claudia_file_writer.PinnedFile` and `FetchError` is `claudia_file_writer.FetchError` (CODE-34,
  D701): the fetch of the starter set and that of the hyphenation patterns were the same code twice. `LockedFile`
  gains `from_lock` and `is_at`; a lock's file name may no longer hold a colon or other characters a font file name
  does not need, and its SHA-256 is checked to be one.
- `WebFontCache.get` writes a WOFF2 file once (`claudia_file_writer.write_once`): two requests making the same file at
  once, or one making it while another sends it on Windows, no longer fail.
- The same font file found twice (the shipped set and a fetched copy) is not reported as "replaced".

### Fixed
- Fetched font files are 0644, not `mkstemp`'s 0600, so a server running as another user than the one that fetched
  them (the Docker image) can read them.

## [0.2.0] - 2026-11-12

The starter set and what clients need to lay out with a font (D905).

### Added
- `fetch`, `read_lock`, `LockedCollection`, `LockedFile`, `FetchError`: the starter set of open fonts (Inter,
  Fraunces, JetBrains Mono, Carlito, Caladea), pinned in `starter.lock.json` at a fixed commit of google/fonts and
  checked by SHA-256, fetched into one folder per collection with its `collection.json`;
  `python -m claudia_fonts fetch DIR`. The only part of the package that uses the network.
- `collection_folders`: the collections in a folder (itself, or its subfolders).
- `Axis` and `FontFile.axes`, `FontFile.outlines`: a variable font's axes and whether its outlines are TrueType or
  CFF; both are part of `FontFile.to_data()`, which clients lay out with.
- `testing.make_font(axes=...)`: a test font with an `fvar` table.

## [0.1.0] - 2026-11-03

First version (E3.3, first slice): the library of the font catalogue, outside the kernel (D26, D88).

### Added
- `Collection`, `CollectionRecord`, `COLLECTION_FILE`, `RecordError`: a folder of fonts with a `collection.json` that
  names its licence and says whether the fonts may be served to browsers.
- `read_font`, `FontFile`, `FontProblem`: one font file, read with fontTools; a file that is not a font, has no family
  name or forbids embedding is refused with a reason.
- `Catalogue`, `Problem`, `Resolution`, `DEFAULT_SUBSTITUTIONS`: all fonts of several collections, by family; the
  digest of what is in it; metric-compatible substitution (Arial to Liberation Sans and so on).
- `WebFontCache`, `NotServable`, `font_face_css`: WOFF2 for browsers, made from the same bytes the typesetting engine
  uses, only for fonts whose licence allows it; `@font-face` rules per family.
- `write_fontconfig`, `JobFonts`: a `fonts.conf` that shows an engine exactly the fonts of the catalogue.
