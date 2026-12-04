The apps (kernel proofs)
========================

These packages are the thin first versions that prove the kernel carries three different kinds of document. They
grow in their own epics.

computes
--------

.. automodule:: claudia_computes
   :no-members:

.. autoclass:: claudia_computes.WorkbookModel
.. autoclass:: claudia_computes.SetCells
.. autoclass:: claudia_computes.Structure
.. autoclass:: claudia_computes.AddSheet
.. autoclass:: claudia_computes.RemoveSheet
.. autoclass:: claudia_computes.Tab
.. autoclass:: claudia_computes.AddSlide
.. autoclass:: claudia_computes.RemoveSlide
.. autoclass:: claudia_computes.TabsChanged
.. autoclass:: claudia_computes.CellRegion
.. autoclass:: claudia_computes.CellAnchor
.. autoclass:: claudia_computes.ChartSpec
.. autoclass:: claudia_computes.ChartError
.. autoclass:: claudia_computes.RestoreCharts
.. autoclass:: claudia_computes.chart_commands.ChartReads
.. autoclass:: claudia_computes.charts.Reader
.. autoclass:: claudia_computes.charts.Drawing
.. automodule:: claudia_computes.chart_reader
   :members:
.. automodule:: claudia_computes.chart_kinds.columns
   :members:
.. automodule:: claudia_computes.chart_kinds.binder
   :members:
.. automodule:: claudia_computes.chart_kinds.along
   :members:
.. automodule:: claudia_computes.chart_colours
   :members:
.. autoclass:: claudia_computes.model.Restructured
.. autoclass:: claudia_computes.numformats.Symbols
.. automodule:: claudia_computes.chart_steps
   :members:
.. autoclass:: claudia_computes.NamedRange
.. autoclass:: claudia_computes.Names
.. autoclass:: claudia_computes.DefineName
.. autoclass:: claudia_computes.RenameName
.. autoclass:: claudia_computes.RemoveName
.. autoclass:: claudia_computes.RestoreNames
.. autoclass:: claudia_computes.spill.Table
.. autoclass:: claudia_computes.spill.Matrix
.. autoclass:: claudia_computes.SheetPrintSetup
.. autoclass:: claudia_computes.PrintSetupError
.. autodata:: claudia_computes.DEFAULT_SHEET_PRINT

Pivot tables
~~~~~~~~~~~~

A pivot table is a definition, not a formula: it names a table or range, the fields down the rows and across the
columns, and the values to add up (D620). :func:`claudia_computes.compute_pivot` makes it a query for the SQL engine
and the answer a grid of values with the role each cell plays (D621, D622).

.. autoclass:: claudia_computes.PivotDefinition
.. autoclass:: claudia_computes.ValueField
.. autoclass:: claudia_computes.PivotFilter
.. autoclass:: claudia_computes.Aggregation
.. autoclass:: claudia_computes.PivotLabels
.. autoclass:: claudia_computes.PivotResult
.. autoclass:: claudia_computes.PivotRole
.. autoclass:: claudia_computes.PivotError
.. autofunction:: claudia_computes.compute_pivot

In a workbook (D626) a pivot is a :class:`~claudia_computes.PivotEntry` kept by name, a ``PIVOT("name")`` formula in
the cell where it starts and a result name for the cells it fills. The functions below build the commands that keep the
three in step; each is one step of the history.

.. autoclass:: claudia_computes.PivotEntry
.. autoclass:: claudia_computes.Pivots
.. autoclass:: claudia_computes.SetPivot
.. autoclass:: claudia_computes.PivotsChanged
.. autofunction:: claudia_computes.create_pivot
.. autofunction:: claudia_computes.update_pivot
.. autofunction:: claudia_computes.delete_pivot
.. autofunction:: claudia_computes.pivot_to_sql

Random numbers, alternatives and following a computation
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``RANDOM`` gives every user the same numbers, because a number is a function of the workbook's seed, its draw number and
the cell (``claudia_computes.draws``, D291). An input cell may hold alternatives, ``{800, 1000, 1300}``, and every
alternative runs through the cells that depend on it (D294, D295); clicking a cell lights up the cells connected to it
(D297).

