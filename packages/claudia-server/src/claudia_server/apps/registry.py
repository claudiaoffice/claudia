"""Which methods a document offers, and which ai works in it, by the app it belongs to."""

from __future__ import annotations

from collections.abc import Callable

from claudia_ai import ModelRunner
from claudia_core import DocumentModel
from claudia_creates import ShapeLibrary

from ..ai import Ai
from ..ai_desk import ProviderDesk
from ..ai_guidance import load_guidance
from ..ai_router import AiRouter, ModelParts
from ..model_engine import Budget, ModelEngine, tools_of
from ..protocol import MethodTable, core_methods
from . import APPS, spec_of
from .spec import AiRights


def methods_for(model_cls: type[DocumentModel], *, shapes: ShapeLibrary | None = None) -> MethodTable:
    """The method table for documents of this model: the app's own when there is one, else the core's.

    ``shapes`` is the library of outlines a server offers for slides and texts (a workbook's slides too); by default
    they get the built-in shapes."""
    spec = spec_of(model_cls.app)
    return core_methods if spec is None else spec.method_table(shapes)


def _rights(model_cls: type[DocumentModel]) -> AiRights:
    """What the AI may write in ``model_cls``'s app: nothing in an app the suite does not have."""
    spec = spec_of(model_cls.app)
    return AiRights() if spec is None else spec.ai


def stand_in_ai_for(model_cls: type[DocumentModel]) -> Callable[[], Ai] | None:
    """Makes the scripted stand-in ai for the apps that have one (workbooks, texts; for presentations one that says
    there is no model, D265); ``None`` for the others.

    Bound by the same allow-list as a model-driven ai (``AppSpec.ai``, SEC-10): the stand-in is a trusted script
    today, but the guarantee a person is shown must not depend on which engine happens to answer."""
    spec = spec_of(model_cls.app)
    engine = None if spec is None else spec.stand_in_engine()
    if engine is None:
        return None
    rights = _rights(model_cls)
    return lambda: Ai(engine, allowed_methods=rights.writes, propose_methods=rights.proposes)


def _model_parts(model_cls: type[DocumentModel], budget: Budget | None) -> ModelParts | None:
    """What a language model needs to work in ``model_cls``'s app; ``None`` for the apps that have no lens (yet)."""
    spec = spec_of(model_cls.app)
    lens = None if spec is None else spec.lens_of()
    if spec is None or lens is None:
        return None
    table = methods_for(model_cls)
    told = [name for name in spec.ai.writes if name not in spec.ai.not_told]
    tools = (*tools_of(table, lens.look_methods, kind="look"), *tools_of(table, told))
    return ModelParts(lens, tools, budget or Budget(), load_guidance(model_cls))


def has_lens(model_cls: type[DocumentModel]) -> bool:
    """Can a language model work in ``model_cls``'s app?"""
    spec = spec_of(model_cls.app)
    return spec is not None and spec.lens is not None


def model_ai_for(
    model_cls: type[DocumentModel], runner: ModelRunner, *, max_waiting: int = 4, budget: Budget | None = None
) -> Callable[[], Ai] | None:
    """Makes the ai of a document, asking a language model, for the apps that have a lens (workbooks, texts,
    presentations); ``None`` for the others.

    The ai of every document shares the one ``runner``: one model for the server. ``max_waiting`` questions of a
    document may wait behind the one being answered; ``budget`` is what one question may cost (rounds, requests)."""
    parts = _model_parts(model_cls, budget)
    if parts is None:
        return None
    rights = _rights(model_cls)
    return lambda: Ai(
        ModelEngine(runner, parts.tools, parts.lens, budget=parts.budget, guidance=parts.guidance),
        max_waiting=max_waiting,
        allowed_methods=rights.writes,
        propose_methods=rights.proposes,
    )


def routed_ai_for(
    model_cls: type[DocumentModel], desk: ProviderDesk, *, max_waiting: int = 4, budget: Budget | None = None
) -> Callable[[], Ai] | None:
    """Makes the ai of a document, whose answerer is chosen for each question by ``desk`` (E7.11): the scripted
    stand-in, the local model or Claude, whichever the administrator set and the document's owners allow. ``None`` for
    an app that has neither a stand-in nor a lens.

    The same guarantee as the two factories above: whoever answers is bound by the app's allow-list (SEC-10)."""
    spec = spec_of(model_cls.app)
    parts = _model_parts(model_cls, budget)
    if spec is None or (spec.stand_in is None and parts is None):
        return None
    rights = spec.ai
    return lambda: Ai(
        AiRouter(desk, spec.stand_in_engine(), parts),
        max_waiting=max_waiting,
        allowed_methods=rights.writes,
        propose_methods=rights.proposes,
    )


def _build_every_table() -> None:
    """Every document process needs its app's table, and the forkserver loads this module once for all of them
    (``document_process.SERVER_MODULES``): so importing it builds every app's table. Reading the specs loads none."""
    for spec in APPS.values():
        spec.method_table()


_build_every_table()
