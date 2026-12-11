"""What the server knows of one app, declared once in the app's package (E11.13, AR-10, CODE-28).

A spec names its app's parts (the document model, the method table, the ai's lens and stand-in, the heavy-formula
dispatcher) as ``"module:name"`` and imports none of them: the hub reads a document's spec while a text's process must
not load computes (#705). Each part is loaded when it is first asked for."""

from __future__ import annotations

import importlib
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from claudia_creates import ShapeLibrary

    from ..ai import Engine
    from ..lens import Lens
    from ..protocol import MethodTable


def load(ref: str) -> Any:
    """The object ``ref`` names, as ``"module:name"``."""
    module, _, name = ref.partition(":")
    return getattr(importlib.import_module(module), name)


@dataclass(frozen=True)
class AiRights:
    """What the ai may ask for in an app's documents: editing methods only (SEC-10).

    ``writes`` is the allow-list, checked at dispatch whoever answers (a language model or the scripted stand-in);
    talking is what the ai's answer is for, and who may enter a document, what is kept as a checkpoint or who holds a
    lock are decisions of people. ``proposes`` is what it may write for a person who chose *propose* (D262).
    ``not_told`` are methods of the allow-list a language model is not told about: they take character offsets,
    which a model cannot count (D681); the stand-in uses them."""

    writes: tuple[str, ...] = ()
    proposes: tuple[str, ...] = ()
    not_told: tuple[str, ...] = ()


@dataclass(frozen=True)
class AppSpec:
    """One app of the suite, as the server hosts it.

    ``model`` is its document model, ``methods`` the method table of its documents with the built-in shapes and
    ``methods_with`` what builds the table for a server's own shape library. ``formats`` are the two office formats
    its documents are read from and written to: Office Open XML's and OpenDocument's. ``lens`` is how a language model
    is shown its documents (none: no model-driven ai), ``stand_in`` the engine that answers without a model (none: no
    ai without a model) and ``ai`` what either may write. ``heavy_dispatch`` runs its heavy formulas in the
    document's worker (D1884); ``wears_glasses`` says a person can read its words through glasses (E17.6);
    ``shape_folders`` says the server's ``--shapes`` folders are for it."""

    name: str
    model: str
    methods: str
    methods_with: str
    formats: tuple[str, str]
    lens: str | None = None
    stand_in: str | None = None
    ai: AiRights = AiRights()
    heavy_dispatch: str | None = None
    wears_glasses: bool = False
    shape_folders: bool = False

    def method_table(self, shapes: ShapeLibrary | None = None) -> MethodTable:
        """The method table of its documents: with the built-in shapes, or with ``shapes``."""
        return load(self.methods) if shapes is None else load(self.methods_with)(shapes)

    def lens_of(self) -> Lens | None:
        """How a language model is shown its documents, or ``None``."""
        return None if self.lens is None else load(self.lens)()

    def stand_in_engine(self) -> Engine | None:
        """A new engine that answers without a language model, or ``None``."""
        return None if self.stand_in is None else load(self.stand_in)()


__all__ = ["AiRights", "AppSpec", "load"]
