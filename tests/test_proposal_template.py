"""The "Project proposal" template that ``scripts/make_proposal_template.py`` makes: a server takes its file, and a new
presentation started from it has the seven layouts, their placeholders and the palette, with words people can read."""

import importlib.util
import sys
from pathlib import Path

from claudia_core.palette import PAIRINGS
from claudia_creates.template import start_from_template
from claudia_server.apps.creates.template_library import TemplateLibrary, offered_layouts, read_template_file

ROOT = Path(__file__).parent.parent
SPEC = importlib.util.spec_from_file_location("make_proposal_template", ROOT / "scripts" / "make_proposal_template.py")
maker = importlib.util.module_from_spec(SPEC)
sys.modules["make_proposal_template"] = maker
SPEC.loader.exec_module(maker)

LAYOUT_NAMES = ["Title", "Section", "Title and content", "Two columns", "Key figure", "Plan in phases", "The ask"]


def test_the_file_is_a_template_a_server_takes(tmp_path):
    """The key risk: the file is refused when an administrator adds it, or offers other layouts than the seven."""
    library = TemplateLibrary(tmp_path)
    template = library.check(maker.template_bytes())
    assert template.info.name == "Project proposal"
    assert offered_layouts(template) == LAYOUT_NAMES


def test_the_same_script_makes_the_same_file():
    assert maker.template_bytes() == maker.template_bytes()


def test_a_new_presentation_starts_on_the_title_layout_with_its_three_boxes():
    deck = start_from_template(read_template_file(maker.template_bytes()))
    assert deck.layout_of("s1") == "title"
    bound = [obj for obj in deck.objects_on("s1") if obj.anchor.bound_to_placeholder]
    assert len(bound) == 3 and all(obj.body.paragraph.text == "" for obj in bound), "empty boxes, not the hints"


def test_each_layout_has_its_placeholders():
    model = read_template_file(maker.template_bytes()).model
    for plan in maker.LAYOUTS:
        purposes = [obj.anchor.purpose for obj in model.painting_order(plan.id) if obj.anchor.purpose]
        assert purposes == list(maker.placeholders(plan)), plan.name


def test_every_pairing_of_the_palette_can_be_read():
    model = read_template_file(maker.template_bytes()).model
    assert [role.colour for role in model.palette] == list(maker.PALETTE.values())
    readings = model.palette.readings()
    assert len(readings) == len(PAIRINGS) and all(reading.ok for reading in readings)


def test_the_bands_say_nothing_to_a_screen_reader():
    model = read_template_file(maker.template_bytes()).model
    shapes = [obj for plan in maker.LAYOUTS for obj in model.painting_order(plan.id) if obj.body.kind == "shape"]
    assert shapes and all(obj.body.decorative for obj in shapes)


def test_a_purpose_two_layouts_share_has_one_style_of_words():
    """A box keeps its words' style when its slide changes layout, so a white title must not follow onto paper."""
    styles: dict[str, set[str]] = {}
    for plan in maker.LAYOUTS:
        for item in plan.objects:
            if isinstance(item, maker.Box):
                styles.setdefault(item.purpose, set()).add(item.words)
    assert {purpose: words for purpose, words in styles.items() if len(words) > 1} == {}
