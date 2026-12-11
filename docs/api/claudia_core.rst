claudia-core API reference
==========================

.. module:: claudia_core

The public API is exactly what ``claudia_core.__all__`` lists (see :doc:`../versioning`). This page is generated
from the docstrings of the code.

Documents
---------

.. autoclass:: claudia_core.Document
.. autoclass:: claudia_core.Applied
.. autoclass:: claudia_core.BranchInfo
.. autoclass:: claudia_core.CheckpointInfo
.. autoclass:: claudia_core.Look
.. autoclass:: claudia_core.Changes
.. autoclass:: claudia_core.RedactionPlan
   :members: revisions
.. autodata:: claudia_core.FILLER

What-if
-------

Try something on a private copy and carry it out as one step if nobody has worked on the same places since (D236,
D1308).

.. autoclass:: claudia_core.WhatIf
   :members:
.. autoclass:: claudia_core.WhatIfProposal
   :members:
.. autoexception:: claudia_core.WhatIfProposalOutdated

Names of things
---------------

One namespace for every thing of a document that can be pointed at (D550, D552, D554).

.. autofunction:: claudia_core.clean_name
.. autofunction:: claudia_core.name_key
.. autofunction:: claudia_core.name_problem
.. autofunction:: claudia_core.free_name
.. autoclass:: claudia_core.RenameThing
.. autoclass:: claudia_core.ThingRenamed

Commands
--------

.. autoclass:: claudia_core.Command
.. autoclass:: claudia_core.Batch
.. autoclass:: claudia_core.Setup
.. autoclass:: claudia_core.FollowUp
.. autoclass:: claudia_core.CommandRegistry
.. autofunction:: claudia_core.encode
.. autofunction:: claudia_core.new_registry
.. autoclass:: claudia_core.Checkpoint
.. autoclass:: claudia_core.Redaction
.. autoclass:: claudia_core.Restore
.. autoclass:: claudia_core.Switch
.. autoclass:: claudia_core.Redacted
.. autoclass:: claudia_core.Context

Footprints
----------

.. automodule:: claudia_core.footprint
   :no-members:

.. currentmodule:: claudia_core

.. autoclass:: claudia_core.Footprint
.. autoclass:: claudia_core.Spot
.. autoclass:: claudia_core.Overlap
.. autofunction:: claudia_core.overlap
.. autofunction:: claudia_core.prepare
.. autoclass:: claudia_core.Prepared
.. data:: Extent

   The extent of a spot: a tuple whose meaning its space gives (a span of characters, a block of cells, a property).

.. data:: DOCUMENT

   The whole document: everything lies in it. A step that replaces the document (an import) writes it.

.. data:: IDENTITY

   The trait a step writes when it takes a thing away although what it held lives on (a paragraph joined into the one
   before): what needs the thing then refuses the undo, as for a thing taken away whole.

.. data:: NOBODYS_WORK

   The footprint of a step that is nobody's work (a value worked out again, a pin, a checkpoint): it never refuses.

.. autofunction:: claudia_core.extents_meet
.. autofunction:: claudia_core.words_of
.. autofunction:: claudia_core.refuses
.. autofunction:: claudia_core.span_meets
.. autofunction:: claudia_core.same_extent

Paragraphs
----------

.. automodule:: claudia_core.paragraphs
   :no-members:

.. currentmodule:: claudia_core

A paragraph is the same entity wherever text appears: a paragraph of a composes document, the words in a creates
text box, the label inside a shape on a sheet (E10.17, D181).

.. autoclass:: claudia_core.Paragraph
.. autoclass:: claudia_core.Run
.. autoclass:: claudia_core.ListItem
   :exclude-members: list

Lists
-----

.. automodule:: claudia_core.lists
   :no-members:

.. currentmodule:: claudia_core

A paragraph is an item of a list by structure only (``Paragraph.item``); how it looks, and which number it carries,
is derived (E9.21). (The field ``list`` of ``ListItem`` and of the commands is left out of the member lists below,
because a documented attribute called ``list`` makes every ``list[...]`` in a signature ambiguous for Sphinx; each
class docstring says what it holds.) How a list is drawn is its scheme, part of the document (below).

