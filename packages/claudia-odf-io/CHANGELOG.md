# Changelog of claudia-odf-io

Newest first. The format follows [Keep a Changelog](https://keepachangelog.com/); versions follow the versioning
policy (`docs/versioning.md`). While the major version is 0, a minor version may break the API.

## [Unreleased]

### Removed
- `Loss`, `LossLog`, `unwritten_changes`, `NOT_WRITTEN` and `DocumentInfo`: they are `claudia_office_io`'s now,
  since every office format says them (E3.17, D1820). Import them from there.

### Added
- `OdfFonts`: the fonts of an OpenDocument format of `claudia_office_io.FormatTemplate`, the same for odt, ods
  and odp (E3.17).
- `claudia_odf_io.transform`: `own_box` and `OwnBox` (where a drawing is, as its file says it), `turned_in_place`,
  `Placing` and `place_on` (what a kept file writes for an object turned or resized but not moved) (D1724).
- `OUTLINES` (with LibreOffice's `ooxml-*` names), `outline_element`, `put_words`, `fill_and_line`, `hex_of` (CODE-84,
  D1480). `graphic_styles` keeps the first style of a name (an automatic one before a common one).
- `claudia_odf_io.boxes` (D1479, from composes): `BoxLook`, `look_of`, `is_written`, `authored`, `line_points`,
  `default_name`, and a box's OpenDocument elements: `box_element`, `graphic_properties`, `held_box` (with
  `plain_words`, the words style of a text box without a paragraph), `odf_properties`. `CM_PER_INCH`, `CM_PER_PIXEL`.
- `new_meta(info, properties)` writes text properties as `meta:user-defined`; `user_defined(meta_xml)` reads them
  (E6.31, D1478).
