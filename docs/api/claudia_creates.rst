claudia-creates API reference
=============================

.. module:: claudia_creates

The public API is exactly what ``claudia_creates.__all__`` lists (see :doc:`../versioning`).

Shapes
------

A shape is one JSON file; the layout of the file is described with :mod:`claudia_creates.shapes`.

.. automodule:: claudia_creates.shapes
   :no-members:

.. py:data:: claudia_creates.BUILTIN_DIRECTORY
   :type: pathlib.Path

   The folder of the shapes that come with claudia; a library reads it first, then the folders a user added.

.. autoclass:: claudia_creates.ShapeLibrary
.. autoclass:: claudia_core.ShapeDefinition
   :no-index:
.. autoexception:: claudia_creates.ShapeError
.. autofunction:: claudia_creates.parse_shape

Styles
------

.. automodule:: claudia_creates.styles
   :no-members:

.. autoclass:: claudia_core.StyleDef
   :no-index:
.. py:data:: claudia_creates.BUILTIN_STYLES
   :type: tuple[StyleDef, ...]

   The styles every document can use, by id: ``body-text``, ``plain-shape`` and ``plain-image``.

.. py:data:: claudia_creates.DEFAULT_STYLE
   :type: str

   The id of the style everything else is based on: ``body-text``.

.. autofunction:: claudia_creates.builtin_styles

.. py:data:: claudia_creates.ALLOWED_CSS
   :type: frozenset[str]

   The CSS properties a style may set. Widened on purpose, one property at a time, as the apps need them.

The slide model
---------------

.. automodule:: claudia_creates.model
   :no-members:

An image object's ``image`` and ``imported`` are a :class:`claudia_core.ImageAsset` id and a
:class:`claudia_core.ImageImport`, shared with composes and computes; this app only places one on a slide and keeps
its proportions, exactly as it does for a shape with an ``aspect``.

.. autoclass:: claudia_creates.SlideModel
.. py:data:: claudia_creates.FIRST_SLIDE
   :type: str

   The id of the slide a new presentation has: ``s1``.

.. py:data:: claudia_creates.BASIC_LAYOUT
   :type: str

   The id of the layout every presentation has (E10.4, D1530): ``basic``, with no placeholder and nothing on it. It can
   be hidden, never removed.

``SlideObject`` is ``VisualObject[SlideAnchor]``: a shared :class:`~claudia_core.ObjectBody` and a
:class:`~claudia_core.SlideAnchor` (E10.16, D177). The anchor, the frame (:data:`~claudia_core.SLIDE_WIDTH` by
:data:`~claudia_core.SLIDE_HEIGHT`) and the slide records are claudia-core's, shared with computes (D1470); they are
re-exported here.

Commands
--------

.. automodule:: claudia_creates.commands
   :no-members:

.. autoclass:: claudia_creates.AddSlide
.. autoclass:: claudia_creates.RemoveSlide
.. autoclass:: claudia_creates.MoveSlide

The plan of a talk
------------------

What a talk is prepared with (D342, D343): speaker notes in Markdown, shown in the presenter view only, and the time
planned for each slide.

.. autoclass:: claudia_creates.SetSlideNotes
.. autoclass:: claudia_creates.SetSlideTime
.. autodata:: claudia_creates.MAX_NOTES_LENGTH
.. autodata:: claudia_creates.MAX_SLIDE_SECONDS
.. autoclass:: claudia_creates.SlideNotesChanged
.. autoclass:: claudia_creates.SlideTimeChanged

Layouts and templates
---------------------

.. automodule:: claudia_creates.layout_commands
   :no-members:

A slide follows a layout (E10.4, D1530); a layout holds ordinary objects, and an object on a slide that is bound to one
of its placeholders keeps a copy of its frame (D1531). The plans in ``claudia_creates.layout_plans`` return the
commands, with final values, for what people do with layouts.

