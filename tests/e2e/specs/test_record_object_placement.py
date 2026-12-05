"""A record, not yet a test: what a picture in a composes text does when the wrap changes, words are typed at its
anchor, and it is dragged (the owner, 2026-12-05). The target behaviour is not decided yet, so nothing here asserts
it; each step is recorded (screenshot of the screen and of the print preview, the places measured, the anchor the
server holds) and written as an HTML report, from which the owner decides. Once decided, the steps become scenarios.

Runs only when asked: ``CLAUDIA_RECORD=<folder> uv run pytest tests/e2e/specs/test_record_object_placement.py``.
The report is ``<folder>/index.html``; ``report()`` at the end of the run writes it.

Two fixtures, each paragraph B ("Before" 100 times), a paragraph O, paragraph A ("After" 100 times), then Insert ▸
Image… with the caret in O, the picture left as it came (its wrap is a new object's, *above and below*; 200 × 100 px):

- *empty*: O is empty, so it holds only the picture's anchor;
- *mid-text*: O is "Middle" 60 times, and the caret is after its 30th word, so the anchor is in the middle of text.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from conftest import World, eventually, steady
from record_report import report
from things import AREA, drag_by, insert_picture

OUT = os.environ.get("CLAUDIA_RECORD")
pytestmark = pytest.mark.skipif(not OUT, reason="a record for the owner, made only with CLAUDIA_RECORD=<folder>")

TEXT = "[data-testid=text]"
PRINT_PAGES = "[data-testid=print-pages] .page svg"
PICTURE = ".object[data-object].kind-image"
WORDS = 100  # of "Before" and of "After"
TYPED = 150  # words typed into O
MIDDLE = 60  # words of O in the mid-text fixture; the anchor goes after half of them
FIXTURES = {"empty": "", "mid-text": ", anchor mid-text"}  # and what each adds to a series' name
WRAPS = {  # the wrap, as the object's label names it ("over" names none)
    "above-below": "Above and below the object",
    "around": "Around the object",
    "behind": "Behind the text",
    "over": "",
}
MOVES = {"up": (0, -40), "down": (0, 40), "right": (120, 0), "left": (-40, 0)}  # right: far enough to see "around"

# Where things are on screen, from the top left of the text area: the picture, the anchor mark (shown while it is
# selected), and for each paragraph its box and its lines; and which lines lie under the picture.
MEASURE = """([picture, area]) => {
  const a = document.querySelector(area).getBoundingClientRect()
  const at = b => [b.left - a.left, b.top - a.top, b.width, b.height].map(Math.round)
  const p = document.querySelector(picture), pic = p && p.getBoundingClientRect()
  const mark = document.querySelector('[data-testid=anchor-mark]')
  const paragraphs = [...document.querySelectorAll('[data-testid=text] [data-paragraph]')].map(el => {
    const lines = []
    const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT)
    for (let n; (n = walk.nextNode()); ) {
      if (!n.textContent.trim() || n.parentElement.closest('[data-skip]')) continue
      const r = document.createRange(); r.selectNodeContents(n)
      for (const l of r.getClientRects()) if (l.width > 0) lines.push(l)
    }
    const under = pic ? lines.filter(l => l.right > pic.left && l.left < pic.right
      && l.bottom > pic.top && l.top < pic.bottom) : []
    return { id: el.dataset.paragraph, words: el.textContent.trim().split(/\\s+/).filter(Boolean).length,
             box: at(el.getBoundingClientRect()), lines: lines.length,
             first: lines.length ? at(lines[0]) : null, under: under.length }
  })
  return { picture: pic ? at(pic) : null, mark: mark ? at(mark.getBoundingClientRect()) : null, paragraphs }
}"""

PRINTED = """svgs => svgs.map(svg => {
  const box = svg.viewBox.baseVal, img = [...svg.querySelectorAll('image')].map(i => { const b = i.getBBox()
    return [b.x, b.y, b.width, b.height].map(Math.round) })
  const lines = [...svg.querySelectorAll('text')].map(t => t.getBBox())
  const under = img.length ? lines.filter(l => img.some(([x, y, w, h]) => l.x + l.width > x && l.x < x + w
    && l.y + l.height > y && l.y < y + h)).length : 0
  return { page: [box.width, box.height].map(Math.round), images: img, texts: lines.length, under }
})"""


class Recorder:
    """One document with the fixture in it, and what Ann's page told and was told about the picture's anchor."""

    def __init__(self, world: World, name: str):
        self.name = name
        self.anchors: list[dict] = []
        self.ann = world.join("Ann")
        self.page = self.ann.page
        self.page.on("websocket", self._listen)
        self.ann.create()
        self.steps: list[dict] = []

    def _listen(self, socket) -> None:
        def heard(frame) -> None:
            if isinstance(frame, str) and '"anchor"' in frame:
                self._anchors_in(json.loads(frame))

        socket.on("framesent", heard)
        socket.on("framereceived", heard)

    def _anchors_in(self, value) -> None:
        if isinstance(value, dict):
            anchor = value.get("anchor")
            if isinstance(anchor, dict) and anchor.get("kind") == "paragraph":
                self.anchors.append(anchor)
            for inner in value.values():
                self._anchors_in(inner)
        elif isinstance(value, list):
            for inner in value:
                self._anchors_in(inner)

    # ------------------------------------------------------------------------------------------------- the fixture
    def fixture(self, fixture: str) -> None:
        page = self.page
        page.click(TEXT)
        page.keyboard.insert_text(" ".join(["Before"] * WORDS))
        page.keyboard.press("Enter")
        if fixture == "mid-text":
            page.keyboard.insert_text(" ".join(["Middle"] * MIDDLE))
        page.keyboard.press("Enter")
        page.keyboard.insert_text(" ".join(["After"] * WORDS))
        steady(self.ann, lambda: self.ann.paragraphs())
        self.caret_to_o()
        if fixture == "mid-text":
            self.caret_to_anchor()
        insert_picture(self.ann)
        self.picture().wait_for(state="visible", timeout=20000)
        self.settle()

    def caret_index(self) -> int | None:
        return self.page.evaluate(
            """() => { const s = getSelection(), n = s && s.focusNode
                 const el = n && (n.nodeType === 1 ? n : n.parentElement), p = el && el.closest('[data-paragraph]')
                 return p ? [...document.querySelectorAll('[data-testid=text] [data-paragraph]')].indexOf(p) : null }"""
        )

    def caret_to_o(self) -> None:
        """Ctrl+Home, then the down arrow until the caret is in the second paragraph, O."""
        page = self.page
        page.focus(TEXT)
        page.keyboard.press("Control+Home")
        for _ in range(60):
            if self.caret_index() == 1:
                return
            page.keyboard.press("ArrowDown")
        raise AssertionError(f"the caret never came into O: {self.caret_index()}")

    def caret_to_anchor(self) -> None:
        """From the start of O, word by word to the end of its 30th word."""
        for _ in range(MIDDLE // 2):
            self.page.keyboard.press("Control+ArrowRight")

    def picture(self):
        return self.page.locator(PICTURE).first

    def settle(self) -> dict:
        return steady(self.ann, lambda: self.page.evaluate(MEASURE, [PICTURE, AREA["composes"]]))

    def select(self) -> None:
        """A click in its middle with Ctrl held: a picture behind the text is taken only so (D1063), and the page must
        have seen Ctrl go down before the click, so it is not a click with a modifier."""
        box = self.picture().bounding_box()
        self.page.keyboard.down("Control")
        self.page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        self.page.keyboard.up("Control")
        eventually(lambda: self._selected())

    def _selected(self) -> None:
        assert "selected" in (self.picture().get_attribute("class") or ""), "the picture is not selected"

    def set_wrap(self, wrap: str) -> None:
        self.select()
        for _ in range(len(WRAPS) + 1):
            if self.wrap() == wrap:
                return
            label = self.label()
            self.page.keyboard.press("Control+Alt+r")
            eventually(lambda label=label: self._changed(label))
            self.select()
        raise AssertionError(f"never came to {wrap}")

    def _changed(self, label: str) -> None:
        assert self.label() != label, "the wrap did not change"

    def label(self) -> str:
        return self.picture().get_attribute("aria-label") or ""

    def wrap(self) -> str:
        label = self.label()
        return next((w for w, said in WRAPS.items() if said and said in label), "over")

    # ------------------------------------------------------------------------------------------------- recording
    def record(self, title: str, did: str) -> dict:
        """The screen with the picture selected (so its anchor mark shows), then the print preview's first page."""
        index = len(self.steps)
        self.select()
        where = self.settle()
        stem = f"{self.name}-{index}"
        area = self.page.locator(AREA["composes"]).bounding_box()
        self.page.screenshot(
            path=f"{OUT}/{stem}-screen.png",
            clip={"x": area["x"] - 20, "y": area["y"], "width": 900, "height": 900 - area["y"]},
        )
        self.page.keyboard.press("Escape")
        printed, pages = self.print_preview(f"{OUT}/{stem}-print")
        step = {
            "title": title,
            "did": did,
            "wrap": self.wrap_after_print(),
            "screen": f"{stem}-screen.png",
            "print": pages,
            "where": where,
            "printed": printed,
            "anchor": self.anchors[-1] if self.anchors else None,
        }
        self.steps.append(step)
        return step

    def wrap_after_print(self) -> str:
        return self.wrap()

    def print_preview(self, stem: str) -> tuple[list[dict], list[str]]:
        """Its pages as numbers, and each page as a picture: ``<stem>-<n>.png``."""
        self.ann.menu("File", "Print…")
        self.page.wait_for_selector(PRINT_PAGES, timeout=30000)
        printed = steady(self.ann, lambda: self.page.eval_on_selector_all(PRINT_PAGES, PRINTED))
        pages = []
        for n, svg in enumerate(self.page.locator(PRINT_PAGES).all(), start=1):
            svg.scroll_into_view_if_needed()
            svg.screenshot(path=f"{stem}-{n}.png")
            pages.append(f"{Path(stem).name}-{n}.png")
        self.page.click("[data-testid=print-close]")
        self.page.wait_for_selector("[data-testid=print-preview]", state="detached")
        return printed, pages

    # ------------------------------------------------------------------------------------------------- actions
    def type_in_o(self, at_anchor: bool = False) -> None:
        """The caret to the start of O, or (``at_anchor``) on to where the anchor was put, and 150 words typed as a
        person types. Whether they go before or after the anchor is the page's to decide."""
        self.page.keyboard.press("Escape")
        self.caret_to_o()
        if at_anchor:
            self.caret_to_anchor()
        words = " ".join(["Typed"] * TYPED)
        self.page.keyboard.type(f" {words}" if at_anchor else f"{words} ")
        steady(self.ann, lambda: self.ann.paragraphs())

    def drag(self, dx: int, dy: int) -> None:
        self.select()
        behind = self.wrap() == "behind"
        if behind:
            self.page.keyboard.down("Control")
        drag_by(self.ann, self.picture(), dx, dy)
        if behind:
            self.page.keyboard.up("Control")
        self.settle()