- `held_frame`, `graphic_styles` (from composes' odt reader) and `pixels`: a picture frame as the model holds it, shared
  by texts and spreadsheets (D1478).

## [0.11.0] - 2026-12-10

### Added
- `odf_fonts_in(parts)`: the fonts an OpenDocument package carries, from its parts, for a reader that has the package
  unpacked already, so an import does not unpack the file again for its fonts (PERF-24).

## [0.10.1] - 2026-11-17

### Fixed
- Everything in a file that anybody may have written is read through `claudia_opc_io.parse_xml` (no entity is expanded, none fetched) and unpacked only after `claudia_opc_io.check_package` has judged its size (SEC-15); the manifest is read with `parse_xml`.

## [0.10.0] - 2026-11-16

The levels of numbering schemes in OpenDocument (E9.22), shared by the text and the presentation app.

### Added
- `claudia_odf_io.lists`: `list_style` (a `text:list-style` drawing a list as its scheme does), `level_style` (one
  level of a list style or of the outline style), `read_levels` (what a list style's levels say as levels of a scheme),
  `LEVEL_NUMBER`, `LEVEL_BULLET`, `OUTLINE_LEVEL`.

## [0.9.0] - 2026-11-17

A fresh Office file says who made it (D466).

### Added
- `stamp_office_meta(data, info)`: the properties of a docx, xlsx or pptx from the `DocumentInfo` of the log.

### Changed
- `odf_date` is `claudia_opc_io.utc_second` with an `OdfError` for what is not a moment; the dates are the same.

## [0.8.0] - 2026-11-16

Shapes in paragraphs (D465).

### Added
- `shapes_of(paragraph)`: the drawn shapes (`draw:rect`, `draw:ellipse`, `draw:circle`, `draw:custom-shape`) hanging
  in a paragraph, as `draw:frames_of` finds the frames.

## [0.7.0] - 2026-11-16

### Added
- `font_faces` and `font_of`: the font faces a file declares, and the font a style's text properties name (by a font
  face or `fo:font-family`), for the odt and odp importers (E3.13).

## [0.6.0] - 2026-11-15

Turning objects (D1021): `rotation-ui` and `import-export-wiring` had both given `set_attributes` a `remove`.

### Changed
- **Breaking**: `XmlPart.set_attributes(element, values, *, remove=())` takes `remove` by keyword only. A name in it
  whose namespace the file does not declare is nothing to take off, as is one the tag lacks; it raised `OdfError`.

## [0.5.0] - 2026-11-15

Pictures in paragraphs, for the text and the slides alike (D464).

### Added
- `picture_of`, `name_of`, `description_of`, `description_element`: the picture a `draw:frame` holds (an image of the
  package the app decodes) and what the frame says of it (`svg:desc`, or else `svg:title`).
- `inches`, `transform_of`, `turned_box`, `angle_of`: lengths of the format and how a drawing object is turned
  (`draw:transform`), moved here from `claudia-creates-io`.
- `frames_of`, `offset_of`, `detach`: the frames that stand in a paragraph, how many characters stand before one, and
  taking one out while the text after it stays.

## [0.4.0] - 2026-11-15

Charts: embedded objects in a package (D462).

### Added
- `NS["chart"]`, the chart namespace.
- `new_package(..., extra=...)` takes folder entries too: a part whose data is `None` is listed in the manifest only
  (an embedded object's folder, with its media type).
- `update_manifest(parts, add=..., remove=...)`: the manifest of a kept package with entries added, and the ones under
  a name removed (a patch that adds or drops embedded objects).

## [0.3.0] - 2026-11-15

### Added
- `claudia_odf_io.language` (D461, moved from claudia-composes-io): `default_style_xml`, `read_language`,
  `patch_language`, `language_from_parts`, `parts_of_language`, `NO_LANGUAGE`: the language of an OpenDocument file in the
  default paragraph style. The package depends on claudia-core for the tag check.
- `XmlPart.set_attributes(element, values, remove=())` takes attributes off an element too (an object that is turned
  has no `svg:x`/`svg:y`, one that is not has no `draw:transform`; D459).

### Changed
- `XmlPart` makes the bytes of an inserted or replacing element when the result is made, so that what is done to the
  element until then is in it; `set_attributes` takes the `xml:` prefix (`xml:id`) without a declaration.

## [0.2.0] - 2026-11-14

What a converter does not write is a loss (D450).

### Added
- `unwritten_changes(before, after, *, written, kinds=None)`: the losses for the facets of a model that differ between
  `before` and `after` and that a converter does not write, each as `not-written` with the facet as its detail and how
  many entries differ, or under the code `kinds` gives the facet. `NOT_WRITTEN` is that code.

## [0.1.0] - 2026-11-11

The OpenDocument layer shared by the three apps' io packages (D401): odt, odp and ods (D70).

### Added
- `XmlPart`: edit one XML part by splicing bytes into the original, so everything outside the edited elements stays
  byte for byte what it was (`replace`, `remove`, `insert_before`, `insert_after`, `insert_into`); `Span`, `OdfError`.
- `read_text`, `set_text`, `insert_elements`, `hidden_content`, `xml_safe`: the text of one paragraph, changing it in
  place (links, bookmarks, notes and fields stay where they were), putting change marks between its characters, and
  what it shows that is not its text.
- `new_package`, `problems`, `read_manifest`, `MIME`, `VERSION`: build an OpenDocument package from its parts and check
  that a file is one.
- `NS`, `qname`, `local_name`, `encode_style_name`, `decode_style_name`: how ODF names things.
- `Loss`, `LossLog`: what could not be kept, as codes for the interface to put into words.
- `XmlPart.replace` takes more than one replacement (an element becomes several, D413); `NS` knows `calcext` (cell
  error values) and `of` (OpenFormula, which a file must declare or LibreOffice reads every formula as an error).
- `XmlPart.set_attributes`: change the attributes of one start tag and nothing else of the element (D411, D412).
- `DocumentInfo`, `new_meta`, `update_meta`, `update_package_meta`, `read_info`, `odf_date`, `GENERATOR`: `meta.xml`,
  who made a document and when, written for a new file and kept true in an edited one by splicing, so what the file
  came with (statistics, keywords, user-defined properties) stays; dates are UTC with a `Z` (D411).
