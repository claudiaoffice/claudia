"""The sections of a text on the wire (E9.12): ``sections`` lists them for the outline panel and the corkboard,
``move_section`` moves one, as one step, to a place where it keeps its level."""

import pytest

from claudia_composes import TextModel, TextRange
from claudia_core import Document, MemoryStore, Paragraph, Run
from claudia_server.apps.composes.methods import composes_methods
from claudia_server.apps.registry import MODEL_METHODS
from claudia_server.auth import Account
from claudia_server.protocol import Context, Limits, RequestError, answered

ANN = Account("ann", "owner")
VERA = Account("vera", "viewer")
AI_AS_DEPLOYED = Account.for_ai(MODEL_METHODS["composes"])

TEXT = [
    ("b1", "title", "Field study"),
    ("b2", "body", "A note before any heading."),
    ("b3", "heading-1", "Introduction"),
    ("b4", "body", "Why gardens."),
    ("b5", "heading-1", "Methods"),
    ("b6", "heading-2", "Sites"),
    ("b7", "body", "Three gardens."),
    ("b8", "heading-2", "Interviews"),
    ("b9", "body", "Twelve people."),
    ("b10", "heading-1", "Results"),
    ("b11", "body", "Much grew."),
]
ORIGINAL = [i for i, _, _ in TEXT]


@pytest.fixture
def study():
    paragraphs = [Paragraph(i, style, words, (Run(len(words), "ann"),)) for i, style, words in TEXT]
    return Document(TextModel(paragraphs), store=MemoryStore())


def call(doc, name, params=None, account=ANN):
    ctx = Context(doc, account, Limits(), users=lambda: ["ann", "ben"], lock_seconds=30.0)
    return answered(composes_methods.dispatch(ctx, name, params))


def order(doc):
    return [paragraph.id for paragraph in doc.model.paragraphs]


def test_the_sections_are_listed_with_their_level_last_paragraph_and_size(study):
    answer = call(study, "sections")
    assert answer["sections"][:3] == [
        {"heading": "b3", "level": 1, "last": "b4", "paragraphs": 2},
        {"heading": "b5", "level": 1, "last": "b9", "paragraphs": 5},
        {"heading": "b6", "level": 2, "last": "b7", "paragraphs": 2},
    ]
    assert len(answer["sections"]) == 5
    assert "revision" in answer


def test_a_viewer_may_read_the_sections_but_not_move_one(study):
    assert call(study, "sections", account=VERA)["sections"]
    with pytest.raises(RequestError):
        call(study, "move_section", {"heading": "b10", "before": "b3"}, account=VERA)


def test_moving_a_section_before_a_heading_of_its_level_is_one_step(study):
    call(study, "move_section", {"heading": "b5", "before": "b3"})
    assert order(study) == ["b1", "b2", "b5", "b6", "b7", "b8", "b9", "b3", "b4", "b10", "b11"]
    study.undo("ann")
    assert order(study) == ORIGINAL


def test_a_section_moves_to_the_end_without_a_place(study):
    call(study, "move_section", {"heading": "b5"})
    assert order(study)[-5:] == ["b5", "b6", "b7", "b8", "b9"]


def test_a_lower_section_may_land_before_a_higher_heading(study):
    call(study, "move_section", {"heading": "b6", "before": "b10"})  # Sites (level 2) before Results (level 1)
    assert order(study) == ["b1", "b2", "b3", "b4", "b5", "b8", "b9", "b6", "b7", "b10", "b11"]
    call(study, "move_section", {"heading": "b6", "before": "b8"})  # and back before Interviews (level 2)
    assert order(study) == ORIGINAL


def test_a_section_put_back_where_it_stands_is_refused(study):
    with pytest.raises(RequestError):
        call(study, "move_section", {"heading": "b8", "before": "b10"})


@pytest.mark.parametrize(
    "params",
    [
        {"heading": "b4", "before": "b3"},  # not a heading
        {"heading": "b1", "before": "b10"},  # the title starts no section
        {"heading": "b10", "before": "b6"},  # a level-1 section among level-2 headings
        {"heading": "b10", "before": "b2"},  # before the text that precedes every heading
        {"heading": "b5", "before": "b7"},  # into itself
        {"heading": "nope"},
    ],
)
def test_a_move_to_a_place_where_the_section_would_not_keep_its_level_is_refused(study, params):
    with pytest.raises(RequestError):
        call(study, "move_section", params)
    assert order(study) == ORIGINAL


def test_a_colleague_writing_at_the_drop_point_refuses_the_move(study):
    study.lock("ben", [TextRange("b3", 0, 4)], ttl=30)
    with pytest.raises(RequestError) as refused:
        call(study, "move_section", {"heading": "b10", "before": "b3"})
    assert refused.value.code == "locked"
    assert order(study) == ORIGINAL


def test_the_ai_does_not_move_sections_yet(study):
    with pytest.raises(RequestError):
        call(study, "move_section", {"heading": "b10", "before": "b3"}, account=AI_AS_DEPLOYED)
