"""Make the "Project proposal" template of creates: a pitch to a sponsor, told as need, plan, cost and ask.

Seven layouts (Title, Section, Title and content, Two columns, Key figure, Plan in phases, The ask), a palette of deep
teal and terracotta on warm paper, slide titles in Fraunces and words in Inter (both ship with Claudia). The built-in
Basic layout is hidden, so a new presentation starts on Title.

The template is made with the same commands a person's edits are, so every style, colour and object passes the checks
the app makes; the file is the one Save as template… writes. An administrator adds it under Server settings ▸
Templates.

    uv run python scripts/make_proposal_template.py /tmp/project-proposal.claudia-export.zip
"""

from __future__ import annotations

import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from claudia_core import (
    AddObject,
    ChangeStyle,
    Command,
    CreateStyle,
    DefineAsset,
    Document,
    MemoryStore,
    ObjectBody,
    SetRole,
    StyleDef,
    paragraph_for,
)
from claudia_creates import (
    DefineLayout,
    HideLayout,
    ShapeLibrary,
    SlideAnchor,
    SlideModel,
    TemplateInfo,
    VisualObject,
)
from claudia_creates.layout_plans import add_placeholder

INFO = TemplateInfo("Project proposal", "A pitch to a sponsor: need, plan, cost, ask", "en")
AUTHOR = "claudia"
#: When the file says it was made; fixed, so the same script always makes the same file.
MADE_AT = "2026-12-06T00:00:00Z"

#: The palette: every built-in role, in new colours. Each pairing the palette checks clears its floor (WCAG AA).
PALETTE = {
    "text": "#1B2A33",
    "muted": "#56636B",
    "page": "#FAF8F3",
    "surface": "#FFFFFF",
    "structure": "#7A858D",
    "accent": "#0E5A61",
    "accent-text": "#FFFFFF",
    "attention": "#B4462F",
    "highlight": "#E3A93B",
}

SERIF = "Fraunces, Georgia, serif"
SANS = "Inter, system-ui, 'Segoe UI', sans-serif"
W, H = 1600, 900
MARGIN = 96


def _words(style_id: str, name: str, purpose: str, css: dict[str, str], heading: int | None = None) -> StyleDef:
    return StyleDef(style_id, name, purpose, "body-text", css, heading_level=heading)


def _paint(style_id: str, name: str, purpose: str, colour: str) -> StyleDef:
    css = {"fill": colour, "stroke": colour, "stroke-width": "0px"}
    return StyleDef(style_id, name, purpose, None, css, kind="outline")


#: The styles the template adds: the words of its placeholders, the box of a phase, and the paint of its bands.
STYLES: tuple[StyleDef, ...] = (
    _words(
        "proposal-title",
        "Proposal title",
        "the name of the proposal on its first slide",
        {"font-family": SERIF, "font-size": "96px", "font-weight": "600", "line-height": "1.05"},
        heading=1,
    ),
    _words("subtitle", "Subtitle", "one sentence under the proposal's name", {"font-size": "44px", "color": "@muted"}),
    _words("byline", "Byline", "who presents, and when", {"font-size": "28px", "color": "@muted"}),
    _words(
        "section-number",
        "Section number",
        "the number of a part of the pitch, on a section slide",
        {"font-family": SERIF, "font-size": "160px", "font-weight": "600", "line-height": "1", "color": "@highlight"},
    ),
    _words(
        "section-title",
        "Section title",
        "the name of a part of the pitch: need, plan, cost, ask",
        {
            "font-family": SERIF,
            "font-size": "88px",
            "font-weight": "600",
            "line-height": "1.1",
            "color": "@accent-text",
        },
        heading=1,
    ),
    _words(
        "key-figure",
        "Key figure",
        "the one number a slide is about: a cost, a saving, an effect",
        {"font-family": SERIF, "font-size": "200px", "font-weight": "600", "line-height": "1", "color": "@accent"},
    ),
    _words("phase-text", "Phase", "what happens in one phase of the plan", {"font-size": "28px", "line-height": "1.3"}),
    _words(
        "decision",
        "Decision",
        "the decision the proposal asks for, in one sentence",
        {"font-size": "48px", "font-weight": "600", "line-height": "1.2", "color": "@accent-text"},
    ),
    StyleDef(
        "phase-box",
        "Phase box",
        "the box of one phase of the plan: white, with a bar of the accent on top",
        None,
        {
            "background-color": "@surface",
            "border-top": "6px solid @accent",
            "padding-top": "24px",
            "padding-right": "24px",
            "padding-bottom": "24px",
            "padding-left": "24px",
        },
        kind="box",
    ),
    _paint("accent-band", "Accent band", "a band of the accent behind words or beside them", "@accent"),
    _paint("ask-band", "Ask band", "the band behind the decision the proposal asks for", "@attention"),
    _paint("mark", "Mark", "a small mark that sets something apart", "@highlight"),
)

