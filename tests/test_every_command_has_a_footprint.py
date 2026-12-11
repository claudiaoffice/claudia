"""Every command a document can hold declares its footprint (D2261): what it writes and what it needs. Without one, an
undo could not tell whether it overwrites a colleague's work (D46), so a new kind of command must say it."""

import inspect

import pytest

from claudia_composes.model import TextModel
from claudia_computes.model import WorkbookModel
from claudia_core import Command
from claudia_creates.model import SlideModel

MODELS = (TextModel, WorkbookModel, SlideModel)


def kinds_without_a_footprint(model) -> list[str]:
    """The kinds the model's registry knows whose class leaves ``footprint`` to the abstract one of ``Command``."""
    classes = model.registry._classes  # noqa: SLF001  (the registry lists no other way to every kind it knows)
    return sorted(
        kind for kind, cls in classes.items() if inspect.isabstract(cls) or cls.footprint is Command.footprint
    )


@pytest.mark.must_not_break("E1.22")
@pytest.mark.parametrize("model", MODELS, ids=lambda m: m.app)
def test_every_kind_of_command_declares_its_footprint(model):
    """The key risk of E1.22: a new kind of command that names no footprint, so an undo across it cannot tell whether
    it overwrites a colleague's work."""
    assert kinds_without_a_footprint(model) == []


def test_the_registries_know_the_commands_of_the_kernel_and_of_the_app():
    for model in MODELS:
        kinds = model.registry._classes  # noqa: SLF001
        assert "core.SetText" in kinds and any(kind.startswith(f"{model.app}.") for kind in kinds)
