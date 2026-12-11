"""The layout editor in the Linux client (E10.27, ``layout-editor.feature``, "The same editor in the desktop clients"):
the real application with the real server and the built web frontend, driven through its own native menu.

The client draws the menu bar (D1645) and hosts the same page as the browser, so what is checked here is what the
client adds: Format ▸ Layout has the same entries, words and keys as the web's, its actions open the editor, make a
layout and make a placeholder in the page, and the page answers with the same band and dialogs. Slow and dependent on
the checkout like ``test_e2e.py``; run: ``xvfb-run -a pytest -m e2e``.
"""

from __future__ import annotations

import json
import os
import socket
from pathlib import Path

import pytest
from support import evaluate, pump

from claudia_menus import manifest
from claudia_menus.manifest import Submenu
from claudia_shell_gtk import identity
from claudia_shell_gtk.i18n import translate
from claudia_shell_gtk.launch import find_frontend, find_server_python

pytestmark = [pytest.mark.gtk, pytest.mark.e2e]

CREATE_SLIDES = """
(() => {
  const field = (name) => document.querySelector('input[name=' + name + ']')
  const create = [...document.querySelectorAll('button')].find((b) => b.textContent.trim() === 'Create document')
  if (!field('document') || !field('user') || !field('password') || !create) return 'waiting'
  const slides = [...document.querySelectorAll('.kinds [role=radio]')].find((r) => r.textContent.includes('Slides'))
  if (slides && slides.getAttribute('aria-checked') !== 'true') { slides.click(); return 'waiting' }
  const set = (name, value) => {
    const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set
    setter.call(field(name), value)
    field(name).dispatchEvent(new Event('input', { bubbles: true }))
  }
  set('document', 'e2e-layouts'); set('user', 'ann'); set('password', 'Secret123x')
  create.click()
  return 'clicked'
})()
"""

CONFIRM_RECOVERY_KEY = """
(() => {
  if (!document.querySelector('[data-testid=recovery-key]')) return 'waiting'
  document.querySelector('input[type=checkbox]').click()
  const go = [...document.querySelectorAll('button')].find((b) => b.textContent.trim() === 'Continue')
  if (go.disabled) return 'waiting'
  go.click()
  return 'confirmed'
})()
"""


def _text(view, selector: str) -> str:
    """The words of the first element the selector finds in the page, or ``''``."""
    return evaluate(view, f"document.querySelector({json.dumps(selector)})?.innerText ?? ''")


def _click(view, selector: str) -> None:
    assert (
        evaluate(
            view, f"(() => {{ const e = document.querySelector({json.dumps(selector)}); e?.click(); return !!e }})()"
        )
        == "true"
    )


def _type(view, selector: str, words: str) -> None:
    """Put words into a field as the keyboard would, so that the page hears them."""
    evaluate(
        view,
        f"""(() => {{
          const field = document.querySelector({json.dumps(selector)})
          Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(field, {json.dumps(words)})
          field.dispatchEvent(new Event('input', {{ bubbles: true }}))
          return 'typed'
        }})()""",
    )


def _menu_entries(model) -> dict[str, tuple[str, str | None]]:
    """Every entry of a GTK menu model, sections and submenus included: its action and (label, key)."""
    from claudia_shell_gtk._gi import GLib

    found: dict[str, tuple[str, str | None]] = {}
    for index in range(model.get_n_items()):
        action = model.get_item_attribute_value(index, "action", GLib.VariantType.new("s"))
        if action is not None:
            label = model.get_item_attribute_value(index, "label", GLib.VariantType.new("s")).get_string()
            accel = model.get_item_attribute_value(index, "accel", GLib.VariantType.new("s"))
            found[action.get_string()] = (label, accel.get_string() if accel else None)
        for link in ("section", "submenu"):
            inner = model.get_item_link(index, link)
            if inner is not None:
                found |= _menu_entries(inner)
    return found


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


@pytest.fixture
def app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    if find_server_python() is None or find_frontend() is None:
        pytest.skip("needs the repository's .venv (uv sync) and a built frontend (npm run build in web)")
    try:
        import claudia_shell_gtk.webpage  # noqa: F401
    except (ImportError, ValueError) as problem:
        pytest.skip(f"WebKitGTK 6.0 is not available ({problem})")
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.setenv("XDG_DOWNLOAD_DIR", str(tmp_path / "Downloads"))
    monkeypatch.setenv("CLAUDIA_SERVER_PORT", str(_free_port()))
    from claudia_shell_gtk._gi import Adw, Gio
    from claudia_shell_gtk.app import ClaudiaApp

    Adw.init()
    application = ClaudiaApp(identity.get("creates"), flags=Gio.ApplicationFlags.NON_UNIQUE)
    application.register(None)
    application.activate()
    yield application
    origin = application.window.book.local_origin if application.window else None
    application.shutdown_for_test()
    if origin:
        from test_e2e import _end_server

        _end_server(origin)


