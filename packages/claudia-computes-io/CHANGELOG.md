# Changelog of claudia-computes-io

Newest first. The format follows [Keep a Changelog](https://keepachangelog.com/); versions follow the versioning
policy (`docs/versioning.md`). While the major version is 0, a minor version may break the API.

## [Unreleased]

### Added
- How each sheet is printed (D1004) in xlsx and ods (CODE-176): a new file says each sheet's orientation, scale
  (a percentage, or fit to one page across and, for fit to page, one down), page order, repeated rows and columns, and
  whether gridlines and headings are printed (xlsx: `pageSetup`, `fitToPage`, `printOptions`, `_xlnm.Print_Titles`;
  ods: a page style per sheet and `table:table-header-rows` / `-columns`), and an import reads them back
  (`xlsx_print`, `ods_print`). A file that says nothing beyond the format's defaults comes in as a sheet nobody set up.
  What a file cannot give back (purpose tints, the sheet name in the footer, objects left out, empty pages kept, and
  100 % with nothing else set) is reported as `not-written` `sheet_print`; so is any change to a sheet's setup in a
  kept file, which keeps the setup it had.
- Pie, histogram, box and heatmap charts in xlsx and ods (E6.33 #607, D1941, D1942): a pie or donut chart of its own in
  both; Excel's histogram and box and whisker chart (`xlsx_chartex`, a `chartEx` part held as alternate content with
  the window's picture as the fallback); a histogram in ods as a bar chart of its bins over a table of its own; a
  heatmap, and a box in ods, as the picture the window drew (`workbook_to_xlsx` / `workbook_to_ods`'
  `chart_pictures`). `chart_losses` takes the format: `picture`, `unseen`, `bins` and `shown-as` are new details.
- Series colours from name cells in xlsx and ods (E6.33 slice C, D1926, D1928): the colours as drawn, with the hatch,
  dash or shape of a repeated colour (`a:pattFill`, `a:prstDash`, `c:symbol`; `draw:hatch`, `draw:stroke-dash`,
  `chart:symbol-name`) and the dark outline of a colour hard to see (`a:ln`, an `a:glow` under a line;
  `svg:stroke-color`, a `loext:glow` under a line). Read back, the colours come from the cells again.
- Line, area and scatter charts in xlsx and ods (E6.33 slice B, D1921): `c:lineChart`, `c:areaChart` (stacked or not),
  `c:scatterChart`, `chart:class` line, area and scatter, written and read back with their options; empty cells leave
  a gap; names at the ends of lines are labels of the last values; a line or an area along dates has a time axis in the
  number format of the cells. A chart of these kinds that claudia does not draw (smoothed, 3D, stacked to 100 percent)
  stays in the file as it is.

### Changed
- Charts with channels (E6.33 slice A, D1877): a chart that leaves a column out between others names the cells of each
  series; one that is split, or whose chosen columns do not lie together, is not written (`chart`, `cells`); an automatic
  axis title is written as its words (`chart`, `titles`).

### Added
- `XLSX` and `ODS`, the workbook's formats as `claudia_office_io.OfficeFormat`s (`XlsxFormat`, `OdsFormat`; E3.17,
  D1820).

### Fixed
- `XLSX.read` and `ODS.read` read the file once for the model and its losses (PERF-18, D2021); the losses no longer
  build the sheets, looks and objects again, nor a second model for pivot tables.
- A chart's fifth and later series no longer repeat the colours of the first four; from the ninth on they have a pattern
  (E6.33, D1864).
- CODE-66: a picture added to an imported xlsx or ods, or one of its pictures moved, resized, turned, renamed,
  described or removed, is written into the kept file by `apply_edits_to_xlsx` / `apply_edits_to_ods`, and no longer
  reported as `object` by `xlsx_unwritten_changes` / `ods_unwritten_changes`. The patch reports what a fresh export
  reports of such a picture (`rendering-pending`, `svg-fallback`, and in ods `decorative`).
- CODE-70: a pivot defined in an imported xlsx or ods is written into the kept file by `apply_edits_to_xlsx` /
  `apply_edits_to_ods` as a new file has it, and no longer reported as `pivot-table` by the unwritten changes; one a
  file can hold as its values only is said with why (`room`, `source`, `empty`). A pivot of the file that was changed
  or removed is still reported, not written.
- CODE-67: the pictures of an xlsx or ods file are read in as image objects, on sheets and slides (D1478), and no
  longer reported as `picture`.

### Removed
- `slide_plan` (D1477): a slide is no longer a copy of the workbook turned into a sheet, and writing one is not reported
  (the loss `slide` is gone).
- The chart tab (E6.31 step 3, D1475): `xlsx_charts.written_charts(model)` gives the charts of the sheets only, the ods
  writer and the patches write and keep no chart sheet, and the loss `chart`/`tab` is gone.

### Changed
- The import losses say `turn` for a turned chart, read upright; a kept file keeps the turn until the chart is moved
  or resized, which the patch says (D1723). A turn alone keeps an ods picture's place in its cell (D1724).
- A slide's text boxes and shapes are written to xlsx (`xdr:sp`, words formatted directly) and ods (frames and shapes,
  words in a named paragraph style) in the look of their styles, and read back with the styles the mark keeps for them
  (E6.31 step 5c, D1479); a box restyled elsewhere has the plain style and the import says `look`. A box on a sheet is
  still `object`. New export losses: `authorship`, and in ods `decorative` for a box.