.. autoclass:: claudia_core.ListDef
.. autoclass:: claudia_core.ListBook
.. autoclass:: claudia_core.Label
.. autofunction:: claudia_core.numbering_labels
.. autoclass:: claudia_core.ListsChanged
.. autoclass:: claudia_core.CreateList
   :exclude-members: list
.. autoclass:: claudia_core.ChangeList
   :exclude-members: list
.. autoclass:: claudia_core.RemoveList
   :exclude-members: list
.. autoclass:: claudia_core.SetListItem
.. autoclass:: claudia_core.ItemHost

Numbering schemes
-----------------

.. automodule:: claudia_core.schemes
   :no-members:

.. currentmodule:: claudia_core

.. autoclass:: claudia_core.LevelFormat
.. autoclass:: claudia_core.Scheme
.. autoclass:: claudia_core.SchemeBook
.. autofunction:: claudia_core.builtin_schemes
.. autofunction:: claudia_core.builtin_scheme
.. autodata:: claudia_core.FORMATS
.. autoclass:: claudia_core.SchemesChanged
.. autoclass:: claudia_core.CreateScheme
.. autoclass:: claudia_core.ChangeScheme
.. autoclass:: claudia_core.RemoveScheme

Text structure
--------------

.. automodule:: claudia_core.structure
   :no-members:

.. currentmodule:: claudia_core

.. autoclass:: claudia_core.ParagraphHost
.. autoclass:: claudia_core.Placed
.. autoclass:: claudia_core.Section
.. autoclass:: claudia_core.TextStructure
.. autoclass:: claudia_core.LabelsChanged
.. autoclass:: claudia_core.Emitter

Typing
------

.. automodule:: claudia_core.writing
   :no-members:

.. currentmodule:: claudia_core

.. autoclass:: claudia_core.InsertText
.. autoclass:: claudia_core.TypedStyle
   :members:
.. autoclass:: claudia_core.DeleteText
.. autoclass:: claudia_core.TextCommand
.. autoclass:: claudia_core.TypingHost
.. autofunction:: claudia_core.word_changes

References
----------

.. automodule:: claudia_core.fields
   :no-members:

.. currentmodule:: claudia_core

.. autoclass:: claudia_core.RefField
.. autoclass:: claudia_core.CiteField
.. autoclass:: claudia_core.Shown
.. autoclass:: claudia_core.FieldsChanged
.. autoclass:: claudia_core.FieldHost
.. autoclass:: claudia_core.SetField
.. autofunction:: claudia_core.field_from_data
.. autofunction:: claudia_core.fields_before
.. autofunction:: claudia_core.plain
.. autodata:: claudia_core.FIELD_CHAR
.. autodata:: claudia_core.SHOWS
.. autodata:: claudia_core.CITE_MODES

Tables of contents
------------------

.. automodule:: claudia_core.generated
   :no-members:

.. currentmodule:: claudia_core

.. autoclass:: claudia_core.Toc
.. autoclass:: claudia_core.ContentsEntry
.. autoclass:: claudia_core.GeneratedChanged
.. autoclass:: claudia_core.GeneratedHost
.. autoclass:: claudia_core.SetGenerated
.. autofunction:: claudia_core.generated_from_data
.. autodata:: claudia_core.CONTENTS_STYLE

Page setup and language
-----------------------

.. automodule:: claudia_core.page
   :no-members:

.. currentmodule:: claudia_core

The page a document prints on and the language it is written in, shared by the apps that print (D904, D915, D917).

.. autoclass:: claudia_core.PageSetup
.. autoexception:: claudia_core.PageSetupError
.. autodata:: claudia_core.page.PAPERS
   :no-value:
.. autofunction:: claudia_core.normalize_language
.. autoexception:: claudia_core.LanguageError
.. autoclass:: claudia_core.SetLanguage
.. autoclass:: claudia_core.LanguageChanged

Tables
------

A table is plain data (columns and rows with ids, the words of each box, merges, a look) that an object of the kind
``table`` points at (E9.32, D1201–D1214); the commands change it, and a converter or a client reads it.

