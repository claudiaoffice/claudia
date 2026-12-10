# Changelog of claudia-office-io

Newest first. The format follows [Keep a Changelog](https://keepachangelog.com/); versions follow the versioning
policy (`docs/versioning.md`). While the major version is 0, a minor version may break the API.

## [0.3.0] - 2026-12-10

### Changed
- **Breaking** for a format of its own: `FormatTemplate._read` gives the whole `Reading`, the fonts the file carries
  included, and `read` no longer calls `fonts_in` on the file, so a file is unpacked once on import (PERF-24).

## [0.2.0] - 2026-12-04

### Added
- `carried_over` and `UNKNOWN` (D2023, CODE-145, CODE-134): what a kept file said of each character of a paragraph's
  old words (its run, its paragraph), carried over to the new words word by word, so that a format's patch writes
  changed words with the look the file gave them.

## [0.1.0] - 2026-12-02

### Added
- The package (E3.17, D1820): what every office format shares. `OfficeFormat` (`read`, `write`, `fonts_in`), one
  format behind one interface; `FormatTemplate`, the rules every format follows written once (D1821): the kept
  original changed in place or a new file written, why not (`NOT_PATCHED`), the kept fonts carried, and one rule for
  what a file says it does not hold; `ExportJob`, `Kept`, `Exported`, `Reading`, everything of a write and a read as
  plain values a worker process can take (D1822).
- `Loss`, `LossLog`, `unwritten_changes`, `NOT_WRITTEN` and `DocumentInfo`, moved here from `claudia-odf-io`.
