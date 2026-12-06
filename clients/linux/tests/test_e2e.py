"""The whole thing: the real application with the real server (Python 3.14) and the built web frontend.

Slow (a few seconds) and dependent on the checkout: it needs ``uv sync`` (``.venv``) and a built frontend
(``npm run build`` in ``web``), and is skipped when either is missing. Run: ``xvfb-run -a pytest -m e2e``.
"""

from __future__ import annotations

import os
import socket
from pathlib import Path

import pytest
from support import evaluate, pump, pump_for

from claudia_shell_gtk import identity
from claudia_shell_gtk.launch import find_frontend, find_server_python
from claudia_shell_gtk.owner_key import is_owned_by, owner_key
from claudia_shell_gtk.private_server import probe_health

pytestmark = [pytest.mark.gtk, pytest.mark.e2e]

# A new document first shows its recovery key; the person confirms having stored it and goes on.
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

FILL_AND_CREATE = """
(() => {
  // The GTK stack flips to "web" as soon as the view starts loading the URL, not once the Vue app inside has
  // mounted the Open dialog; running before that leaves these inputs missing, so wait for them like the recovery
  // key dialog above does.
  const field = (name) => document.querySelector('input[name=' + name + ']')
  const create = [...document.querySelectorAll('button')].find((b) => b.textContent.trim() === 'Create document')
  if (!field('document') || !field('user') || !field('password') || !create) return 'waiting'
  const set = (name, value) => {
    const input = field(name)
    const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set
    setter.call(input, value)
    input.dispatchEvent(new Event('input', { bubbles: true }))
  }
  set('document', 'e2e-notes'); set('user', 'ann'); set('password', 'Secret123x')
  create.click()
  return 'clicked'
})()
"""

# Type a word into the text the way the browser does it for a keyboard (Tools ▸ Insert Sample Text did this until it
# was taken out of the menu, 2026-11-12).
TYPE_A_WORD = """
(() => {
  const text = document.querySelector('[data-testid=text] [data-paragraph]')
  if (!text) return 'waiting'
  text.focus()
  const range = document.createRange()
  range.selectNodeContents(text)
  range.collapse(false)
  const selection = getSelection()
  selection.removeAllRanges()
  selection.addRange(range)
  document.execCommand('insertText', false, 'Hello')
  return 'typed'
})()
"""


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
    monkeypatch.setenv("CLAUDIA_SERVER_PORT", str(_free_port()))  # not 8765 (D504), where ./start.sh may run
    from claudia_shell_gtk._gi import Adw, Gio
    from claudia_shell_gtk.app import ClaudiaApp

    Adw.init()
    application = ClaudiaApp(identity.get("composes"), flags=Gio.ApplicationFlags.NON_UNIQUE)
    application.register(None)
    application.activate()
    yield application
    application.shutdown_for_test()