.. autoclass:: claudia_core.TableDef
.. autoclass:: claudia_core.Column
.. autoclass:: claudia_core.Merge
.. autoclass:: claudia_core.RowSpec
.. autoclass:: claudia_core.ColumnSpec
.. autoclass:: claudia_core.TableLook
.. autoclass:: claudia_core.TableRegion
.. autoclass:: claudia_core.TableSource
.. autofunction:: claudia_core.entry_id
.. autofunction:: claudia_core.parse_entry_id
.. autofunction:: claudia_core.entry_paragraph
.. autofunction:: claudia_core.parse_number
.. autofunction:: claudia_core.format_number
.. autofunction:: claudia_core.decimal_comma
.. autoclass:: claudia_core.TablesChanged
.. autoclass:: claudia_core.table_commands.TableCommand
.. autoclass:: claudia_core.DefineTable
.. autoclass:: claudia_core.ForgetTable
.. autoclass:: claudia_core.SetEntries
.. autoclass:: claudia_core.InsertRows
.. autoclass:: claudia_core.DeleteRows
.. autoclass:: claudia_core.InsertColumns
.. autoclass:: claudia_core.DeleteColumns
.. autoclass:: claudia_core.SetRowOrder
.. autoclass:: claudia_core.SetColumnOrder
.. autoclass:: claudia_core.SetColumn
.. autoclass:: claudia_core.SetTableOptions
.. autoclass:: claudia_core.SetMerge

Objects: shapes, images and text boxes
--------------------------------------

.. automodule:: claudia_core.objects
   :no-members:

.. currentmodule:: claudia_core

An object is a shared body and a per-app anchor; everything but the anchor is written once here (E10.16, D177).

.. autoclass:: claudia_core.ObjectBody
.. autoclass:: claudia_core.VisualObject
.. autoclass:: claudia_core.Anchor
.. autoclass:: claudia_core.ObjectModel
.. autoclass:: claudia_core.ObjectSet
.. autoclass:: claudia_core.ObjectStacks
.. autoclass:: claudia_core.GroupAnchor
.. autoclass:: claudia_core.object_groups.Frame
.. autodata:: claudia_core.GROUP
.. autodata:: claudia_core.MAX_GROUP_DEPTH
.. autoclass:: claudia_core.ObjectsChanged
.. autoclass:: claudia_core.ChartDefinition

The object commands, the same in all three apps:

.. autoclass:: claudia_core.AddObject
.. autoclass:: claudia_core.RemoveObject
.. autoclass:: claudia_core.MoveObject
.. autoclass:: claudia_core.ResizeObject
.. autoclass:: claudia_core.RotateObject
.. autoclass:: claudia_core.RestackObject
.. autoclass:: claudia_core.GroupObjects
.. autoclass:: claudia_core.UngroupObject
.. autoclass:: claudia_core.ChangeGroup
.. autoclass:: claudia_core.SetText
.. autoclass:: claudia_core.SetParagraph
.. autoclass:: claudia_core.SetObjectStyle
.. autoclass:: claudia_core.SetParagraphStyle
.. autoclass:: claudia_core.SetSnap
.. autoclass:: claudia_core.DescribeObject

Assets: what objects show and the document keeps once
-----------------------------------------------------

An image, a shape's outline, a chart's definition, a container's definition and a table are kept once, by id, so
that several objects can show the same one (D1431). One store per kind, one change event and the same three commands
for every kind; a table has commands of its own, since it is edited box by box.

.. autoclass:: claudia_core.AssetStore
   :members:
.. autoclass:: claudia_core.AssetKind
.. autodata:: claudia_core.ASSET_KINDS
.. autofunction:: claudia_core.asset_kind
.. autoclass:: claudia_core.AssetsChanged
.. autoclass:: claudia_core.DefineAsset
.. autoclass:: claudia_core.UpdateAsset
.. autoclass:: claudia_core.ForgetAsset

Turning: how far a turned object reaches
-----------------------------------------

.. automodule:: claudia_core.turning
   :no-members:

.. currentmodule:: claudia_core

A turn is one :class:`~claudia_core.RotateObject` command (D1021), and what has to lie on a page is the turned
outline, worked out in whole numbers from a table of sines (D910, D1022).

