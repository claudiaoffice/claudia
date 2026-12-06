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
.. autoclass:: claudia_language.Letters
   :members:
.. autoclass:: claudia_language.Notice
   :members:

Which language each word is in
------------------------------

The language detector (E17.2, D1843, D1848, D1856): :func:`~claudia_language.read_words` splits a text and asks a
detector for the language of each word. ``claudia`` is the first detector; ``stated``, ``dictionary`` and ``letters``
are simple ones to measure it against; another is a class in a ``.py`` file of the server's detectors folder. The test
bench scores them all on the same sentences: ``python -m claudia_language bench LANGUAGES [--detectors DIR]``.

.. autofunction:: claudia_language.read_words
.. autoclass:: claudia_language.Stated
   :members:
.. autoclass:: claudia_language.Detection
   :members:
.. autoclass:: claudia_language.WordLanguage
   :members:
.. autodata:: claudia_language.NO_LANGUAGE
.. autoclass:: claudia_language.Detector
   :members:
.. autofunction:: claudia_language.builtin_detectors
.. autofunction:: claudia_language.load_detectors
.. autoclass:: claudia_language.ClaudiaDetector
   :members:
.. autoclass:: claudia_language.Weights
   :members:
