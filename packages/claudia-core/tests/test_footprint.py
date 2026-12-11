"""AR-37: the one rule that says whether an undo meets a colleague's later step, from their footprints (D46)."""

import pytest

from claudia_core import NOBODYS_WORK, Footprint, Overlap, Spot, overlap, span_meets

# What holds what in these tests: box b1 and b2 on slide s1, box g1 in group grp on slide s1; a paragraph's words lie in
# the thing of the same id (an object's words, D181).
_HOLDERS = {"b1": "s1", "b2": "s1", "grp": "s1", "g1": "grp"}


def within(spot: Spot) -> tuple[Spot, ...]:
    if spot.space == "paragraph":
        return (Spot("row", "r1"), Spot("column", "c1")) if spot.id == "entry" else (Spot("thing", spot.id),)
    holder = _HOLDERS.get(spot.id) if spot.space == "thing" else None
    return (Spot("thing", holder),) if holder else ()


def writes(*spots: Spot) -> Footprint:
    return Footprint.of(writes=spots)


def thing(i: str, trait: str = "") -> Spot:
    return Spot("thing", i, trait)


def words(p: str, start: int | None = None, end: int | None = None) -> Spot:
    return Spot("paragraph", p, "words", None if start is None else (start, end if end is not None else start))


WROTE, REMOVES, NEEDS_GONE, NONE = Overlap.WROTE, Overlap.REMOVES_NEEDED, Overlap.NEEDS_REMOVED, Overlap.NONE

CASES = [
    # (what the undo does, what the colleague's later step did, the overlap)
    ("same trait", writes(thing("b1", "frame")), writes(thing("b1", "frame")), WROTE),
    ("other trait of the same box", writes(thing("b1", "frame")), writes(thing("b1", "name")), NONE),
    ("another box", writes(thing("b1", "frame")), writes(thing("b2", "frame")), NONE),
    ("my undo removes the box they moved", writes(thing("b1")), writes(thing("b1", "frame")), WROTE),
    ("they removed the box I moved", writes(thing("b1", "frame")), writes(thing("b1")), WROTE),
    ("my undo removes the box they typed in", writes(thing("b1")), writes(words("b1", 3)), WROTE),
    ("they removed the box whose words I set", writes(Spot("paragraph", "b1")), writes(thing("b1")), WROTE),
    ("my undo puts back all its words, they typed", writes(Spot("paragraph", "b1")), writes(words("b1", 2)), WROTE),
    ("my undo puts back its words, they moved it", writes(Spot("paragraph", "b1")), writes(thing("b1", "frame")), NONE),
    ("my undo removes the slide they worked on", writes(thing("s1")), writes(thing("b2", "frame")), WROTE),
    ("my undo removes the slide, they typed on it", writes(thing("s1")), writes(words("b1", 0)), WROTE),
    ("my undo removes the group, they moved a member", writes(thing("grp")), writes(thing("g1", "frame")), WROTE),
    ("they renamed the slide, I moved a box on it", writes(thing("b1", "frame")), writes(thing("s1", "name")), NONE),
    ("typing inside my passage", writes(words("p", 2, 8)), writes(words("p", 5)), WROTE),
    ("typing at the start of my passage", writes(words("p", 2, 8)), writes(words("p", 2)), NONE),
    ("typing at the end of my passage", writes(words("p", 2, 8)), writes(words("p", 8)), NONE),
    ("deleting across my passage", writes(words("p", 2, 8)), writes(words("p", 6, 12)), WROTE),
    ("deleting before my passage", writes(words("p", 2, 8)), writes(words("p", 0, 2)), NONE),
    ("typing in another paragraph", writes(words("p", 2, 8)), writes(words("q", 5)), NONE),
    ("my undo types where they typed", writes(words("p", 4)), writes(words("p", 4)), NONE),
    ("my undo types where they cut a stretch around", writes(words("p", 4)), writes(words("p", 2, 8)), NONE),
    (
        "my undo removes the style they use",
        writes(Spot("style", "s")),
        Footprint.of(needs=[Spot("style", "s")]),
        REMOVES,
    ),
    (
        "my undo changes a colour of the style they use",
        writes(Spot("style", "s", "color")),
        Footprint.of(needs=[Spot("style", "s")]),
        NONE,
    ),
    (
        "my undo needs the style they removed",
        Footprint.of(needs=[Spot("style", "s")]),
        writes(Spot("style", "s")),
        NEEDS_GONE,
    ),
    ("my undo needs the box they removed", Footprint.of(needs=[thing("b1")]), writes(thing("s1")), NEEDS_GONE),
    ("my undo needs the box they moved", Footprint.of(needs=[thing("b1")]), writes(thing("b1", "frame")), NONE),
    ("nobody's work", writes(thing("b1")), NOBODYS_WORK, NONE),
    ("my undo deletes the row they typed in", writes(Spot("row", "r1")), writes(words("entry", 0)), WROTE),
    ("my undo deletes the column they typed in", writes(Spot("column", "c1")), writes(words("entry", 0)), WROTE),
    ("my undo deletes another row", writes(Spot("row", "r2")), writes(words("entry", 0)), NONE),
]


@pytest.mark.parametrize(("mine", "theirs", "expected"), [c[1:] for c in CASES], ids=[c[0] for c in CASES])
def test_the_rule(mine, theirs, expected):
    assert overlap(mine, theirs, within) is expected


def test_two_places_and_a_place_in_a_stretch():
    assert not span_meets((3, 3), (3, 3))
    assert span_meets((2, 8), (4, 4)), "their typing inside my stretch"
    assert not span_meets((4, 4), (2, 8)), "my place inside their stretch moves along"
    assert not span_meets((2, 8), (2, 2)) and not span_meets((2, 8), (8, 8))
    assert span_meets((0, 5), (4, 9)) and not span_meets((0, 4), (4, 9))


def test_a_loop_in_what_holds_what_ends():
    def looping(spot: Spot) -> tuple[Spot, ...]:
        return (Spot("thing", "b" if spot.id == "a" else "a"),)

    assert overlap(writes(thing("a", "frame")), writes(thing("c")), looping) is NONE


def test_a_footprint_is_the_union_of_its_parts():
    both = writes(thing("b1", "frame")) | Footprint.of(needs=[Spot("style", "s")])
    assert both.writes == {thing("b1", "frame")} and both.needs == {Spot("style", "s")}