def test_composes_starts_its_server_shows_the_page_and_the_native_menu_drives_it(app, tmp_path: Path) -> None:
    window = app.window
    assert window.visible_page == "starting"

    pump(lambda: window.visible_page == "web", timeout=60, what="the server to answer")
    bridge = window._bridge  # noqa: SLF001
    view = window._page.widget  # noqa: SLF001
    # The page is loaded only once its cache has been emptied (``WebPage._load_current``, asynchronous): until then
    # the view is shown but has no address yet (PROC-12).
    pump(lambda: view.get_uri() is not None, timeout=15, what="the page to start loading")
    assert view.get_uri().startswith("http://127.0.0.1:")

    # Her private server (D445, E8.5): on her port, serving all three apps, and proving to be hers with the key in her
    # state folder (D1620) -- the real server against the real client.
    origin = window.book.local_origin
    port = int(os.environ["CLAUDIA_SERVER_PORT"])
    assert origin == f"http://127.0.0.1:{port}"
    assert set(probe_health(origin).apps) == {"composes", "computes", "creates"}
    assert is_owned_by(port, owner_key(tmp_path / "state" / "claudia" / "server").key)
    assert not is_owned_by(port, bytes(32))

    # The front page says hello as the front page (sheet 11): the short menu, and nothing of a document's to do.
    pump(lambda: bridge.ready and bridge.view == "start", timeout=30, what="the front page to say hello")
    pump(lambda: window.lookup_action("file.open-file").get_enabled(), what="the front page's own entries")
    assert not window.lookup_action("file.save-as").get_enabled()
    assert not window.menu_edit.get_visible()

    # D503: File ▸ New and Open… on the front page do something the person sees.
    window.lookup_action("file.new").activate(None)
    pump(
        lambda: evaluate(view, "document.querySelector('[data-testid=start-new]')?.classList.contains('wanted')"),
        timeout=15,
        what="File ▸ New to mark the new document's part of the form",
    )
    window.lookup_action("file.open").activate(None)
    pump(
        lambda: evaluate(view, "document.activeElement?.getAttribute('name')") == "search",
        timeout=15,
        what="File ▸ Open… to put the cursor into the search field",
    )

    # Create a document through the page's own Open dialog.
    pump(lambda: evaluate(view, FILL_AND_CREATE) == "clicked", timeout=30, what="the create-document form to render")
    pump(lambda: evaluate(view, CONFIRM_RECOVERY_KEY) == "confirmed", timeout=30, what="the recovery key dialog")
    pump(lambda: bridge.view == "document", timeout=30, what="the now-open document's workspace to say hello")
    assert window.menu_edit.get_visible()
    pump(lambda: window.lookup_action("file.save-as").get_enabled(), timeout=30, what="the document to open")
    pump(lambda: window.lookup_action("view.page").get_state() is not None)

    # The web menu bar is hidden but still has its place in the layout.
    style = evaluate(
        view,
        "(() => { const s = getComputedStyle(document.querySelector('nav.menus'));"
        " return s.visibility + '/' + s.height })()",
    )
    assert style == "hidden/0px"

    # Native "Page View" drives the web view setting and the tick follows.
    page_action = window.lookup_action("view.page")
    assert page_action.get_state().get_boolean() is False
    page_action.activate(None)
    pump(lambda: page_action.get_state().get_boolean() is True, timeout=15, what="the Page View tick")
    page_action.activate(None)
    pump(lambda: page_action.get_state().get_boolean() is False, timeout=15, what="the Page View tick to go")

    # View ▸ Writing ▸ Spelling (F7, E17.6) puts her spelling glasses on in the page, and the tick follows; the page's
    # own F7 takes them off again, as in the browser (glasses.feature, "The desktop clients have the same entries")
    spelling = window.lookup_action("view.writing.spelling")
    pump(lambda: spelling.get_state() is not None, timeout=15, what="the Spelling tick")
    assert spelling.get_state().get_boolean() is False
    spelling.activate(None)
    pump(lambda: spelling.get_state().get_boolean() is True, timeout=15, what="the Spelling tick")
    evaluate(
        view,
        "document.querySelector('[data-testid=text]').dispatchEvent("
        "new KeyboardEvent('keydown', {key: 'F7', code: 'F7', bubbles: true, cancelable: true}))",
    )
    pump(lambda: spelling.get_state().get_boolean() is False, timeout=15, what="F7 in the page to take them off")

    # Undo is not possible yet: what a new text starts with (its language, D915) is the server's setup, nobody's undo
    # step (UX-33). After typing it is (in the page, the way the browser types: `insertText`).
    assert not window.lookup_action("edit.undo").get_enabled()
    pump(lambda: evaluate(view, TYPE_A_WORD) == "typed", timeout=15, what="the text to take a word")
    pump(lambda: window.lookup_action("edit.undo").get_enabled(), timeout=15, what="Undo to become possible")

    # A picture for people to look at.
    shot = os.environ.get("CLAUDIA_E2E_SCREENSHOT")
    if shot:
        pump_for(0.5)
        _screenshot(window, Path(shot))

    # Closing the window lets go of the server (D445): it is shared, and stops by itself once nothing is connected.
    app.shutdown_for_test()
    assert probe_health(origin).kind == "claudia"
    _end_server(origin)


# Help ▸ About's section "Data and licences", opened (D1854): what it shows once the server has answered.
OPEN_DATA_AND_LICENCES = """
(() => {
  const section = document.querySelector('details.data')
  if (!section) return 'waiting'
  if (!section.open) section.querySelector('summary').click()
  const said = section.querySelector('h4, p.note:not(:last-child)')
  return said && !said.textContent.includes('Loading') ? section.textContent.trim() : 'waiting'
})()
"""


def test_help_about_opens_the_pages_dialog_with_data_and_licences(app) -> None:
    """D1854: the Linux client has no About dialog of its own; the native Help ▸ About opens the page's, whose Data and
    licences section is read from the server. Her private server here has no language packages, and says so."""
    window = app.window
    pump(lambda: window.visible_page == "web", timeout=60, what="the server to answer")
    bridge = window._bridge  # noqa: SLF001
    view = window._page.widget  # noqa: SLF001
    pump(lambda: bridge.ready and bridge.view == "start", timeout=30, what="the front page to say hello")
    about = window.lookup_action("help.about")
    pump(about.get_enabled, timeout=15, what="About to wait for the page")
    about.activate(None)
    pump(
        lambda: evaluate(view, "document.querySelector('details.data') !== null"),
        timeout=15,
        what="the page's About dialog to open",
    )
    said: list[str] = []

    def read_data_and_licences() -> bool:
        said.append(evaluate(view, OPEN_DATA_AND_LICENCES))
        return said[-1] != "waiting"

    pump(read_data_and_licences, timeout=15, what="Data and licences to read the server")
    assert "This server has no language data for the writing tools." in said[-1]
    assert "Libraries claudia uses" in said[-1]
    origin = window.book.local_origin
    app.shutdown_for_test()
    _end_server(origin)


def _end_server(origin: str) -> None:
    """The test's server would idle for ten minutes: end it, by its port."""
    import contextlib
    import signal

    port = origin.rsplit(":", 1)[1]
    for proc in Path("/proc").iterdir():
        with contextlib.suppress(OSError):
            words = (proc / "cmdline").read_bytes().split(b"\0")
            if b"claudia_server" in words and b"--port" in words and words[words.index(b"--port") + 1] == port.encode():
                os.kill(int(proc.name), signal.SIGTERM)


def _screenshot(window, path: Path) -> None:
    from claudia_shell_gtk._gi import Gdk, Gtk

    paintable = Gtk.WidgetPaintable.new(window)
    snapshot = Gtk.Snapshot()
    paintable.snapshot(snapshot, window.get_width(), window.get_height())
    node = snapshot.to_node()
    renderer = window.get_native().get_renderer()
    texture = renderer.render_texture(node, None)
    texture.save_to_png(str(path))
    assert isinstance(texture, Gdk.Texture)