.. autodata:: claudia_core.SINE_MILLIONTHS
.. autofunction:: claudia_core.turned_extent
.. autofunction:: claudia_core.nudge_into

What a person changed of an object's frame is the one rule a kept office file's turn and place follow (D1720):

.. autofunction:: claudia_core.frame_changed
.. autoclass:: claudia_core.FrameChange
   :members:

Slides
------

A slide is a page of objects in a fixed 16:9 frame, in creates and in computes (D1470). The order of the slides is the
app's: the presentation in creates, the tabs in computes.

.. autodata:: claudia_core.SLIDE_WIDTH
.. autodata:: claudia_core.SLIDE_HEIGHT
.. autoclass:: claudia_core.SlideAnchor
   :members:
.. autofunction:: claudia_core.check_on_slide
.. autofunction:: claudia_core.turned_on_slide
.. autofunction:: claudia_core.room_on_slide
.. autoclass:: claudia_core.Slide
   :members:
.. autoclass:: claudia_core.Slides
   :members:

Containers
------------------------

.. automodule:: claudia_core.containers
   :no-members:

.. currentmodule:: claudia_core

A container keeps a text and shows a picture something outside the document made from it (D390); the
kernel keeps the definition and the picture, and never runs anything (D391). The definition is an asset (D1431).

.. autoclass:: claudia_core.ContainerDefinition

Shape outlines
--------------

.. automodule:: claudia_core.shapes
   :members: ShapeError

.. currentmodule:: claudia_core

.. autoclass:: claudia_core.ShapeDefinition
.. autofunction:: claudia_core.parse_shape
.. autoclass:: claudia_core.object_parts.ReadAnchor

The model an app implements
---------------------------

.. autoclass:: claudia_core.DocumentModel
.. autoclass:: claudia_core.Snapshot

Log and revisions
-----------------

.. autoclass:: claudia_core.Revision
.. autoclass:: claudia_core.Branch
.. autodata:: claudia_core.MAIN
.. autoclass:: claudia_core.Step
.. autoclass:: claudia_core.CommandLog
.. autofunction:: claudia_core.replay
.. autofunction:: claudia_core.replay_collecting
.. autoclass:: claudia_core.History
.. autoclass:: claudia_core.UndoUnit

Regions, presence and locks
---------------------------

.. autoclass:: claudia_core.Region
.. autofunction:: claudia_core.transform
.. autoclass:: claudia_core.Presence
.. autoclass:: claudia_core.Hold

Messages and events
-------------------

.. autoclass:: claudia_core.ChatRecord
.. autoclass:: claudia_core.Ephemeral
.. autoclass:: claudia_core.Via
.. autofunction:: claudia_core.parse_chat
.. autoclass:: claudia_core.EventBus
.. autoclass:: claudia_core.CommandApplied
.. autoclass:: claudia_core.HistoryChanged
.. autoclass:: claudia_core.CheckpointSaved
.. autoclass:: claudia_core.ChatPosted
.. autoclass:: claudia_core.EphemeralPublished
.. autoclass:: claudia_core.events.Redacted
.. autoclass:: claudia_core.BranchSwitched
.. autoclass:: claudia_core.Rebuilt
.. autoclass:: claudia_core.ResultsStale

Storage
-------

.. autoclass:: claudia_core.DocumentStore
.. autoclass:: claudia_core.MemoryStore

Manifest and requirements
-------------------------

.. autoclass:: claudia_core.Manifest
.. autoclass:: claudia_core.Requirements
.. autoclass:: claudia_core.FunctionRequirement
.. autoclass:: claudia_core.FontRequirement
.. autoclass:: claudia_core.Environment
.. autoclass:: claudia_core.FunctionInfo
.. autoclass:: claudia_core.RequirementReport
.. autofunction:: claudia_core.check
.. autofunction:: claudia_core.environment_of

Styles and CSS
--------------

A style is CSS from one short, versioned allow-list (``CSS_VERSION``): no ``url()``, ``var()``, ``calc()``,
``@``-rules or ``!important``. An app's model that wants styles holds a ``StyleBook``; the commands are the only ways to
change it.