.. autoclass:: claudia_creates.DefineLayout
.. autoclass:: claudia_creates.RemoveLayout
.. autoclass:: claudia_creates.RenameLayout
.. autoclass:: claudia_creates.HideLayout
.. autoclass:: claudia_creates.MoveLayout
.. autoclass:: claudia_creates.SetSlideLayout
.. autoclass:: claudia_creates.SetPlaceholder
.. autoclass:: claudia_creates.DescribeLayout
.. autoclass:: claudia_creates.model.SlideLayoutWas
.. autoclass:: claudia_creates.LayoutsChanged
.. autoclass:: claudia_creates.SlideLayoutChanged

Editing a layout (E10.27) changes every slide that follows it at once: a placeholder added or made gives each of them
an empty box, one taken away or made free frees their boxes (D1544), all in one step.

.. autofunction:: claudia_creates.layout_plans.add_placeholder
.. autofunction:: claudia_creates.layout_plans.mark_placeholder
.. autofunction:: claudia_creates.layout_plans.unmark_placeholder
.. autofunction:: claudia_creates.layout_plans.remove_from_layout
.. autofunction:: claudia_creates.layout_plans.copy_layout

A template is a presentation without slides, with a note of what it is (E10.4, E10.22, D1537, D1539).

.. autoclass:: claudia_creates.TemplateInfo
   :members:
.. autoclass:: claudia_creates.Template
.. autoclass:: claudia_creates.SetTemplate
.. autoclass:: claudia_creates.TemplateChanged
.. autoexception:: claudia_creates.TemplateRefused
.. autofunction:: claudia_creates.template.template_state
.. autofunction:: claudia_creates.template.check_template
.. autofunction:: claudia_creates.template.basic_template
.. autofunction:: claudia_creates.template.start_from_template
.. autofunction:: claudia_creates.template.plan_change_theme
.. autofunction:: claudia_creates.template.plan_change_template
.. autoclass:: claudia_creates.ChangePreview
.. autofunction:: claudia_creates.template.preview_change

Printing
--------

.. automodule:: claudia_creates.printing
   :no-members:

How a presentation prints (D917): slides one to a page or handouts, on a page set up as in composes; its language is
:class:`claudia_core.SetLanguage`'s.

.. autoclass:: claudia_creates.PrintSetup
.. autoexception:: claudia_creates.PrintSetupError
.. autodata:: claudia_creates.LAYOUTS
.. autoclass:: claudia_creates.SetPrintSetup
.. autoclass:: claudia_creates.PrintSetupChanged

Regions
-------

The object commands, the object region and the object events are shared by all three apps and are
documented in :doc:`claudia_core`:
:class:`~claudia_core.AddObject`, :class:`~claudia_core.RemoveObject`,
:class:`~claudia_core.MoveObject`, :class:`~claudia_core.ResizeObject`,
:class:`~claudia_core.RotateObject`, :class:`~claudia_core.SetText`, :class:`~claudia_core.SetSnap`, :class:`~claudia_core.DescribeObject`,
:class:`~claudia_core.DefineAsset`, :class:`~claudia_core.ForgetAsset`, :class:`~claudia_core.ObjectSet`; the event that tells a view about them is ``claudia_creates.ObjectsChanged``.

The words of a text box or a shape are the kernel's too: a :class:`~claudia_core.Paragraph` of
:class:`~claudia_core.Run` instances, started with ``claudia_creates.paragraph_for`` and put under another paragraph
style by :class:`~claudia_core.SetParagraphStyle`.

Two constants of the shape format are re-exported from the kernel: ``claudia_creates.BOX`` (``100``, the side in units
of the coordinate box a shape's outline is drawn in) and ``claudia_creates.FORMAT`` (``1``, the version a shape file
names in its ``format``).

State events
------------

What a view is told when a command changed the document; the server sends them as they are (``to_data``), except
``objects``, whose ``to_data_for(viewer)`` masks an image's import record for anyone but its importer.

.. autoclass:: claudia_creates.SlidesChanged
