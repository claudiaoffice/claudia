"""The offer in the Linux client (E10.5, ``layouts.feature``, "The same offer in the desktop clients"): the real
application with the real server and the built web frontend, driven through its own native menu.

The client draws the menu bar (D1645) and hosts the same page as the browser, so what is checked here is what the
client adds: Format ▸ Layout ▸ Choose Layout… and Edit ▸ Delete Slide have the web's words and keys, their actions work
in the page, and a change on a slide brings the same strip with the same words as in the browser. Slow and dependent on
the checkout like ``test_e2e.py``; run: ``xvfb-run -a pytest -m e2e``.
"""

from __future__ import annotations

import json

import pytest
from support import evaluate, pump
from test_e2e_layout_editor import CONFIRM_RECOVERY_KEY, CREATE_SLIDES, _click, _menu_entries, _text, _type, app

from claudia_menus import manifest
from claudia_menus.manifest import Action, Submenu
from claudia_shell_gtk.i18n import translate

pytestmark = [pytest.mark.gtk, pytest.mark.e2e]
__all__ = ["app"]  # the fixture, shared with the layout editor's test

SLIDE_TABS = "[aria-label=slides] [role=tab]"


def _entry(menu: str, action_id: str) -> Action:
    """An entry of the creates definition, by its menu and id."""
    found = next(m for m in manifest.for_app("creates").menus if m.label == menu)
    for section in found.sections:
        for entry in section:
            for one in entry.items if isinstance(entry, Submenu) else (entry,):
                if isinstance(one, Action) and one.id == action_id:
                    return one
    raise AssertionError(f"{menu} has no {action_id}")


def _count(view, selector: str) -> int:
    return int(evaluate(view, f"document.querySelectorAll({json.dumps(selector)}).length"))


def _key(view, key: str) -> None:
    """A key pressed on the slide: the canvas takes its keys where it has the focus."""
    evaluate(
        view,
        f"""(() => {{
          const area = document.querySelector('.area')
          area.focus()
          area.dispatchEvent(new KeyboardEvent('keydown', {{ key: {json.dumps(key)}, bubbles: true }}))
          return 'pressed'
        }})()""",
    )


def _choose(view, name: str) -> None:
    """The option ``name`` of the layout chip's list."""
    found = evaluate(
        view,
        f"""(() => {{
          const option = [...document.querySelectorAll('[role=listbox] [data-layout]')]
            .find((o) => o.textContent.includes({json.dumps(name)}))
          option?.click()
          return !!option
        }})()""",
    )
    assert found == "true", f"no {name} in the list"


def test_the_offer_in_the_linux_client_has_the_same_menus_keys_and_words(app) -> None:
    window = app.window
    pump(lambda: window.visible_page == "web", timeout=60, what="the server to answer")
    bridge, view = window._bridge, window._page.widget  # noqa: SLF001
    pump(lambda: view.get_uri() is not None, timeout=15, what="the page to start loading")
    pump(lambda: bridge.ready and bridge.view == "start", timeout=30, what="the front page to say hello")
    pump(lambda: evaluate(view, CREATE_SLIDES) == "clicked", timeout=30, what="the create-document form")
    pump(lambda: evaluate(view, CONFIRM_RECOVERY_KEY) == "confirmed", timeout=30, what="the recovery key dialog")
    pump(lambda: bridge.view == "document", timeout=30, what="the presentation to say hello")
    pump(lambda: _count(view, "[data-testid=slide]") == 1, timeout=30, what="the slide")

    # Format ▸ Layout ▸ Choose Layout…: the web's words and key in the native menu (the one definition, D1643)
    choose = _entry("Format", "format.choose-layout")
    menu = _menu_entries(window._menu_models["document"]["menu-format"])  # noqa: SLF001
    assert menu["win.format.choose-layout"] == (translate(choose.label), choose.keys.default)

    # a layout of its own with a placeholder, made as in the layout editor's test
    window.lookup_action("format.new-layout").activate(None)
    pump(lambda: _count(view, "[data-testid=new-layout-name]") == 1, timeout=15, what="New layout…")
    _type(view, "[data-testid=new-layout-name]", "Desk layout")
    _click(view, "[data-testid=new-layout-make]")
    pump(lambda: "Desk layout" in _text(view, "[data-testid=layout-band]"), timeout=15, what="the editor")
    window.lookup_action("edit.text-box").activate(None)
    make = window.lookup_action("format.make-placeholder")
    pump(make.get_enabled, timeout=15, what="Make Placeholder")
    make.activate(None)
    pump(lambda: _count(view, ".objects .obj.placeholder") == 1, timeout=15, what="the placeholder")
    _click(view, "[data-testid=layout-done]")
    pump(lambda: _text(view, "[data-testid=layout-band]") == "", timeout=15, what="the editor to close")

    # Choose Layout… from the native menu opens the chip's list; the slide then has a box in the placeholder
    pump(lambda: window.lookup_action("format.choose-layout").get_enabled(), timeout=15, what="Choose Layout…")
    window.lookup_action("format.choose-layout").activate(None)
    pump(lambda: _count(view, "[role=listbox] [data-layout]") > 1, timeout=15, what="the list of layouts")
    _choose(view, "Desk layout")
    pump(lambda: "Desk layout" in _text(view, "[data-testid=layout-picker]"), timeout=15, what="the chip")
    window.lookup_action("edit.new-slide").activate(None)  # follows the slide before it: Desk layout too
    pump(lambda: _count(view, SLIDE_TABS) == 2, timeout=15, what="the second slide")
    pump(lambda: _count(view, ".objects .obj") == 1, timeout=15, what="the box of the placeholder")

    # Edit ▸ Delete Slide fits now that there are two slides: the web's words, no key
    delete = _entry("Edit", "edit.delete-slide")
    pump(
        lambda: "win.edit.delete-slide" in _menu_entries(window._menu_models["document"]["menu-edit"]),  # noqa: SLF001
        timeout=15,
        what="Delete Slide in the native menu",
    )
    menu = _menu_entries(window._menu_models["document"]["menu-edit"])  # noqa: SLF001
    assert menu["win.edit.delete-slide"] == (translate(delete.label), delete.keys.default)

    # moving the box with the keyboard brings the strip, with the browser's words
    _key(view, "Tab")
    pump(lambda: _count(view, ".objects .obj.selected") == 1, timeout=15, what="the box to be selected")
    _key(view, "ArrowRight")
    pump(lambda: _count(view, "[data-testid=layout-offer]") == 1, timeout=15, what="the offer")
    assert _text(view, "[data-testid=offer-update]") == "Update layout · 2 slides instead"
    assert _text(view, "[data-testid=offer-name]") == "New layout from this slide"
    assert "follow “Desk layout”" in _text(view, "[data-testid=layout-offer] .said")
    assert "Desk layout 2" in _text(view, "[data-testid=layout-picker]")

    # Undo on the strip takes it back; Delete Slide from the native menu takes the second slide away
    _click(view, "[data-testid=offer-undo]")
    pump(lambda: _count(view, "[data-testid=layout-offer]") == 0, timeout=15, what="the offer to go")
    window.lookup_action("edit.delete-slide").activate(None)
    pump(lambda: _count(view, SLIDE_TABS) == 1, timeout=15, what="the slide to be deleted")
