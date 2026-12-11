# Changelog of claudia-creates-io

Newest first. The format follows [Keep a Changelog](https://keepachangelog.com/); versions follow the versioning
policy (`docs/versioning.md`). While the major version is 0, a minor version may break the API.

## [Unreleased]

### Added
- Objects added to and removed from a kept pptx are patched into it (CODE-166): `apply_edits_to_pptx` no longer
  raises `UnsupportedEdit` for them, so the export no longer writes the file anew (`not-patched`) and what claudia does
  not show of it (custom parts, layouts and masters, a table) stays. An added text box, shape, picture or container is
  written as a new file writes it, where the model stacks it (in a group too), with a new picture's part, its
  relationship and its content type; `PPTX` draws an added container's SVG with the export's rasteriser. A removed
  object is taken out with the relationship of a picture nothing else on the slide shows; a link that went with its
  words is said (`removed-link`). Adding, removing or reordering a slide is still refused.

### Changed
- Words typed into a text box of a kept pptx keep the runs and paragraphs the file gave them, word by word; a look the
  person gave the box is written over them all; words typed into an empty box take the size its end mark gives them
  (CODE-134, D2023). A field (a slide number, a date) whose words are still there stays a field (CODE-163).

### Added
- A picture in a slide's picture box (E10.27) is written cut to fill its frame: cropped in a pptx, clipped
  (`fo:clip`) in an odp (`picture_boxes`).
- `PPTX` and `ODP`, the deck's formats as `claudia_office_io.OfficeFormat`s (`PptxFormat`, `OdpFormat`; E3.17,
  D1820).
- `apply_edits_to_pptx(..., losses=)`: what the patch could not keep (`turn`, `flip`); the place, size and turn of an
  object are written only where the person changed them (D1720). `pptx_import_losses` says `flip` (D1722); an odp
  reads a turned object as a pptx does, and `odp_import_losses` says `turn` (D1721).
- The title, subtitle and body placeholders of a pptx come in (CODE-45): `pptx_to_slides` reads one with words as a
  text box in the place and size its layout gives it, the title's words in the theme's heading font and a body's first
  paragraph with the bullet of its master; `pptx_import_losses` no longer counts them as `object`, and an empty one
  (it shows nothing) as nothing. `apply_edits_to_pptx` patches them in place, so they stay placeholders; a bullet taken
  away is written as `buNone`, so the master's does not come back. A footer, a date or a slide number stays in the
  file (`object`), as before.
- What people call the slides and the objects goes out and comes back (CODE-25, D550): `slides_to_pptx` and
  `apply_edits_to_pptx` write `p:cNvPr/@name` and `p:cSld/@name`, `slides_to_odp` and `apply_edits_to_odp` the
  `draw:name` of a page and of an object; `pptx_to_slides` and `odp_to_slides` read them, two things a file calls the
  same told apart as `Name (2)`. A page a program called by its number (`page1`) has no name. A picture keeps where
  it came from (`source_name`) apart from its name.
- A style property no presentation file can hold is a loss (CODE-58): `pptx_export_losses`, `odp_export_losses` and
  both `*_unwritten_changes` report `style-property`, with the property as detail (`line-height`, `letter-spacing`,
  `border-left`, `padding-left`...) and how many objects it touches. Before, `styles` counted as written and the export
  said nothing. A property is judged against the built-in style it comes from, so the defaults of a new deck are no
  loss, and an edit of a kept file reports only what changed since it was read.
- References in text boxes (step H) are written to pptx and odp as what they read as, with the loss `reference`.
- Agendas in pptx and odp (E9.31): written as the lines they show (number, title and slide number), with the loss
  `agenda` (the file keeps the words, not the link to the slide titles). A kept pptx rewrites an agenda whose lines
  changed; a kept odp with a changed agenda is written afresh (`UnsupportedEdit`).
- Lists in text boxes and numbered slide titles in pptx and odp (E9.22): pptx writes `a:buAutoNum` (counting on from
  box to box with `startAt`) or `a:buChar` and reads them back as one list; a marker PowerPoint cannot number (a trail
  such as 2.1) is reported as `list-look`. odp writes one `text:list` per box, continued across boxes
  (`text:continue-list`), with a list style of the scheme, and reads it back. Patching a kept pptx writes the
  markers that changed; a kept odp whose lists changed is written anew.

### Changed
- odp and pptx take a box's elements, outlines, graphic styles and DrawingML marks from `claudia_odf_io` and
  `claudia_opc_io` (CODE-84, D1480). An odp shape's line width is written in points.
- The loss of a chart on a slide is `chart` (was `diagram`, D1476).

