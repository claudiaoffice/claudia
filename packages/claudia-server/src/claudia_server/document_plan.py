"""What a document process is given when it starts (E3.15 S3, Q6 of #707): a plan it can be pickled with, and the hub
it builds from it.

The main process keeps everything a server shares (its settings, its fonts, the AI's providers, the administrators);
a document process gets a copy of what its document needs of them and rebuilds the rest itself, which is cheap: the
store of its app's folder, the app's methods, the renderers of containers. What changes while the server runs is sent
again (:class:`Shared`), and what only the main process can do is a call to it (``document_calls``).
"""

from __future__ import annotations

import importlib
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .protocol import Limits
from .server_settings import JobSettings, WritingSettings

if TYPE_CHECKING:
    from claudia_core import DocumentModel
    from claudia_creates import ShapeLibrary
    from claudia_document_file import KdfParams

    from .auth import UserDirectory
    from .containers import RenderDesk
    from .hub import DocumentProvider

#: A store of sealed (encrypted) documents, ``--dir``.
SEALED = "sealed"
#: A store of plain files, ``--plain-dir``.
PLAIN = "plain"


def model_spec(model: type[DocumentModel]) -> str:
    """How a plan names a document model: ``module:Class``, as ``suite.APP_MODELS`` does."""
    return f"{model.__module__}:{model.__qualname__}"


def load_model_spec(spec: str) -> type[DocumentModel]:
    """The document model a plan names (see :func:`model_spec`)."""
    module, _, name = spec.partition(":")
    return getattr(importlib.import_module(module), name)


@dataclass(frozen=True)
class RenderPlan:
    """How the server makes containers (D395), for a document process to make its own renderers the same way: the
    server's state folder, the folder of plugin manifests, and the programs registered as tools now."""

    state_dir: Path
    plugins_dir: Path
    tools: dict[str, object] = field(default_factory=dict)


@dataclass
class Shared:
    """What a document process holds of the server's own, and is sent again when it changes: the font catalogue (what
    fonts the server has, D1043), whether the server takes fonts from a document and by which name it calls itself
    (D1057, D1060), whether and how it gets fonts from font sources (D1802; ``None``: it has no
    getter), and who answers ``@ai`` (``ai``: the
    state of the server's ``ProviderDesk``, ``None`` while the app has no ai)."""

    catalogue: Any = None
    takes_fonts: bool = False
    server_name: str | None = None
    getting: dict | None = None
    ai: dict | None = None
    tools: dict[str, object] = field(default_factory=dict)
    jobs: JobSettings = field(default_factory=JobSettings)  # how heavy jobs run (D1882): every executor's
    #: The language packages the glasses read with (E17.6): their folder and the detectors' (``None``: none), and the
    #: writing settings, which say which detector reads (D1856). Where processes are forked the forkserver has read the
    #: packages already (``_shared_languages``); otherwise the process reads them when its glasses first read.
    languages: str | None = None
    detectors: str | None = None
    writing: WritingSettings = field(default_factory=WritingSettings)


@dataclass(frozen=True)
class DocumentPlan:
    """Everything a document process needs to host one document of ``app`` (see the module docstring).

    ``store`` is :data:`SEALED` or :data:`PLAIN` (a server that keeps its documents in memory has no document processes,
    Q1 of #707), ``folder`` the app's folder of them, ``kdf`` the cost of hashing for a document made in this process
    (D1267), ``memory`` the most address space the process may take, in bytes (``0``: no limit; D1886);
    ``workers_from_server`` whether the main process starts its workers from the server's forkserver (D1966: where the
    process was forked from it) instead of the process spawning its own. The rest are the hub's options as the main
    process has them."""

    app: str
    model: str
    store: str
    folder: Path
    kdf: KdfParams | None = None
    limits: Limits = field(default_factory=Limits)
    allow_create: bool = True
    max_connections: int = 50
    idle_unload: float = 120.0
    edit_timeout: float = 300.0
    sweep_interval: float = 1.0
    import_memory: int | None = None
    shapes: ShapeLibrary | None = None
    render: RenderPlan | None = None
    shared: Shared = field(default_factory=Shared)
    memory: int = 0
    workers_from_server: bool = False

    def storage(self) -> tuple[DocumentProvider, UserDirectory]:
        """The store of the app's documents and their people, as the main process made it (``cli._storage``)."""
        model = load_model_spec(self.model)
        if self.store == SEALED:
            from .sealed import SealedDocuments  # noqa: PLC0415 - only a sealed server loads it

            sealed = SealedDocuments(self.folder, model, kdf=self.kdf)
            return sealed, sealed
        if self.store == PLAIN:
            from .filestore import FileDirectory, FileProvider  # noqa: PLC0415 - only a plain server loads it

            return FileProvider(self.folder, model), FileDirectory(self.folder)
        raise ValueError(f"a document process keeps its document in a folder, not in {self.store!r}")

    def renderings(self, shared: Shared) -> RenderDesk | None:
        """The renderers of containers, made as ``cli._renderings`` makes them when they are first used (a document
        loads them only when it makes a picture, round 2 of the import diet); the tools are those of ``shared``, which
        the main process sends again when an administrator changes them."""
        if self.render is None:
            return None
        return _Later(lambda: self._make_renderings(shared))  # type: ignore[return-value]

    def _make_renderings(self, shared: Shared) -> RenderDesk:
        assert self.render is not None
        from claudia_render import RenderService, ToolRegistry, builtin_registry  # noqa: PLC0415 - loads renderers

        from .containers import RenderDesk, RenderRecipe  # noqa: PLC0415
        from .rasterise import svg_rasteriser  # noqa: PLC0415

        work = self.render.state_dir / "render"
        registry = builtin_registry(lambda: shared.catalogue, work / "plugins")
        registry.load_directory(self.render.plugins_dir, work / "plugins")
        # A sealed document's pictures show what it says: none is kept on disk (SEC-42).
        service = RenderService(registry, ToolRegistry(lambda: shared.tools), work, keep_results=self.store != SEALED)
        draw = shared.tools.get("rsvg_convert")
        program = draw.get("path") if isinstance(draw, dict) else draw
        plan = self.render

        def recipe() -> RenderRecipe:  # how the document's worker makes the pictures (D1968), as shared is now
            return RenderRecipe(
                plan.state_dir,
                plan.plugins_dir,
                dict(shared.tools),
                shared.catalogue,
                keep_results=service.keeps_results,
            )

        return RenderDesk(service, svg_rasteriser(program), recipe=recipe)  # type: ignore[arg-type]


class _Later:
    """Stands for what ``make`` makes, and makes it when it is first used."""

    def __init__(self, make: Any):
        self._make = make
        self._made: Any = None

    def __getattr__(self, name: str) -> Any:  # noqa: ANN401 - whatever the thing made has
        if self._made is None:
            self._made = self._make()
        return getattr(self._made, name)


#: The most documents a document process's hub may hold: one. Making a document is checked against the server's
#: ``max_documents`` in the main process, which knows every app's documents (``Room``), before it is asked for.
NO_ROOM_CHECK = sys.maxsize