A colour may be a role of the document's palette (``@accent``, or ``@accent/55`` for that role at 55% opacity) rather
than a literal. ``resolve_css`` replaces the roles with colours, and that is the form a client draws with, so what
reaches a browser is always literal.

.. autodata:: claudia_core.CSS_VERSION
.. autodata:: claudia_core.ALLOWED_CSS
.. autodata:: claudia_core.css.INITIAL_CSS
   :no-value:
.. autofunction:: claudia_core.validate_css
.. autofunction:: claudia_core.parse_css
.. autofunction:: claudia_core.format_css
.. autofunction:: claudia_core.resolve_css
.. autofunction:: claudia_core.roles_used
.. autofunction:: claudia_core.rgb_of
.. autoexception:: claudia_core.CssError
.. autoclass:: claudia_core.CssProblem
.. autoclass:: claudia_core.StyleDef
.. autoclass:: claudia_core.StyleBook
.. autoclass:: claudia_core.StylesChanged
.. autoclass:: claudia_core.CreateStyle
.. autoclass:: claudia_core.ChangeStyle
.. autoclass:: claudia_core.RenameStyle
.. autoclass:: claudia_core.RemoveStyle
.. autoclass:: claudia_core.RebaseStyle
.. autoclass:: claudia_core.SetStyleHidden
.. autoclass:: claudia_core.SetHeadingLevel
.. autodata:: claudia_core.MAX_HEADING_LEVEL
.. autoclass:: claudia_core.SetStyleNumbering
.. autodata:: claudia_core.NO_NUMBERING
.. autodata:: claudia_core.styles.ORIGINS
   :no-value:
.. autodata:: claudia_core.styles.DELETE_HOWS
   :no-value:
.. autofunction:: claudia_core.plan_delete_style
.. autofunction:: claudia_core.assign_changes_look
.. autofunction:: claudia_core.held_look
.. autoclass:: claudia_core.FontUse
.. autofunction:: claudia_core.plan_replace_font

Fonts in the document
---------------------

Which font files a document was written with, and the fonts it keeps itself (E3.13, D1042, D1043). The step that first
asks for a family pins it, inside that same step; a kept font's bytes are in the document file, beside the history.

.. autodata:: claudia_core.MAX_KEPT_FONT_BYTES
.. autodata:: claudia_core.MAX_KEPT_FONTS_BYTES
.. autoclass:: claudia_core.PinnedFile
.. autoclass:: claudia_core.FontPin
.. autoclass:: claudia_core.FontPins
.. autoclass:: claudia_core.FontPinsChanged
.. autoclass:: claudia_core.FontPinner
.. autoclass:: claudia_core.PinFonts
.. autoclass:: claudia_core.KeepFont
.. autoclass:: claudia_core.KeepServerFonts
.. autoclass:: claudia_core.WithFontPins
.. autofunction:: claudia_core.pins_wanted

Facets, kinds and slots
-----------------------

.. automodule:: claudia_core.facets
   :no-members:

.. currentmodule:: claudia_core

Every property a style may set belongs to one of four facets (text, paragraph, box, outline); a style's kind says which
facets it may hold; a slot is a place in a thing that reads a style, and the slot table says which slots everything that
can be styled has (D303-D305, D312, D315).

.. autoclass:: claudia_core.Facet
.. autodata:: claudia_core.facets.TEXT_FACET
   :no-value:
.. autodata:: claudia_core.facets.PARAGRAPH_FACET
   :no-value:
.. autodata:: claudia_core.facets.BOX_FACET
   :no-value:
.. autodata:: claudia_core.facets.OUTLINE_FACET
   :no-value:
.. autodata:: claudia_core.facets.WORD_KIND
.. autodata:: claudia_core.facets.FACETS
   :no-value:
.. autodata:: claudia_core.facets.FACET_PROPERTIES
   :no-value:
.. autofunction:: claudia_core.facet_of
.. autodata:: claudia_core.facets.KINDS
   :no-value:
.. autofunction:: claudia_core.check_kind
.. autoclass:: claudia_core.Slot
.. autoclass:: claudia_core.SlotTable
.. autodata:: claudia_core.facets.SLOTS
   :no-value:
