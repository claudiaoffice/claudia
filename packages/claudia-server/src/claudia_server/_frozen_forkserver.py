"""Loaded last by the forkserver of document processes (``document_process.FREEZE``, D1880): moves everything loaded
so far out of the garbage collector's sight, so that a collection in a document process does not write to the pages it
shares with the forkserver, and so does not make them its own.

Importing it is all it does, because a module name is the only thing a forkserver can be asked to load. Nothing else
imports it.
"""

import gc

gc.collect()  # what is garbage now would otherwise stay frozen for good
gc.freeze()
