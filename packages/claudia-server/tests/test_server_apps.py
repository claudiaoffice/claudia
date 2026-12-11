"""Which method table and which stand-in ai a model gets."""

import ast
import asyncio
from pathlib import Path

import pytest
from test_server_ai import ANN, Person

import claudia_server
from claudia_composes import TextModel
from claudia_computes import WorkbookModel
from claudia_core.testing import ListModel
from claudia_creates import ShapeLibrary, SlideModel
from claudia_server.apps import APPS, AiRights, spec_of
from claudia_server.apps.composes.methods import composes_methods
from claudia_server.apps.composes.spec import TABLE_METHODS
from claudia_server.apps.composes.standin import TextEngine
from claudia_server.apps.computes.methods import computes_methods
from claudia_server.apps.computes.standin import ScriptedEngine
from claudia_server.apps.creates.methods import creates_methods
from claudia_server.apps.creates.standin import NO_MODEL
from claudia_server.apps.registry import methods_for, model_ai_for, stand_in_ai_for
from claudia_server.apps.spec import load
from claudia_server.cli import load_model
from claudia_server.formats import FORMAT_APPS
from claudia_server.hub import Hub, MemoryProvider
from claudia_server.protocol import Limits, core_methods
from claudia_server.suite import APP_MODELS


def test_each_app_gets_its_own_methods_and_unknown_apps_get_the_core():
    assert methods_for(WorkbookModel) is computes_methods
    assert methods_for(TextModel) is composes_methods
    assert methods_for(ListModel) is core_methods


def test_workbooks_and_texts_get_their_own_stand_in_and_others_none():
    assert stand_in_ai_for(ListModel) is None
    engines = {type(stand_in_ai_for(m)().engine) for m in (WorkbookModel, TextModel)}
    assert engines == {ScriptedEngine, TextEngine}


def test_presentations_get_their_methods_and_a_server_can_bring_its_own_shapes(tmp_path):
    assert methods_for(SlideModel) is creates_methods
    (tmp_path / "bar.json").write_text(
        '{"format": 1, "id": "bar", "name": "Bar", "path": "M0 0 L100 0 L100 100 L0 100 Z"}'
    )
    custom = methods_for(SlideModel, shapes=ShapeLibrary.load([tmp_path]))
    assert custom is not creates_methods and "add_object" in custom.names()
    workbooks = methods_for(WorkbookModel, shapes=ShapeLibrary.load([tmp_path]))
    assert workbooks is not computes_methods and "add_object" in workbooks.names(), "a workbook's slides have shapes"


def test_a_presentation_has_the_model_driven_ai_and_without_a_model_one_that_says_so():
    """D265 (supersedes D85): creates' AI is model-driven; with no model, `@ai` is answered that there is none."""
    assert model_ai_for(SlideModel, runner=None) is not None

    async def ask_without_a_model():
        hosted = await Hub(MemoryProvider(SlideModel), methods=creates_methods).open("deck", create=True)
        stand_in_ai_for(SlideModel)().attach(hosted)
        ann = Person(hosted, ANN)
        ann.request("chat", {"text": "@ai make a title slide"})
        await hosted.ai.idle()
        return ann.said()

    assert asyncio.run(ask_without_a_model()) == [NO_MODEL]  # what it says, not which class says it


# ---------------------------------------------------------------------------- one AppSpec per app (E11.13, AR-10)
APP_NAMES = ("computes", "composes", "creates")


def test_each_app_declares_one_spec_whose_model_belongs_to_it():
    assert tuple(APPS) == APP_NAMES, "computes first: the old address makes a workbook (D431)"
    for name, spec in APPS.items():
        assert spec.name == name
        assert load_model(spec.model).app == name


def test_the_suite_hosts_the_apps_the_specs_declare():
    assert {name: spec.model for name, spec in APPS.items()} == APP_MODELS


def test_each_office_format_belongs_to_the_one_app_that_declares_it():
    declared = [fmt for spec in APPS.values() for fmt in spec.formats]
    assert len(declared) == len(set(declared)) == 6
    assert {fmt: spec.name for spec in APPS.values() for fmt in spec.formats} == FORMAT_APPS


def test_an_app_the_server_does_not_know_has_no_spec_and_gets_the_core():
    assert spec_of(ListModel.app) is None
    assert methods_for(ListModel) is core_methods