- A file written from a workbook with slides says which tabs are slides and at what size, in the custom property
  "Claudia slides" (E6.31 step 5b, D1478); read back, such a tab is a slide while it has kept its name and has no cells,
  else a sheet. Charts and pictures are written and read with their names.
- A slide is a tab of its own in xlsx and ods, its objects where they are on it (E6.31 step 5, D1477): one unit of the
  slide is one pixel of the tab by default; `workbook_to_xlsx` and `workbook_to_ods` take `slide_size`
  (`SlideSize(px_per_unit)`). An object is pinned to the cell its corner is in and how far into it (xlsx
  `colOff`/`rowOff`), or placed from the corner of the tab (ods). The tabs, charts and pictures of both formats come from
  one plan (`_placed`, `_charts`, `_pictures`); the chart code both formats had twice is written once
  (`definition_of`, `chart_change`, `hold_charts`, `FileChart`).
- A chart is an object of the kind `chart` (D1476) in what is written and read back.

### Added
- A workbook's slides in xlsx and ods (E6.31 step 2, D1473, `slide_plan`): each is written as a sheet without cells in
  its place among the sheets, its objects scaled from 1600 × 900 to 720 × 432 (`slide_plan.SHEET_SIZE`) and hung at the
  nearest cell; the export losses say `slide` with its name. An edited import with a slide is not patched
  (`UnsupportedEdit`): it is written afresh.

## [0.12.0] - 2026-11-19

Pivot tables go to and from ods and xlsx (D625, D628).

