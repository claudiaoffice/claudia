claudia-language API reference
==============================

.. module:: claudia_language

The public API is exactly what ``claudia_language.__all__`` lists (see :doc:`../versioning`). The language packages the
writing tools read (E17.9, D1846, D1852): a language is a folder the server's administrator installs, and code reaches
it only through the parts below, which all answer offline.

The packages of a server
------------------------

.. autofunction:: claudia_language.read_languages
.. autoclass:: claudia_language.Languages
   :members:
.. autofunction:: claudia_language.read_package
.. autoclass:: claudia_language.LanguagePackage
   :members:
.. autodata:: claudia_language.PACKAGE_FORMAT
.. autoexception:: claudia_language.PackageError

The parts of a package
----------------------

.. autoclass:: claudia_language.Dictionary
   :members:
.. autoclass:: claudia_language.Thesaurus
   :members:
.. autoclass:: claudia_language.Sense
   :members:
.. autoclass:: claudia_language.Splitter
   :members:
.. autoclass:: claudia_language.Segment
   :members:
.. autoclass:: claudia_language.Frequencies
   :members:
.. autoclass:: claudia_language.WordLists
   :members:
.. autoclass:: claudia_language.Notice
   :members:
