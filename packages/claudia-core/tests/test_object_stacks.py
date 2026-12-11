"""The object stacks of a document, front first (D1740, D1753), through ``ObjectStacks``' own interface."""

import pytest

from claudia_core import ObjectStacks


def stacks_with(key: str, *ids: str) -> ObjectStacks:
    """A stack ``key`` holding ``ids``, front first, each put in front of the ones before it was put."""
    stacks = ObjectStacks()
    stacks.open(key)
    for object_id in reversed(ids):
        stacks.put(object_id, key)
    return stacks


def test_a_new_object_lies_in_front():
    stacks = ObjectStacks()
    stacks.open("slide")
    stacks.put("circle", "slide")
    stacks.put("star", "slide")
    assert stacks.stack_of("slide") == ("star", "circle")


def test_taking_an_object_out_says_where_it_lay_and_putting_it_back_there_restores_the_stack():
    stacks = stacks_with("slide", "star", "circle", "square")
    assert stacks.take("circle") == ("slide", 1)
    assert stacks.stack_of("slide") == ("star", "square")
    stacks.put("circle", "slide", at=1)
    assert stacks.stack_of("slide") == ("star", "circle", "square")


def test_moving_an_object_to_another_place_says_where_it_lay():
    stacks = stacks_with("slide", "star", "circle", "square")
    assert stacks.move("square", "slide", 0) == ("slide", 2)
    assert stacks.stack_of("slide") == ("square", "star", "circle")
    assert stacks.place_of("square") == ("slide", 0)


def test_moving_an_object_to_another_stack_takes_it_out_of_the_first():
    stacks = stacks_with("sheet", "chart", "picture")
    stacks.open("slide")
    assert stacks.move("chart", "slide", 0) == ("sheet", 0)
    assert stacks.stack_of("sheet") == ("picture",)
    assert stacks.stack_of("slide") == ("chart",)


def test_a_stack_that_still_holds_objects_cannot_be_closed():
    stacks = stacks_with("slide", "star")
    with pytest.raises(ValueError, match="still has objects"):
        stacks.close("slide")
    stacks.take("star")
    stacks.close("slide")
    assert stacks.stack_of("slide") == ()


@pytest.mark.parametrize("at", [-1, 3])
def test_there_is_no_place_outside_the_stack(at):
    stacks = stacks_with("slide", "star", "circle")
    with pytest.raises(ValueError, match="no place"):
        stacks.put("square", "slide", at)
    assert stacks.stack_of("slide") == ("star", "circle")


def test_an_object_lies_in_one_stack_only():
    stacks = stacks_with("slide", "star")
    with pytest.raises(ValueError, match="lies in a stack already"):
        stacks.put("star", "slide")


def test_a_move_to_a_place_that_does_not_exist_changes_nothing():
    stacks = stacks_with("slide", "star", "circle")
    with pytest.raises(ValueError, match="no place"):
        stacks.move("star", "slide", 2)
    assert stacks.stack_of("slide") == ("star", "circle")