### Added
- Pictures floating on a sheet (an image, a rendered container's picture) are written to xlsx and ods (D1233): pinned to
  their cell with their size, turn, name and description, stacked with the charts of the sheet. `workbook_to_xlsx`,
  `workbook_to_ods`, `xlsx_export_losses` and `ods_export_losses` take `rasterise` / `rasterised` (an SVG is drawn as a
  PNG when there is something to draw it with). New losses: `svg-fallback`, `rendering-pending`, `image-missing`, and
  for ods `decorative`. Pictures of a fresh export are no longer an `object` loss; in an edit of an imported file they
  still are (the patch of a kept file does not add them yet, CODE-66).

### Fixed
- Everything in a file that anybody may have written is read through `claudia_opc_io.parse_xml` (no entity is expanded, none fetched) and unpacked only after `claudia_opc_io.check_package` has judged its size (SEC-15); the xlsx export's reading of the original's workbook, relationships and content types now uses the xlsx reader's own hardened parser.
- A cell style whose font is a generic family is written into xlsx and ods as the font Claudia shows it with (`serif`
  as Fraunces, `system-ui` as Inter), not as a font called `serif` or `system-ui` (CODE-42;
  `claudia_core.stand_ins.file_font`).

### Changed
- A cell's font is imported as the file names it and its generic family only (`Arial, sans-serif`), without the
  metric twin that was written after it (`'Liberation Sans'`): the server's catalogue chooses the stand-in where the
  sheet is shown or printed (E3.13), so the workbook keeps one source for it. Exports are unchanged (they write the
  first family).
- `ods_import_losses` and `xlsx_import_losses` no longer count every pivot table as `pivot-table`: a pivot read as a live
  one is not a loss, and an unread one has its detail.
- A name the import made for the source of a pivot is not written to a kept file until it changes.

### Added
- `workbook_to_ods` and `workbook_to_xlsx` write the pivot tables of a model as pivot tables (`table:data-pilot-table`; an
  xlsx cache with its records and a `pivotTableDefinition` in the tabular layout, `refreshOnLoad`), with the cells they
  fill beside them as plain values. A pivot over a source with no header row is written as its values
  (`pivot-table:source`), one with no value field is not written (`empty`), and an xlsx pivot with filters and no free
  rows above it is written as values (`room`).
- `ods_to_workbook` and `xlsx_to_workbook` read a file's pivot table as a live pivot of the model when the engine makes
  the very cells the file shows (the words of the file are read off its cells); otherwise the cells stay cells. What
  the model has no word for is said by the loss `pivot-table` with a detail: `external-source`, `data-model`,
  `calculated-field`, `grouping`, `slicer`, `pivot-chart`, `show-as`, `aggregation`, `hidden-items`, `top-n`, `sort`,
  `manual-sort`, `source`, `fields`, `layout` or `different`.
- `apply_edits_to_ods` and `apply_edits_to_xlsx` keep the pivot parts of a file as they are and write the new numbers
  of a pivot whose source was edited (xlsx also asks the caches to be read again); `ods_unwritten_changes` and
  `xlsx_unwritten_changes` count a changed, new or deleted pivot as `pivot-table`.
- `claudia_computes_io.pivot_exchange` (`FilePivot`, `written_pivots`, `sheet_cells`, `adopt_pivots`), `ods_pivots` and
  `xlsx_pivots`: the shared rules and the two format adapters.

## [0.11.0] - 2026-11-17

Properties of an xlsx (D466).

### Added
- `workbook_to_xlsx(..., info=)`: the file's properties are the log's, not openpyxl's (IEW-02).

## [0.10.0] - 2026-11-15

Charts go to and from xlsx (D463).

### Added
- `workbook_to_xlsx` writes the bar charts floating on a sheet as charts of their own (`xl/charts/chartN.xml` in the
  drawing of the sheet, with the cells it reads and a cache of its numbers, its colours, titles, legend and gridlines),
  pinned to its cell; a chart tab becomes a sheet with the chart in it.
- `xlsx_to_workbook` reads the bar charts of a file that are the chart the model draws (an Excel or LibreOffice one too)
  as diagrams with a floating object; a frame pinned by two cells has the size the frame states, or else the size of
  the cells it reaches. Any other chart stays in the file and is reported as `chart`.
- `apply_edits_to_xlsx(..., losses=)` adds, removes, moves, resizes, describes and redraws charts in a kept file; a
  chart it did not draw is redrawn only when its definition changed (and says `chart` / `look`).
- `xlsx_export_losses` says `chart` / `tab`, `source`, `rotation` or `empty`; `xlsx_unwritten_changes` counts a chart
  as written.

### Fixed
- An xlsx written by Claudia was reported as having a protected workbook on import (`protection`): the empty element
  it carries protects nothing (IEW-15).
- Charts were missing from every xlsx download and no loss said so (IEW-16).

### Changed
- The planning of a chart (`plan_of`, `plan_from`, `spec_of`, …) lives in one module for ods and xlsx.

## [0.9.0] - 2026-11-15

Charts go to and from ods (D462).

### Added
- `workbook_to_ods` writes the bar charts floating on a sheet as charts of their own (an embedded `Object N` with the
  cells it reads, its colours, titles, legend and gridlines, and a copy of its numbers), pinned to the cell they are
  anchored to; a chart tab becomes a sheet with the chart in it.
- `ods_to_workbook` reads the bar charts of a file that are the chart the model draws (a LibreOffice chart too) as
  diagrams with a floating object; any other chart stays in the file and is reported as `chart`.
- `apply_edits_to_ods` adds, removes, moves, resizes, describes and redraws charts in a kept file; a chart it did not
  draw is redrawn only when its definition changed (and says `chart` / `look`).
- `ods_export_losses` says `chart` / `tab`, `source`, `rotation` or `empty`; `ods_unwritten_changes` counts a chart as
  written.

## [0.8.0] - 2026-11-15

Column widths and row heights go to and from ods and xlsx (D458).

### Added
- `workbook_to_ods` and `workbook_to_xlsx` write the widths of columns and the heights of rows that were set
  (`table-column` / `table-row` styles; `col` and `row` with `customWidth` / `customHeight`). A fresh xlsx also says the
  default size of a column and a row (`sheetFormatPr`), which is what the model shows.
- `ods_to_workbook` and `xlsx_to_workbook` read them: only sizes somebody set (not those a file leaves to the
  application, not a size equal to the default), for the first 256 columns and 10,000 rows.
- `apply_edits_to_ods` and `apply_edits_to_xlsx` patch a changed size into the kept file: the columns around it keep
  their width and look; a size that was given up is written as the default.

### Changed
- `ods_unwritten_changes`, `xlsx_unwritten_changes` and the export-loss lists no longer report `layout` for sizes. The
  one `layout` loss left is `beyond-excel-limits` (xlsx: a width over 255 characters or a height over 409.5 points,
  written at the limit).
- `ods_import_losses` no longer counts a sheet with sized rows or columns as `layout`.
- An xlsx column that has a look but no width of its own is written at the default width, not at openpyxl's 13
  characters.

## [0.7.0] - 2026-11-15

Named ranges and tables go to and from ods and xlsx (D457).

### Added
- `workbook_to_ods` and `workbook_to_xlsx` write the names of a workbook: a range as `table:named-range` / a defined
  name, a table as `table:database-range` / a table part (with its header cells as its columns), a name of one sheet
  inside that sheet. `ods_to_workbook` reads them, so a formula that uses a name stays a formula.
- `apply_edits_to_ods` and `apply_edits_to_xlsx` patch the names of a kept file: a name added, taken out or moved in
  Claudia is written into the file (a table is resized in its own part, and a header cell that was edited renames its
  column), and what the file names that the model cannot hold stays.
- `ods_unwritten_changes` and `xlsx_unwritten_changes` say what a file cannot hold of a name, as `name` with the detail
  `result` (a name a `SQL()` formula filled), `purpose` (a table's colours and how it grows), `table-scope` (a table of
  one sheet) or, for xlsx, `table-header` (a table whose header is not text, written as a plain range).
- `from_openformula` takes the names the model has read (`names`): a formula may use them.

### Changed
- `ods_import_losses` counts as `named-range` only the names the model cannot hold, and as `filter` only the database
  ranges that are no table.
- A formula that names a column of a table (`Sales[Amount]`) is written to ods as its value, with the loss
  `formula` / `reference` (OpenFormula has no columns of tables); it was `formula` / `syntax`.
- The ranges of names read from xlsx have no `$` marks, as those read from ods.

### Fixed
- A name of one sheet is the name of that sheet in an xlsx file that has a chart sheet before it (`localSheetId` counts
  all the sheets, not only the worksheets).

## [0.6.0] - 2026-11-14

What the converters do not write is said, for both formats (D450, D451).

### Added
- `ods_unwritten_changes` and `xlsx_unwritten_changes`: what changed in a workbook (against the baseline, or an empty
  workbook) that the converter does not write: `layout` (widths and heights), `name`, `chart` and `object`.

### Changed
- `xlsx_export_losses` also says `layout`, `name`, `chart` and `object`, as `ods_export_losses` did for the first,
  the second and third (the ods list now comes from the same comparison, and also says `name`).

## [0.5.0] - 2026-11-13

The look of cells to and from xlsx and ods (D378, D379).

### Added
- `xlsx_to_workbook` and `ods_to_workbook` bring the look of the cells as styles: the file's default look as Body text,
  its named styles by name, its direct formats as provisional styles named by what differs, and its number formats as
  the workbook's named formats; cells, rows and columns get style ranges (`cell_looks`, `xlsx_looks`, `ods_looks`,
  `odf_numbers`).