def test_the_layout_editor_in_the_linux_client_has_the_same_menus_keys_and_words(app) -> None:
    window = app.window
    pump(lambda: window.visible_page == "web", timeout=60, what="the server to answer")
    bridge, view = window._bridge, window._page.widget  # noqa: SLF001
    pump(lambda: view.get_uri() is not None, timeout=15, what="the page to start loading")
    pump(lambda: bridge.ready and bridge.view == "start", timeout=30, what="the front page to say hello")
    pump(lambda: evaluate(view, CREATE_SLIDES) == "clicked", timeout=30, what="the create-document form")
    pump(lambda: evaluate(view, CONFIRM_RECOVERY_KEY) == "confirmed", timeout=30, what="the recovery key dialog")
    pump(lambda: bridge.view == "document", timeout=30, what="the presentation to say hello")
    pump(
        lambda: evaluate(view, "!!document.querySelector('[data-testid=slide]')") == "true",
        timeout=30,
        what="the slide",
    )

    # Format ▸ Layout: the same entries, words and keys as the web's (the one definition, D1643), in the native menu
    menu = _menu_entries(window._menu_models["document"]["menu-format"])  # noqa: SLF001
    format_menu = next(m for m in manifest.for_app("creates").menus if m.label == "Format")
    layout = next(
        e for section in format_menu.sections for e in section if isinstance(e, Submenu) and e.label == "Layout"
    )
    expected = {f"win.{a.id}": (translate(a.label), a.keys.default) for a in layout.items}
    assert [a.keys.default for a in layout.items] == [  # the key table, notes/keyboard-shortcuts.md (D2141)
        "<Primary><Alt><Shift>7",  # Choose Layout… (E10.5)
        "<Primary><Alt><Shift>o",  # Edit This Layout…
        "<Primary><Alt><Shift>5",  # New Layout…
        "<Primary><Alt><Shift>9",  # Make Placeholder
    ]
    for action in ("win.format.edit-layout", "win.format.new-layout"):
        assert menu[action] == expected[action], action
    assert "win.format.make-placeholder" not in menu, "left out while it does not fit (D1645)"

    # Edit This Layout… on a slide that follows Basic: the page says it is built in, and offers New layout…
    pump(lambda: window.lookup_action("format.edit-layout").get_enabled(), timeout=15, what="Edit This Layout…")
    window.lookup_action("format.edit-layout").activate(None)
    pump(lambda: "is built in" in _text(view, "[data-testid=built-in-layout]"), timeout=15, what="the built-in dialog")
    _click(view, "[data-testid=built-in-new-layout]")
    pump(lambda: "Basic" in _text(view, "[data-testid=new-layout]"), timeout=15, what="New layout…, from Basic")
    _type(view, "[data-testid=new-layout-name]", "Desk layout")
    _click(view, "[data-testid=new-layout-make]")
    pump(
        lambda: "Editing layout “Desk layout”" in _text(view, "[data-testid=layout-band]"), timeout=15, what="the band"
    )
    assert "No slide follows it yet." in _text(view, "[data-testid=layout-band]")

    # Insert ▸ Text Box puts a free text box on the layout; the native Make Placeholder can now make it a placeholder
    window.lookup_action("edit.text-box").activate(None)
    make = window.lookup_action("format.make-placeholder")
    pump(make.get_enabled, timeout=15, what="Make Placeholder to fit the selected free text box")
    menu = _menu_entries(window._menu_models["document"]["menu-format"])  # noqa: SLF001
    assert menu["win.format.make-placeholder"] == expected["win.format.make-placeholder"]
    make.activate(None)
    pump(
        lambda: _text(view, ".objects .obj.placeholder .purpose").startswith("Text · "),
        timeout=15,
        what="the placeholder",
    )
    pump(lambda: not make.get_enabled(), timeout=15, what="Make Placeholder not to fit a placeholder")

    # Done goes back to the slide; the slide still follows Basic, so nothing is drawn under it
    _click(view, "[data-testid=layout-done]")
    pump(lambda: _text(view, "[data-testid=layout-band]") == "", timeout=15, what="the editor to close")
    assert evaluate(view, "document.querySelectorAll('.objects .obj').length") == "0"

    shot = os.environ.get("CLAUDIA_E2E_SCREENSHOT")
    if shot:
        from test_e2e import _screenshot

        _screenshot(window, Path(shot))