#: The built-in styles the template changes: titles in the serif, running text a little smaller.
CHANGED = {
    "slide-title": {"font-family": SERIF, "font-size": "60px"},
    "body-text": {"font-family": SANS, "font-size": "36px"},
}


@dataclass(frozen=True)
class Box:
    """A text placeholder: its purpose, its frame, the style of its words, the hint it shows, and its box's style.

    A box on a slide keeps the style of its words when the slide changes layout and the box follows the placeholder
    with the same purpose. So two layouts share a purpose only where they give it the same words style: the white
    section title would be unreadable on the paper of an ordinary slide, and is "Section title", not "Title"."""

    purpose: str
    frame: tuple[int, int, int, int]
    words: str
    hint: str
    box: str = "plain-box"


@dataclass(frozen=True)
class Paint:
    """A shape that belongs to the layout (a band, a rule, a dot): what it is, its frame, its outline and its style."""

    name: str
    frame: tuple[int, int, int, int]
    style: str
    outline: str = "rectangle"


@dataclass(frozen=True)
class LayoutPlan:
    """One layout: its id, name, purpose, and what lies on it, back to front."""

    id: str
    name: str
    purpose: str
    objects: tuple[Box | Paint, ...]


def _title(hint: str = "Slide title") -> tuple[Box | Paint, ...]:
    """The title of an ordinary slide and the short bar of the accent beside it (a shape is 20 units wide at least)."""
    return (
        Paint("Title bar", (MARGIN - 48, 92, 20, 96), "accent-band"),
        Box("Title", (MARGIN, 64, W - 2 * MARGIN, 150), "slide-title", hint),
    )