- `workbook_to_xlsx` and `workbook_to_ods` write the looks: Body text as Normal/Default, named styles as named cell
  styles, the rest as direct formats, number formats as number formats and number styles (`xlsx_write_looks`,
  `ods_write_looks`).
- `apply_edits_to_xlsx` and `apply_edits_to_ods` write a changed look: a cell, row or column whose styles changed, or
  whose style was changed, gets a new look of its own in the edited file (new `cellXfs` entries; `claudia-ce…`
  automatic styles), based on the file's named style of the same name; nothing the file had changes (D380).

### Changed
- **Breaking** for whoever reads the loss codes: `look` now has a detail, per thing a look has that no style holds
  (`rotation`, `pattern`, `center-across`, `shrink`, `number-format`, `too-many-ranges`...), counted per cell; a cell
  with only a look a style holds is no loss any more. `date` is gone for xlsx and counted for ods only where no date
  format shows the date. `xlsx_export_losses` and `ods_export_losses` count `look`: `too-many-cells`.

## [0.4.0] - 2026-11-13

xlsx files as Excel writes them today: read from their own XML, edited cell by cell (D370, D371).

### Added
- `xlsx_import_losses`: what `xlsx_to_workbook` does not show of a file, as codes with counts (`formula` with its
  reason -- `array`, `function`, `name`, `syntax` --, `date`, `error-value`, `look`, `merge`, `comment`, `chart`,
  `picture`, `conditional-format`, `validation`, `named-range`, `hidden-sheet`, `protection`...), like
  `ods_import_losses`.
- `XlsxError`: the bytes are not an xlsx file (not a zip, no workbook part).
- Defined names that are one range, and tables with a header row, come in as the model's names (D600), so the
  formulas that use them stay live.

