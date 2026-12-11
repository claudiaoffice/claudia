"""The apps' own part of the server (CODE-29): one package each for computes, composes and creates, with its method
table (``methods``), its search, the ai's lens on its documents and its scripted stand-in; and ``registry``, which says
which of them a document of each app gets. What every app shares (the wire, objects, styles, names) stays in
``claudia_server`` itself. Importing one app loads neither of the others."""