@pytest.mark.parametrize("name", APP_NAMES)
def test_what_the_ai_may_ask_for_is_offered_by_its_app(name):
    """An allow-list naming a method the app does not have would promise a person something nobody checks."""
    spec = APPS[name]
    offered = methods_for(load_model(spec.model)).names()
    assert set(spec.ai.writes) <= offered
    assert set(spec.ai.proposes) <= set(spec.ai.writes)
    assert set(spec.ai.not_told) <= set(spec.ai.writes)


#: What the ai may write in each app's documents, as a server gives it (SEC-10): pinned here, so that a change to a
#: spec's allow-list is a change of this test too, never a side effect.
AS_DEPLOYED = {
    "computes": AiRights(writes=("set_cells", "add_sheet", "structure", "resize_lines", "search_replace")),
    "composes": AiRights(
        writes=(
            "propose",
            "replace_text",
            "set_style",
            "propose_words",
            "replace_words",
            "add_paragraphs",
            *TABLE_METHODS,
        ),
        proposes=("propose", "propose_words"),
        not_told=("propose", "replace_text"),
    ),
    "creates": AiRights(
        writes=(
            "add_slide",
            "set_slide_notes",
            "add_object",
            "set_text",
            "set_paragraph_style",
            "move_object",
            "resize_object",
            "remove_object",
        ),
    ),
}


def test_what_the_ai_may_write_in_each_app_is_as_deployed():
    assert {name: spec.ai for name, spec in APPS.items()} == AS_DEPLOYED


@pytest.mark.parametrize("name", APP_NAMES)
def test_a_server_with_its_own_shapes_offers_the_same_methods_described_the_same_way(name, tmp_path):
    """An app's table is built one way (AR-24): with a server's shape library it is the table with the built-in
    shapes, method for method, word for word."""
    (tmp_path / "bar.json").write_text(
        '{"format": 1, "id": "bar", "name": "Bar", "path": "M0 0 L100 0 L100 100 L0 100 Z"}'
    )
    spec = APPS[name]
    own = spec.method_table(ShapeLibrary.load([tmp_path]))
    assert own is not spec.method_table()
    assert own.describe(Limits()) == spec.method_table().describe(Limits())


@pytest.mark.parametrize("name", APP_NAMES)
def test_every_part_a_spec_names_is_there(name):
    """A spec names its parts as text (so that reading it loads no app): a misspelt one would fail only when a
    document first needed it."""
    spec = APPS[name]
    for ref in (spec.model, spec.methods, spec.methods_with, spec.lens, spec.stand_in, spec.heavy_dispatch):
        if ref is not None:
            assert load(ref) is not None, ref
    assert spec.lens_of() is not None and spec.stand_in_engine() is not None


def test_only_a_workbook_runs_heavy_formulas_and_only_a_text_wears_glasses():
    assert [name for name, spec in APPS.items() if spec.heavy_dispatch] == ["computes"]
    assert [name for name, spec in APPS.items() if spec.wears_glasses] == ["composes"]


def test_no_module_of_the_server_outside_the_apps_branches_on_or_keys_by_an_app_name():
    """CODE-28: a fact of one app lives in its package; elsewhere the server asks the app's spec."""
    package = Path(claudia_server.__file__).parent
    found = []
    for path in sorted(package.rglob("*.py")):
        if "apps" in path.relative_to(package).parts:
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            named = _app_names_in(node)
            found += [f"{path.relative_to(package)}:{node.lineno} {name}" for name in named]
    assert found == []


#: The classes of the apps' document models, by the name a module imports them as.
MODEL_CLASSES = {spec.model.partition(":")[2] for spec in APPS.values()}


def _app_names_in(node: ast.AST) -> list[str]:
    """The apps ``node`` names: an app's name it compares with, matches or keys a dict literal by (alone or in a tuple,
    list or set), or a particular app's model's ``app``."""
    if isinstance(node, ast.Attribute) and node.attr == "app" and isinstance(node.value, ast.Name):
        return [f"{node.value.id}.app"] if node.value.id in MODEL_CLASSES else []
    if isinstance(node, ast.Compare):
        parts = [node.left, *node.comparators]
    elif isinstance(node, ast.Dict):
        parts = [key for key in node.keys if key is not None]
    elif isinstance(node, ast.MatchValue):
        parts = [node.value]
    else:
        return []
    parts += [element for part in parts if isinstance(part, (ast.Tuple, ast.List, ast.Set)) for element in part.elts]
    return [part.value for part in parts if isinstance(part, ast.Constant) and part.value in APP_NAMES]