STEPS: list[dict] = []


def _run(world: World, fixture: str, wrap: str, name: str) -> Recorder:
    made = Recorder(world, f"{fixture}-{name}-{wrap}")
    made.fixture(fixture)
    if wrap != "above-below":
        made.set_wrap(wrap)
    return made


def _keep(series: str, fixture: str, wrap: str, step: dict, **more) -> None:
    STEPS.append({"series": series + FIXTURES[fixture], "fixture": fixture, "wrap": wrap, **more, **step})


@pytest.mark.parametrize("wrap", list(WRAPS))
@pytest.mark.parametrize("fixture", list(FIXTURES))
def test_in_place(world, fixture, wrap):
    made = _run(world, fixture, wrap, "in-place")
    _keep("In place", fixture, wrap, made.record("Fixture, wrap set", "nothing else"))


TYPINGS = {"start of O": False, "at the anchor": True}


@pytest.mark.parametrize("wrap", list(WRAPS))
@pytest.mark.parametrize(
    ("fixture", "where"), [("empty", "start of O"), ("mid-text", "start of O"), ("mid-text", "at the anchor")]
)
def test_typing(world, fixture, where, wrap):
    made = _run(world, fixture, wrap, "typing-" + where.replace(" ", "-"))
    _keep("Typing in O", fixture, wrap, made.record("Before typing", "fixture, wrap set"), typed=where)
    made.type_in_o(at_anchor=TYPINGS[where])
    _keep("Typing in O", fixture, wrap, made.record(f"After typing ({where})", f"{TYPED} words typed"), typed=where)


@pytest.mark.parametrize("move", list(MOVES))
@pytest.mark.parametrize("wrap", list(WRAPS))
@pytest.mark.parametrize("fixture", list(FIXTURES))
def test_moving(world, fixture, wrap, move):
    made = _run(world, fixture, wrap, f"move-{move}")
    before = made.record("Before the drag", "fixture, wrap set")
    dx, dy = MOVES[move]
    if move == "left" and before["where"]["picture"][0] < -dx:
        _keep("Moving", fixture, wrap, before, move=move, skipped="no room on the left")
        return
    _keep("Moving", fixture, wrap, before, move=move)
    made.drag(dx, dy)
    _keep("Moving", fixture, wrap, made.record(f"Dragged {move}", f"{dx:+}, {dy:+} px"), move=move)


def test_zz_report():
    """Written last (pytest runs this file's tests in order)."""
    Path(OUT, "steps.json").write_text(json.dumps(STEPS, indent=1))
    Path(OUT, "index.html").write_text(report(STEPS, words=WORDS, typed=TYPED, middle=MIDDLE))