.. autoclass:: claudia_computes.Resample
.. autoclass:: claudia_computes.SetRandomSeed
.. autoclass:: claudia_computes.RandomChanged
.. autoclass:: claudia_computes.outcomes.Alt
.. autoclass:: claudia_computes.outcomes.InputCell
.. autoclass:: claudia_computes.outcomes.Summary
.. autoclass:: claudia_computes.outcomes.OutcomeTable
.. autoclass:: claudia_computes.outcomes.AltInput
.. autoclass:: claudia_computes.outcomes.OutcomeRow
.. autoclass:: claudia_computes.outcomes.Swing
.. autoclass:: claudia_computes.trace.Trace

Cell styles
~~~~~~~~~~~

A cell has a box and words, two slots of the style model (D304, D307, D311); a sheet keeps style ranges in layers,
not a style per cell.

.. automodule:: claudia_computes.cellstyles
   :no-members:

.. currentmodule:: claudia_computes

.. autoclass:: claudia_computes.CellStyles
.. autoclass:: claudia_computes.SetCellStyle
.. autoclass:: claudia_computes.CellStylesChanged
.. autofunction:: claudia_computes.layer_of

``SheetObject`` is ``VisualObject[CellAnchor]``: a shared :class:`~claudia_core.ObjectBody` and that anchor.
The object commands, region and events are shared by all three apps (:doc:`claudia_core`, E10.16, D177).

Formulas
~~~~~~~~

Formulas are parsed once into a tree, compiled into closures and calculated incrementally (``claudia_computes.calc``).
Choosing and referencing functions (``IF``, ``XLOOKUP``, ``INDEX``, ``OFFSET`` ...) and the operators are part of the
core; every function that takes cell ranges and gives a value is a ``UserFunction``:

.. autoclass:: claudia_computes.functions.base.UserFunction
.. autoclass:: claudia_computes.functions.base.Example
.. autoclass:: claudia_computes.functions.registry.FunctionRegistry
.. autoclass:: claudia_computes.functions.range.Range
.. autoclass:: claudia_computes.values.ErrorValue
.. autoclass:: claudia_computes.values.FormulaError
.. autoclass:: claudia_computes.functions.base.Bound
.. autoclass:: claudia_computes.functions.range.Grid

Every library function and core form, as one searchable catalog for the help system (E13.5/E13.6):

.. autoclass:: claudia_computes.FunctionHelp
.. autofunction:: claudia_computes.function_catalog
.. autofunction:: claudia_computes.search_functions
.. autofunction:: claudia_computes.get_function

Types that appear in the signatures above:

.. autoclass:: claudia_computes.refs.SheetId
.. autoclass:: claudia_computes.refs.CellRef
.. autoclass:: claudia_computes.refs.RangeRef
.. autoclass:: claudia_computes.refs.StructuralEdit
.. autoclass:: claudia_computes.model.Sheet

Further names
~~~~~~~~~~~~~

The rest of what ``claudia_computes.__all__`` lists, by the module that defines it.

.. rubric:: ``claudia_computes``

.. autodata:: claudia_computes.OBJECT_KINDS

.. rubric:: ``claudia_computes.cellstyles``

.. autodata:: claudia_computes.CELL_SLOTS
.. autodata:: claudia_computes.DEFAULT_CELL_STYLE
.. autodata:: claudia_computes.LAYERS
.. autodata:: claudia_computes.MAX_STYLE_RANGES

.. rubric:: ``claudia_computes.charts``

.. autodata:: claudia_computes.CHART_KINDS
.. autoclass:: claudia_computes.ChartSource
.. autoclass:: claudia_computes.Subplot

.. rubric:: ``claudia_computes.commands``

.. autoclass:: claudia_computes.SetPrintPage
.. autoclass:: claudia_computes.SetSheetPrint
.. autoclass:: claudia_computes.ApplyCalculated
.. autoclass:: claudia_computes.ResizeLines

.. rubric:: ``claudia_computes.entry``

.. autofunction:: claudia_computes.parse_input

.. rubric:: ``claudia_computes.events``

.. autoclass:: claudia_computes.NamesChanged

.. rubric:: ``claudia_computes.functions.help``

