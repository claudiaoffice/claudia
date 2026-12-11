"""Every method says what running it does to the document, its effect, in one field next to ``write`` (D2026, E11.12):
the server and the window decide from it what to check, instead of keeping lists of names."""

from pathlib import Path

import pytest

from claudia_creates import ShapeLibrary
from claudia_server.apps.composes.methods import composes_methods_with
from claudia_server.apps.computes.methods import computes_methods_with
from claudia_server.apps.creates.methods import creates_methods_with
from claudia_server.protocol import Effect, MethodTable, core_methods


@pytest.fixture(scope="module")
def apps(tmp_path_factory) -> dict[str, MethodTable]:
    library = ShapeLibrary.load([Path(tmp_path_factory.mktemp("shapes"))])
    return {
        "composes": composes_methods_with(library),
        "computes": computes_methods_with(library),
        "creates": creates_methods_with(library),
    }


def test_the_effects_are_the_eight_of_the_decision():
    assert {effect.value for effect in Effect} == {
        "read",
        "view",
        "command",
        "print",
        "history",
        "shared",
        "people",
        "private",
    }


def test_a_method_that_declares_no_effect_does_not_register():
    with pytest.raises(TypeError):
        MethodTable().method("undeclared")  # type: ignore[call-arg]  # (what the test is about)


def test_the_table_says_what_effect_a_method_has():
    assert core_methods.effect_of("undo") is Effect.HISTORY
    assert core_methods.effect_of("ping") is Effect.READ
    assert core_methods.effect_of("no such method") is None


def test_the_effect_is_described_next_to_write(apps):
    methods = apps["composes"].describe()["methods"]
    assert methods["undo"]["effect"] == "history"
    assert methods["chat"]["effect"] == "shared"
    assert methods["change_role"]["effect"] == "people"
    assert methods["scrapbook_jot"]["effect"] == "private"
    assert methods["add_paragraphs"]["effect"] == "command"


def test_every_method_that_is_based_on_a_revision_adds_a_command(apps):
    """A request that carries ``base`` (D1432) adds a command; one that belongs to printing is still a command."""
    for app, table in apps.items():
        for name, method in table.describe()["methods"].items():
            if any(param["name"] == "base" for param in method["params"]):
                assert method["effect"] in {"command", "print"}, (app, name)


def test_a_view_is_read_by_anybody_who_may_look(apps):
    """What a view of the document is built from never needs a role that writes: a viewer's window reads it too."""
    for app, table in apps.items():
        for name, method in table.describe()["methods"].items():
            if method["effect"] == "view":
                assert not method["write"], (app, name)


def test_the_print_preview_may_still_set_up_the_page(apps):
    """The changes that belong to printing (D1762) are the ones the preview lets through."""
    printing = {
        name
        for table in apps.values()
        for name, method in table.describe()["methods"].items()
        if method["effect"] == "print"
    }
    assert printing == {"set_page", "set_print_page", "set_sheet_print", "set_print_setup", "set_language"}