### Changed
- `xlsx_to_workbook` reads the file with `lxml` instead of openpyxl. A formula the model cannot calculate as Excel
  does (an array or spilled formula, a function the model lacks, a name that did not come in, text it cannot read)
  comes in as the value Excel last showed, instead of failing the import (an array formula did) or calculating to
  something else. A shared formula is each cell's own formula; `_xlfn.` marks are taken off function names; an error
  Excel shows comes in as the formula that is that error (`=#N/A`), so formulas that use it get the error too; a
  date is its serial number (before, openpyxl's `datetime` became text).
- `apply_edits_to_xlsx` writes the edited cells into the original sheet's XML instead of letting openpyxl save the
  sheet, so a list that reads another sheet, an icon set, a spilled formula and a picture in a cell survive an edit
  on their sheet. An edited cell keeps its look; somebody else's comment is never removed; Excel's calculation chain
  is dropped when a formula changed, and the workbook asks to be calculated when opened. Changing a cell inside an
  array formula or a spilled range raises `UnsupportedEdit`. An unchanged model gives back the original bytes.
- Formulas written to xlsx (`workbook_to_xlsx` and edits) carry Excel's `_xlfn.` marks for the functions Excel added
  after 2007 (`IFS`, `XLOOKUP`, `NORM.INV`...): without them Excel showed `#NAME?`.

## [0.3.0] - 2026-11-13

Random numbers and alternatives in Excel and OpenDocument files (E6.22, D298, D299).

### Added
- `RANDOM("dist", …)` is written as the Excel formula that draws the same distribution (`NORMINV(RAND(),…)`,
  `LOGINV`, `BETAINV`, `GAMMAINV`, `CRITBINOM`, arithmetic on `RAND()` for uniform, exponential, weibull and pert, a
  `LOOKUP` for a discrete list), with the legacy names, which every Excel and LibreOffice version reads, and OpenFormula
  in ods. Those formulas are read back as `RANDOM`. A draw Excel has no single formula for (triangular, poisson, a
  discrete list that is not literal) is written as its value and reported as a loss (`formula`, `random`).
- Alternatives are written as the first alternative with a cell note (xlsx comment, ods annotation) that lists
  them; claudia restores them when it reads the file again and the cell still holds the first one. Reported as a loss
  (`alternatives`). `xlsx_export_losses` now reports both kinds, as `ods_export_losses` does.

## [0.2.0] - 2026-11-11

OpenDocument spreadsheets, with maximum preservation from the start (D401, D413).

### Added
- `workbook_to_ods`: a model as an ods file (every formula written as OpenFormula with its cached value; the title,
  creator and dates from a `DocumentInfo`, D411). `ods_export_losses`: what it cannot hold (formulas with no
  OpenFormula counterpart, charts, objects, layout).
- `ods_to_workbook`: the sheets, constants and formulas of an ods as a model, formulas translated to Excel text and
  recalculated by the model; repeated rows and cells are expanded, dates become serial numbers.
  `ods_import_losses` lists what the model does not show (look, merged cells, comments, charts, pictures, objects,
  validations, named ranges, filters, pivot tables, hidden rows, an untranslatable formula kept as its value...).
- `apply_edits_to_ods`: edit-and-reexport that patches the original bytes: only the cells whose content changed, and
  formula cells whose computed value changed, are rewritten (look, comment and merge of a cell stay); repeated runs
  are split, rows and columns are added where needed, sheets are added, removed and renamed; everything else, in
  `content.xml` and in every other part, is byte for byte the original's. Raises `UnsupportedEdit` for sheets in
  another order, an edited array-formula cell and a baseline that is not the file's. Reports `stale-reference` where
  removing or renaming a sheet leaves a reference in something the model does not hold (a chart, a named range).
- `to_openformula`, `from_openformula`, `Untranslatable`: the translation between Excel formula text and OpenFormula
  (checked against what LibreOffice itself writes for 110 formulas).

### Changed
- New dependency: `claudia-odf-io`.

## [0.1.0] - 2026-11-10

The first version under the versioning policy. Until now the package had a placeholder version (0.0.1), no
`__version__` and no API snapshot, so its surface could change without anyone noticing; from here on
`tests/api/claudia_computes_io.json` holds it to the rules of `docs/versioning.md`. This entry records the surface as
it stands, not a history of how it got there.

### Added
- `__version__`.
- `workbook_to_xlsx`, `xlsx_to_workbook`, and `apply_edits_to_xlsx` (D220), which raises `UnsupportedEdit` for what
  it cannot patch.
- `add_pivot_table`: a pivot table, written against openpyxl's own part layer (D147).