### Fixed
- `PPTX.read` and `ODP.read` read the file once for the model and its losses (PERF-18, D2021).
- Everything in a file that anybody may have written is read through `claudia_opc_io.parse_xml` (no entity is expanded, none fetched) and unpacked only after `claudia_opc_io.check_package` has judged its size (SEC-15); the pptx reader's presentation, slide and theme parts, and the unpacking of a kept pptx, now use them.
- `pptx_to_slides` and `odp_to_slides` read the fonts of the deck (E3.13, bug 2): Body text takes the deck's body font
  (the theme's minor font of a pptx, the default style of drawn things of an odp), and the words of a text box or
  shape in another font (the title in the heading font, a box somebody gave a font) get a style of their own based on
  theirs, named by the font ("Body text · Georgia") until somebody names it for its purpose. `slides_to_pptx` and
  `slides_to_odp` write those fonts back (the body font into the theme or the default style, never a stand-in), and
  `apply_edits_to_odp` writes a box's font when its words get another style.
- A font is no loss on import: `pptx_import_losses` and `odp_import_losses` report `formatting` only for words of one
  box in two fonts, not for a run or span that does no more than name the box's font.

## [0.7.0] - 2026-11-17

Looks of an imported deck (D466, D467).

### Added
- `slides_to_pptx(..., info=)`: the file's properties are the log's, not python-pptx's (IEW-02).
- `odp_to_slides` and `pptx_to_slides` read the fill, outline, size, colour, bold, italic, font and alignment an object
  says, and the colour of the page, into styles (`file-outline-N`, `file-paragraph-N`) and the palette's `page`;
  `slides_to_odp` and `slides_to_pptx` write bold, italic, font, alignment (pptx) and the page colour (IEW-20).

### Changed
- `look` in `odp_import_losses` and `pptx_import_losses` means what the model has no property for (a gradient, a dash, a
  shadow, a lightened colour, a text box's fill, another slide's page colour), no longer "different from Claudia's
  default look". A deck of Claudia's has none. An imported deck's page is white where the file says none.

## [0.6.0] - 2026-11-15

A turned object lies on the slide by its outline (D1021, D1022).

### Added
- `pptx_import_losses` reports `turn`: an object turned so far that its outline cannot lie on the slide.

### Changed
- An object read from a file is kept on the slide by its outline (D1022): `pptx_to_slides` moves a turned object that
  sticks out back in and reads one too large to turn upright; `odp_to_slides` leaves out (`off-slide-object`) a turned
  object whose outline sticks out.
- The picture code the converters of the text app needed too moved out: `Rasterise` and how a picture of a file
  becomes an image object are in `claudia-core`, the transform and frame helpers of odp in `claudia-odf-io` (D464).
  `claudia_creates_io.Rasterise` is still there.

## [0.5.0] - 2026-11-15

A turned object, a picture, the print setup and the language reach the files (D459, D460, D461).

### Added
- `slides_to_pptx` writes the turn of an object (it never did); `slides_to_odp` writes it as `draw:transform`, and
  `odp_to_slides` reads a plain rotation (also after LibreOffice's `skewX` of nothing); `apply_edits_to_odp` patches
  place, size and turn together. `odp_import_losses` no longer reports `rotated-object` for these.
- Pictures come in from `pptx_to_slides` and `odp_to_slides` as image objects, with their alt text, their turn and
  whether they are decorative (pptx); `apply_edits_to_pptx` and `apply_edits_to_odp` move, resize, turn and describe
  them and leave the picture alone. `pptx_import_losses` / `odp_import_losses` still report a picture the model cannot
  hold as `picture`. Text boxes and shapes of a pptx get their alt text read, and a changed one is patched.
- `slides_to_pptx` writes the print layout and paper (`prnPr`, `notesSz`) and the language (`lang` of the runs);
  `pptx_to_slides` reads both; `apply_edits_to_pptx` patches the print setup. `slides_to_odp` writes the language
  (default style of `styles.xml`), `odp_to_slides` reads it and `apply_edits_to_odp` patches it.
- `pptx_import_losses` reports `look`, `formatting` and `link` of the objects it models.

### Changed
- `pptx_unwritten_changes` reports `print_setup` only for what a pptx has no place for (margins other than the paper's
  own, page numbers) and `language` only for a kept file; `odp_unwritten_changes` no longer reports `language`.
- Objects are numbered over text boxes, shapes and pictures, so the ids of a deck with pictures differ from before.

## [0.4.0] - 2026-11-14

Every format says what it cannot hold or show, and what a patch has no place for (D450, D451), and what the earlier
rounds added.

### Added
- `pptx_import_losses` (pictures, tables, charts, groups, other shapes, transitions, animations, notes too long for the
  model) and `pptx_unwritten_changes` / `odp_unwritten_changes`: `planned-time` and the print setup and language, which
  the converters do not write yet.
- `slides_to_pptx` writes an object's description as the shape's alt text (`descr`) and marks a decorative object the way
  PowerPoint 2019 and later do (`adec:decorative` in the shape's extension list, with an empty `descr`: python-pptx would
  otherwise name a picture's alt text after its file).
- `slides_to_odp` writes a description as `svg:desc`; a decorative picture has no text alternative. `odp_export_losses`
  reports `"decorative"` (with how many): ODF 1.3 has no attribute for it.
- Speaker notes (D342, D347) in both formats, in one shared converter (`claudia_creates_io._notes`): Markdown with
  bold, italic and lists (bullets as "• " lines, two spaces a level) to and from the runs of a notes page. PPTX: the
  notes slide, also where another program put the notes in a plain text box; ODP: `presentation:notes` with its notes
  frame. `apply_edits_to_pptx` and `apply_edits_to_odp` patch notes in an existing file in place and leave what they
  do not own untouched; notes that cannot be read back (too long, or a shape the converter does not know) make the
  edit `UnsupportedEdit` rather than lose them.
- Losses: `notes-<feature>` for what the Markdown subset flattens (links, images, code, quotes), `("notes",
  "too-long")` for notes over `MAX_NOTES_LENGTH` on import, and `planned-time` on ODP export (the number of slides that
  had a planned time, which neither format has a place for, D343).

### Changed
- `pptx_export_losses` says `authorship` and `notes-link`, `notes-image`, `notes-code`, `notes-quote` too, as
  `odp_export_losses` did; both include what is not written.
- `pptx_to_slides` gives an imported text box's box the `plain-box` style; its words stay `body-text` (D310).
- `pptx_to_slides` gives an imported autoshape's words the `shape-label` style; the shape itself keeps
  `plain-shape` (D310).
- `odp_to_slides` likewise: an imported text box's box is `plain-box` and its words `body-text`, an imported shape's
  outline `plain-shape` and its words `shape-label` (D310).

## [0.3.0] - 2026-11-13

### Added
- `Rasterise`: a function that draws an SVG as a PNG of a given size.
- `slides_to_odp(..., rasterise=...)` and `slides_to_pptx(..., rasterise=...)`: a rendered text container is written
  as a picture; with a rasteriser as a PNG every program draws (D394).
- `pptx_export_losses`, and `odp_export_losses(..., rasterised=...)`: `rendering-pending`, `svg-picture` and
  `svg-fallback`.

### Changed
- A pptx with an SVG picture no longer fails: it gets an svgBlip with a blank PNG as the fallback.

## [0.2.0] - 2026-11-11

OpenDocument presentations, with maximum preservation from the start (D401, D412).

### Added
- `slides_to_odp`: a model as an odp file (28 by 15.75 cm slides; text boxes, circles, rectangles and triangles with
  their words and the look the model gives them); the title, creator and dates come from a `DocumentInfo` (D411).
- `odp_to_slides`: the pages of an odp as slides and the text boxes and the three shapes on them as objects, in slide
  units, also the ones LibreOffice writes for PowerPoint's (`ooxml-rect`, `ooxml-ellipse`, `ooxml-triangle`, an unfilled
  rectangle with words as a text box). `odp_import_losses` lists what the model does not show (pictures, tables,
  groups, lines, other outlines, notes, transitions, animations, look, formatting...).
- `apply_edits_to_odp`: edit-and-reexport that patches the original bytes: a moved object changes its start tag only,
  texts are edited in place, objects and slides added and removed, a changed look gets a style of its own; everything
  else, in `content.xml` and in every other part, is byte for byte the original's. Raises `UnsupportedEdit` for a
  changed kind or outline, slides in another order and a baseline that is not the file's.
- `odp_export_losses`: what `slides_to_odp` cannot hold (who wrote which words, ...).

### Changed
- The look-reading both converters need is shared in the package (internal); pptx output is unchanged.
- New dependency: `claudia-odf-io`.

## [0.1.0] - 2026-11-10

The first version under the versioning policy. Until now the package had a placeholder version (0.0.1), no
`__version__` and no API snapshot, so its surface could change without anyone noticing; from here on
`tests/api/claudia_creates_io.json` holds it to the rules of `docs/versioning.md`. This entry records the surface as
it stands, not a history of how it got there.

### Added
- `__version__`.
- `slides_to_pptx`, `pptx_to_slides`, and `apply_edits_to_pptx` (D219), which raises `UnsupportedEdit` for what it
  cannot patch.
- `add_transition`: a slide transition, written into the slide part's XML (D147).