.. autofunction:: claudia_core.fits

The palette: colours by what they mean
--------------------------------------

.. automodule:: claudia_core.palette
   :no-members:

.. currentmodule:: claudia_core

A palette is part of the document, so a document looks the same wherever it is opened (D200). A role says what a
colour *means*; change the role and everything that meant it follows, across all three apps.

.. autoclass:: claudia_core.ColourRole
.. autoclass:: claudia_core.Palette
.. autoclass:: claudia_core.Reading
.. autoclass:: claudia_core.PaletteChanged
.. autoclass:: claudia_core.SetRole
.. autoclass:: claudia_core.ReplacePalette
.. autofunction:: claudia_core.builtin_palette
.. autofunction:: claudia_core.contrast
.. autofunction:: claudia_core.luminance
.. autodata:: claudia_core.BUILTIN_ROLES
.. autodata:: claudia_core.PAIRINGS
.. autodata:: claudia_core.TEXT_FLOOR
.. autodata:: claudia_core.UI_FLOOR
.. autodata:: claudia_core.MAX_ROLES

Scrapbook
---------

A person's notes beside a document, kept in her private notes (E16.8, D2121): notes, her own folders, and pins that
link a note to a spot in the document. A value: every change returns a new scrapbook.

.. autoclass:: claudia_core.Scrapbook
   :members:
.. autoclass:: claudia_core.Note
   :members:
.. autoclass:: claudia_core.Folder
.. autoclass:: claudia_core.Pin
.. autoclass:: claudia_core.ScrapbookRefusal
.. autoclass:: claudia_core.WornGlasses
   :members:
.. autoclass:: claudia_core.UnreadableScrapbook
.. autodata:: claudia_core.MAX_NOTE_CHARS

Images
------

An app's own object (a slide's ``SlideObject``, a sheet's picture, a composes anchor) holds an :class:`ImageAsset`
and an :class:`ImageImport`; it decides where the picture sits, not this module.

.. autofunction:: claudia_core.decode_image
.. autoclass:: claudia_core.ImageAsset
.. autoclass:: claudia_core.ImageImport
.. autoexception:: claudia_core.ImageError
.. autodata:: claudia_core.SUPPORTED_IMAGE_FORMATS
.. autodata:: claudia_core.MAX_IMAGE_BYTES

Errors
------

.. autoexception:: claudia_core.KernelError
.. autoexception:: claudia_core.UnknownCommand
.. autoexception:: claudia_core.SchemaTooNew
.. autoexception:: claudia_core.MissingUpcaster
.. autoexception:: claudia_core.RetiredSchema
.. autoexception:: claudia_core.RevisionMismatch
.. autoexception:: claudia_core.RegionHeld
.. autoexception:: claudia_core.UndoRefused
.. autoexception:: claudia_core.UndoConflict
.. autoexception:: claudia_core.StaleEdit
.. autoexception:: claudia_core.RedactionError
.. autoexception:: claudia_core.ReplayError

A document's refusal of what a person asked, said in her language by whoever tells her (CODE-78, D1510):

.. autoexception:: claudia_core.errors.Templated
.. autoexception:: claudia_core.Refusal
.. autofunction:: claudia_core.N_

Layouts and themes
------------------

.. currentmodule:: claudia_core

The layouts of a presentation, in the order a person sees them (E10.4, D1530), and a theme: styles and colours that can
exist outside a document, and what giving one to a document comes to (D1539).

.. autoclass:: claudia_core.Layout
.. autoclass:: claudia_core.Layouts
.. autodata:: claudia_core.LAYOUT_ORIGINS
.. autoclass:: claudia_core.Theme
.. autofunction:: claudia_core.theme_commands

Further names
-------------

The rest of what ``claudia_core.__all__`` lists, by the module that defines it.

.. rubric:: ``claudia_core.commands``

.. autoclass:: claudia_core.Import
.. autoclass:: claudia_core.OriginalLine

.. rubric:: ``claudia_core.containers``

.. autodata:: claudia_core.FORMAT
.. autodata:: claudia_core.MAX_CONTAINER_SOURCE

.. rubric:: ``claudia_core.events``

