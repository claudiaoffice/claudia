claudia-fonts API reference
===========================

.. module:: claudia_fonts

The public API is exactly what ``claudia_fonts.__all__`` lists (see :doc:`../versioning`). The package is the single
source of truth for fonts on a server: the typesetting engine and the browsers get the same bytes from one catalogue.

Collections
-----------

.. autodata:: claudia_fonts.COLLECTION_FILE
.. autoexception:: claudia_fonts.RecordError
.. autoclass:: claudia_fonts.CollectionRecord
   :members:
.. autoclass:: claudia_fonts.Collection
   :members:
.. autodata:: claudia_fonts.MayGo
.. autodata:: claudia_fonts.MAY_GO

Adding fonts
------------

Server settings ▸ Fonts ▸ Add fonts… (E3.13 f, D1041): check first, then add.

.. automodule:: claudia_fonts.adding
   :no-index:
.. autoexception:: claudia_fonts.AddRefused
.. autoclass:: claudia_fonts.FileCheck
   :members:
.. autofunction:: claudia_fonts.check_files
.. autofunction:: claudia_fonts.add_collection
.. autofunction:: claudia_fonts.rename_collection
.. autofunction:: claudia_fonts.remove_collection
.. autofunction:: claudia_fonts.clear_unfinished
.. autodata:: claudia_fonts.adding.MAX_FILES
.. autodata:: claudia_fonts.adding.MAX_BYTES

Fonts that come with Windows or Office
--------------------------------------

A document may keep them; no server may take them (D1806, CODE-148).

.. automodule:: claudia_fonts.windows
   :no-index:
.. autofunction:: claudia_fonts.comes_with_windows
.. autofunction:: claudia_fonts.windows_family
.. autodata:: claudia_fonts.COMES_WITH_WINDOWS

Fonts
-----

.. autoexception:: claudia_fonts.FontProblem
.. autoclass:: claudia_fonts.FontFile
   :members:
.. autoclass:: claudia_fonts.Axis
   :members:
.. autofunction:: claudia_fonts.read_font
.. autofunction:: claudia_fonts.read_font_data
.. autofunction:: claudia_fonts.embedding_rights

The catalogue
-------------

.. autodata:: claudia_fonts.DEFAULT_SUBSTITUTIONS
.. autoclass:: claudia_fonts.Problem
.. autoclass:: claudia_fonts.Resolution
.. autoclass:: claudia_fonts.Catalogue
   :members:

For browsers
------------

.. autoexception:: claudia_fonts.NotServable
.. autoclass:: claudia_fonts.WebFontCache
   :members:
.. autofunction:: claudia_fonts.font_face_css

For the typesetting engine
--------------------------

.. autoclass:: claudia_fonts.JobFonts
.. autofunction:: claudia_fonts.write_fontconfig

Font sources
------------

The list of font sources that ships with Claudia (``sources.lock.json``, D1807), and getting a family from one: each
source is got and checked the way it provides its fonts (a git tree, a release archive).

.. autoclass:: claudia_fonts.FontSources
   :members:
.. autoclass:: claudia_fonts.FontSource
   :members:
.. autoclass:: claudia_fonts.SourceFamily
   :members:
.. autoclass:: claudia_fonts.SourceFile
.. autoexception:: claudia_fonts.GetRefused
   :members: UNREACHABLE, NOT_EXPECTED, TOO_LARGE
.. autofunction:: claudia_fonts.get_family
.. autofunction:: claudia_fonts.linked_families
.. autodata:: claudia_fonts.MAX_FAMILY_BYTES
.. autodata:: claudia_fonts.MAX_FILE_BYTES
.. autodata:: claudia_fonts.Download

A font source's ``delivery`` is one of these, each with the same interface; the server knows none of them.

.. autoclass:: claudia_fonts.sources.family.Delivery
   :members:

The starter set
---------------

A pinned set of open fonts an operator fetches once (``python -m claudia_fonts fetch DIR``), each file checked by its
SHA-256 against ``starter.lock.json`` (D905); Selawik is taken out of its release archive, which is checked by its
SHA-256 first (D1807). ``LockedFile`` and ``FetchError`` are
:class:`claudia_file_writer.PinnedFile` and :class:`claudia_file_writer.FetchError` (D701), which fetch the
hyphenation patterns as well.

.. autofunction:: claudia_fonts.fetch
.. autofunction:: claudia_fonts.read_lock
.. autofunction:: claudia_fonts.collection_folders
.. autoclass:: claudia_fonts.LockedCollection

Further names
-------------

The rest of what ``claudia_fonts.__all__`` lists, by the module that defines it.

.. rubric:: ``claudia_fonts.catalogue``

.. autodata:: claudia_fonts.CLOSENESS
.. autodata:: claudia_fonts.DEFAULT_GENERICS
.. autodata:: claudia_fonts.Closeness

.. rubric:: ``claudia_fonts.starter``

.. autofunction:: claudia_fonts.builtin_folder

.. rubric:: ``claudia_fonts.webfonts``

.. autofunction:: claudia_fonts.to_woff2