def _phases() -> tuple[Box | Paint, ...]:
    gap, top = 48, 460
    width = (W - 2 * MARGIN - 3 * gap) // 4
    line: list[Box | Paint] = []
    for number in range(1, 5):
        x = MARGIN + (number - 1) * (width + gap)
        line.append(Paint(f"Phase {number} dot", (x + width // 2 - 14, 386, 28, 28), "accent-band", "circle"))
        line.append(Box(f"Phase {number}", (x, top, width, 360), "phase-text", f"Phase {number}", "phase-box"))
    return tuple(line)


LAYOUTS: tuple[LayoutPlan, ...] = (
    LayoutPlan(
        "title",
        "Title",
        "The first slide: what is proposed, to whom, by whom",
        (
            Paint("Title band", (0, 0, 544, H), "accent-band"),
            Paint("Title mark", (MARGIN, 120, 96, 20), "mark"),
            Box("Proposal title", (640, 180, 864, 300), "proposal-title", "Name of the proposal"),
            Box("Subtitle", (640, 500, 864, 130), "subtitle", "What it achieves, in one sentence"),
            Box("Presenter and date", (640, 700, 864, 100), "byline", "Presenter · date"),
        ),
    ),
    LayoutPlan(
        "section",
        "Section",
        "Opens a part of the pitch: the need, the plan, the cost, the ask",
        (
            Paint("Section band", (0, 0, W, H), "accent-band"),
            Box("Number", (128, 150, 600, 200), "section-number", "01"),
            Box("Section title", (128, 470, W - 256, 260), "section-title", "The need"),
        ),
    ),
    LayoutPlan(
        "content",
        "Title and content",
        "One point with what supports it",
        (*_title(), Box("Content", (MARGIN, 290, W - 2 * MARGIN, 530), "body-text", "What supports the point")),
    ),
    LayoutPlan(
        "two-columns",
        "Two columns",
        "Two things side by side: today and tomorrow, one option and another",
        (
            *_title(),
            Box("Left", (MARGIN, 290, 672, 530), "body-text", "Today"),
            Box("Right", (MARGIN + 672 + 64, 290, 672, 530), "body-text", "With the project"),
        ),
    ),
    LayoutPlan(
        "key-figure",
        "Key figure",
        "One number that matters: the cost, the saving, the effect",
        (
            *_title(),
            Box("Key figure", (MARGIN, 300, 736, 420), "key-figure", "€240k"),
            Box("Explanation", (912, 300, W - MARGIN - 912, 520), "body-text", "What the number means"),
        ),
    ),
    LayoutPlan(
        "plan",
        "Plan in phases",
        "The plan as four phases on a line",
        (*_title("The plan"), *_phases()),
    ),
    LayoutPlan(
        "ask",
        "The ask",
        "The decision the proposal asks for, and what it takes",
        (
            *_title("The ask"),
            Paint("Ask band", (0, 288, W, 270), "ask-band"),
            Box("Decision", (MARGIN, 318, W - 2 * MARGIN, 210), "decision", "The decision we ask you for"),
            Box("What it takes", (MARGIN, 600, W - 2 * MARGIN, 230), "body-text", "Budget, people and a date"),
        ),
    ),
)


class _Builder:
    """Puts the template together, one command at a time, in a document of its own."""

    def __init__(self) -> None:
        self.model = SlideModel.empty()
        self.doc = Document(self.model, store=MemoryStore())
        self.count = 0
        self.shapes: dict[str, str] = {}

    def run(self, command: Command) -> None:
        self.doc.execute(command, author=AUTHOR)

    def next_id(self) -> str:
        self.count += 1
        return f"p{self.count}"

    def shape(self, outline: str) -> str:
        """The id of the outline ``outline``, taken into the document the first time it is used."""
        if outline not in self.shapes:
            definition = ShapeLibrary.load().get(outline)
            if definition is None:
                raise LookupError(f"Claudia has no shape {outline!r}")
            self.run(DefineAsset("shape", definition.to_data()))
            self.shapes[outline] = definition.id
        return self.shapes[outline]

    def place(self, layout: LayoutPlan, item: Box | Paint) -> None:
        x, y, w, h = item.frame
        object_id = self.next_id()
        if isinstance(item, Paint):
            body = ObjectBody(
                object_id,
                "shape",
                w,
                h,
                item.style,
                paragraph_for(object_id, "shape-label"),
                ref=self.shape(item.outline),
                decorative=True,
                name=f"{layout.name}: {item.name}",
            )
            self.run(AddObject(body, SlideAnchor(layout.id, x, y).to_data()))
            return
        words = paragraph_for(object_id, item.words, item.hint, AUTHOR)
        body = ObjectBody(object_id, "text", w, h, item.box, words, name=f"{layout.name}: {item.purpose}")
        placeholder = VisualObject(body, SlideAnchor(layout.id, x, y, item.purpose))
        self.run(add_placeholder(self.model, placeholder))

    def build(self) -> SlideModel:
        for role, colour in PALETTE.items():
            self.run(SetRole(role, colour))
        for style_id, css in CHANGED.items():
            self.run(ChangeStyle(style_id, css))
        for style in STYLES:
            self.run(CreateStyle(style))
        self.run(HideLayout("basic", True))
        for layout in LAYOUTS:
            self.run(DefineLayout(layout.id, layout.name, purpose=layout.purpose, origin="template"))
            for item in layout.objects:
                self.place(layout, item)
        return self.model


def build() -> SlideModel:
    """The presentation without slides that the template is."""
    return _Builder().build()


def placeholders(layout: LayoutPlan) -> Iterator[str]:
    """The purposes of the placeholders of ``layout``, back to front."""
    return (item.purpose for item in layout.objects if isinstance(item, Box))


def template_bytes() -> bytes:
    """The template file."""
    from claudia_server.apps.creates.template_library import template_file

    return template_file(build(), INFO, exporter=AUTHOR, exported_at=MADE_AT)


def main(argv: list[str]) -> int:
    """Write the template file to the path given, or to ``project-proposal.claudia-export.zip`` here."""
    target = Path(argv[1] if len(argv) > 1 else "project-proposal.claudia-export.zip")
    target.write_bytes(template_bytes())
    print(f"wrote {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