.. autoclass:: claudia_core.RedactedEvent

.. rubric:: ``claudia_core.fields``

.. autodata:: claudia_core.Field
.. autodata:: claudia_core.Show
.. autodata:: claudia_core.CiteMode
.. autodata:: claudia_core.FieldResolver

.. rubric:: ``claudia_core.file_boxes``

.. autodata:: claudia_core.SHAPE_LABEL_STYLE
.. autodata:: claudia_core.SHAPE_STYLE
.. autodata:: claudia_core.TEXT_BOX_STYLE
.. autofunction:: claudia_core.box_body

.. rubric:: ``claudia_core.file_pictures``

.. autodata:: claudia_core.FILE_IMPORTER
.. autodata:: claudia_core.IMAGE_STYLE
.. autodata:: claudia_core.UNKNOWN_TIME
.. autofunction:: claudia_core.asset_of
.. autofunction:: claudia_core.keeps_proportions
.. autofunction:: claudia_core.picture_body

.. rubric:: ``claudia_core.generated``

.. autodata:: claudia_core.Generated

.. rubric:: ``claudia_core.looks``

.. autofunction:: claudia_core.colour_of
.. autofunction:: claudia_core.parse_colour
.. autofunction:: claudia_core.points_of

.. rubric:: ``claudia_core.names``

.. autofunction:: claudia_core.distinct_name
.. autoclass:: claudia_core.TakenNames
.. autofunction:: claudia_core.free_names
.. autodata:: claudia_core.MAX_THING_NAME

.. rubric:: ``claudia_core.object_texts``

.. autodata:: claudia_core.BOX
.. autofunction:: claudia_core.edit_object_text
.. autofunction:: claudia_core.object_texts
.. autoclass:: claudia_core.ObjectText

.. rubric:: ``claudia_core.object_commands``

.. autoclass:: claudia_core.DescribeThing

.. rubric:: ``claudia_core.object_parts``

.. autodata:: claudia_core.ARRANGE_TO
.. autoclass:: claudia_core.MemberPlace
.. autoclass:: claudia_core.Refit
.. autodata:: claudia_core.ASPECT_TOLERANCE
.. autodata:: claudia_core.MAX_OBJECTS_PER_HOLDER
.. autodata:: claudia_core.MAX_SELECTION
.. autodata:: claudia_core.MIN_OBJECT_SIZE
.. autodata:: claudia_core.OBJECT_KINDS
.. autofunction:: claudia_core.paragraph_for
.. autoclass:: claudia_core.ThingDescribed

.. rubric:: ``claudia_core.paragraphs``

.. autodata:: claudia_core.MAX_LIST_LEVEL
.. autofunction:: claudia_core.delete_runs
.. autofunction:: claudia_core.insert_runs
.. autodata:: claudia_core.MAX_PARAGRAPH_TEXT
.. autofunction:: claudia_core.normalized
.. autofunction:: claudia_core.replace_spans
.. autofunction:: claudia_core.runs_from_data
.. autofunction:: claudia_core.runs_to_data
.. autofunction:: claudia_core.slice_runs
.. autofunction:: claudia_core.total

.. rubric:: ``claudia_core.raster``

.. autodata:: claudia_core.FALLBACK_SIDE
.. autodata:: claudia_core.Rasterise
.. autofunction:: claudia_core.blank_png

.. rubric:: ``claudia_core.shapes``

.. autodata:: claudia_core.PRIMITIVES
.. autofunction:: claudia_core.primitive

.. rubric:: ``claudia_core.sizing``

.. autodata:: claudia_core.BASE_FONT_PX
.. autofunction:: claudia_core.font_size_px
.. autofunction:: claudia_core.new_object_size

.. rubric:: ``claudia_core.styles``

.. autodata:: claudia_core.HeadingLevel

.. rubric:: ``claudia_core.tables``

.. autodata:: claudia_core.MAX_COLUMNS
.. autodata:: claudia_core.MAX_ROWS
.. autodata:: claudia_core.MAX_WIDTH
.. autodata:: claudia_core.MIN_WIDTH

.. rubric:: ``claudia_core.writing``

.. autodata:: claudia_core.Span