.. autofunction:: claudia_computes.translatable_texts

.. rubric:: ``claudia_computes.model``

.. autodata:: claudia_computes.Content
.. autofunction:: claudia_computes.content_of
.. autodata:: claudia_computes.MAX_OBJECTS_PER_SHEET
.. autodata:: claudia_computes.MIN_OBJECT_SIZE

.. rubric:: ``claudia_computes.names``

.. autodata:: claudia_computes.PURPOSES

.. rubric:: ``claudia_computes.numformats``

.. autoclass:: claudia_computes.NumberFormat
.. autoclass:: claudia_computes.NumberFormatBook

.. rubric:: ``claudia_computes.printing``

.. autodata:: claudia_computes.MAX_PERCENT
.. autodata:: claudia_computes.MIN_PERCENT

.. rubric:: ``claudia_computes.refs``

.. autofunction:: claudia_computes.column_name
.. autoclass:: claudia_computes.DeleteCols
.. autoclass:: claudia_computes.InsertCols
.. autofunction:: claudia_computes.parse_range_ref
.. autoexception:: claudia_computes.RefParseError

Import/export
~~~~~~~~~~~~~~

Every format package shares the Open Packaging Conventions mechanics of ``claudia_opc_io`` (D217):

.. automodule:: claudia_opc_io
   :members:
.. autodata:: claudia_opc_io.MAX_EMBEDDED_FONTS

Every format is one ``OfficeFormat`` of ``claudia_office_io`` (E3.17, D1820): it reads a file and writes one, and
whether the kept original is changed in place, the fonts the file carries and what it says it does not hold are
decided the same way for every format, in ``FormatTemplate`` (D1821). The server reaches the formats only through it:

.. automodule:: claudia_office_io
   :members:

and the OpenDocument formats (odt, ods, odp) share ``claudia_odf_io``: a package from its parts, a part edited
by splicing bytes so that everything outside the edit stays the original's, and the text of one paragraph changed in
place (D401):

.. automodule:: claudia_odf_io
   :members:

A base xlsx export and one additive extension openpyxl itself cannot write, pivot tables (D135):

.. automodule:: claudia_computes_io
   :members:

composes
--------

.. automodule:: claudia_composes
   :members:
   :exclude-members: AddObject, DeleteText, Field, DescribeObject, InsertText, LabelsChanged, LanguageChanged, LanguageError, MoveObject, ObjectBody, ObjectSet, PAPERS, PageSetup, PageSetupError, Paragraph, RemoveObject, ResizeObject, RotateObject, Run, SetLanguage, SetParagraph, SetParagraphStyle, SetSnap, SetText, TextCommand, VisualObject, normalize_language, paragraph_for

.. automodule:: claudia_composes.anchors
   :no-members:

.. autodata:: claudia_composes.anchors.WRAPS
.. autodata:: claudia_composes.anchors.DEFAULT_WRAP_GAP
.. autodata:: claudia_composes.anchors.MAX_WRAP_GAP

.. currentmodule:: claudia_composes

The page setup and the language (``PageSetup``, ``SetLanguage`` and the rest) are :doc:`claudia_core`'s and
re-exported here (D917). ``ParagraphAnchor`` is documented with the rest of the package above. ``TextObject`` is ``VisualObject[ParagraphAnchor]``: a shared :class:`~claudia_core.ObjectBody` and that anchor
(E10.16, D179). Unlike a sheet anchor, a paragraph anchor follows the text.

Import/export
~~~~~~~~~~~~~~

A base docx export, with open proposals written as native Word tracked changes (D135), and odt import, export and
edit-and-reexport that keeps everything the text app does not model (D401):

.. automodule:: claudia_composes_io
   :members:

creates
-------

The presentation app has grown past a proof: see :doc:`claudia_creates`.

Import/export
~~~~~~~~~~~~~~

A base pptx export and one additive extension python-pptx itself cannot write, slide transitions (D135):

.. automodule:: claudia_creates_io
   :members:

The test-document catalogue
---------------------------

The engine that runs the round-trip test documents of all three formats (D218); the documents themselves are data,
in ``test-documents/`` at the repository root:

.. automodule:: claudia_test_documents
   :members:
