"""No two entries of one app's menus share a key (UX-35, D360): a key does one thing in an app, on every platform.

The workbook's "Key clash" column flags a clash for the owner, but no test held the definition to it, and a key given
through a helper (Insert ▸ Typst's ``one(...)``) is easy to miss when choosing a new one: E10.27 took
Ctrl+Shift+Alt+Y for New Layout…, which only trying the key in the app showed to be Typst's. The same entry in a menu
and in a context menu is one action and one key, so it is counted once; two apps may give one key to different
entries.
"""

from __future__ import annotations

import re
import sys
from collections import defaultdict
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "clients" / "contract" / "src"))

from claudia_menus import manifest  # noqa: E402
from claudia_menus.manifest import Action, Keys  # noqa: E402

APPS = ("computes", "composes", "creates")

#: Entries that share a key on purpose, by app: the view handles the key where it is pressed, and what is selected
#: says which of them it is (computes: Delete takes a selected object away, or clears the selected cells).
SHARED_ON_PURPOSE: dict[str, set[frozenset[str]]] = {
    "computes": {frozenset({"edit.delete", "edit.clear"})},
}


def chord(accel: str) -> tuple[frozenset[str], str]:
    """A key in GTK's notation as its modifiers and its key, so that ``<Primary><Alt><Shift>y`` and
    ``<Primary><Shift><Alt>Y`` are the same key."""
    return frozenset(m.lower() for m in re.findall(r"<(\w+)>", accel)), re.sub(r"<\w+>", "", accel).lower()


def clashes(actions: tuple[Action, ...], app: str) -> list[tuple[str, str, list[str]]]:
    """The keys more than one entry has, on Linux, Windows and the web (``default``) and on macOS (its own key, else
    the default), but those shared on purpose."""
    found = []
    for platform in ("default", "macos"):
        holders: dict[tuple[frozenset[str], str], list[str]] = defaultdict(list)
        written: dict[tuple[frozenset[str], str], str] = {}
        for action in actions:
            key = action.keys.default if platform == "default" else (action.keys.macos or action.keys.default)
            if key:
                holders[chord(key)].append(action.id)
                written.setdefault(chord(key), key)
        shared = SHARED_ON_PURPOSE.get(app, set())
        found += [
            (platform, written[key], ids)
            for key, ids in holders.items()
            if len(ids) > 1 and frozenset(ids) not in shared
        ]
    return found


@pytest.mark.parametrize("app", APPS)
def test_no_two_entries_of_an_app_share_a_key(app: str) -> None:
    """The key risk: a new entry's key silently takes over, or is taken by, an entry that has it already."""
    found = clashes(manifest.for_app(app).actions, app)
    assert not found, f"{app}: one key, several entries: " + "; ".join(
        f"{key} ({platform}): {', '.join(ids)}" for platform, key, ids in found
    )


def test_a_clash_is_found_whatever_the_order_and_case_of_the_modifiers() -> None:
    """New Layout… on Insert ▸ Typst's key, written the other way round, is the clash of E10.27."""
    typst = Action("insert.container.typst", "Typst", manifest.Kind.PAGE, keys=Keys("<Primary><Alt><Shift>y"))
    layout = Action("format.new-layout", "New Layout…", manifest.Kind.PAGE, keys=Keys("<Primary><Shift><Alt>Y"))
    assert [ids for _, _, ids in clashes((typst, layout), "creates")] == [
        ["insert.container.typst", "format.new-layout"],
        ["insert.container.typst", "format.new-layout"],
    ]


def test_a_key_of_its_own_on_macos_is_compared_there_only() -> None:
    """macOS may give an entry a key of its own (D1616): it clashes there, not on the other platforms."""
    one = Action("a.one", "One", manifest.Kind.PAGE, keys=Keys("<Primary>k"))
    other = Action("a.other", "Other", manifest.Kind.PAGE, keys=Keys("<Primary>j", macos="<Primary>k"))
    assert [platform for platform, _, _ in clashes((one, other), "creates")] == ["macos"]
