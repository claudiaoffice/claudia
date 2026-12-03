"""Bring to front and Send to back: one command moves an object to another place in its stack (E10.33, D1741).

The stack is front first (D1740): place 0 is the front. Three shapes are put on the slide one after another, so the
last one lies in front."""

import itertools

import pytest
from conftest import SLIDE, put, reopen, text_box

from claudia_core import RemoveObject, RestackObject


def ids(doc):
    return [o.id for o in doc.model.objects_on(SLIDE)]


@pytest.fixture
def three(doc):
    for name in ("back", "middle", "front"):
        put(doc, text_box(name))
    assert ids(doc) == ["front", "middle", "back"]
    return doc


@pytest.mark.must_not_break("E10.33")
def test_bring_to_front_puts_an_object_in_front_for_good_and_undo_puts_it_back(three):
    """The key risk of E10.33: the order a person sets does not stay, after an undo or for the next one who opens it."""
    three.execute(three.model.restack_command("back", 0), author="ana")
    assert ids(three) == ["back", "front", "middle"]
    assert ids(reopen(three)) == ["back", "front", "middle"], "replayed from its log"
    three.undo("ana")
    assert ids(three) == ["front", "middle", "back"]
    three.redo("ana")
    assert ids(three) == ["back", "front", "middle"]


def test_undo_after_a_colleague_added_an_object_puts_it_back_behind_its_neighbour(three):
    """CODE-156: the undo put the object back at the place it had, which was one off once Ben had added an object."""
    three.execute(three.model.restack_command("back", 0), author="ana")
    put(three, text_box("new"), author="ben")
    three.undo("ana")
    assert ids(three) == ["new", "front", "middle", "back"]


def test_undo_after_a_colleague_removed_an_object_puts_it_back_behind_its_neighbour(three):
    """CODE-156: the undo was refused once Ben had removed an object (the place it had was not there any more)."""
    three.execute(three.model.restack_command("middle", 0), author="ana")
    three.execute(RemoveObject("back"), author="ben")
    three.undo("ana")
    assert ids(three) == ["front", "middle"]


def test_undo_after_its_neighbour_went_puts_it_back_at_its_place(three):
    three.execute(three.model.restack_command("back", 0), author="ana")
    three.execute(RemoveObject("middle"), author="ben")
    three.undo("ana")
    assert ids(three) == ["front", "back"]


def test_send_to_back_is_the_last_place(three):
    three.execute(three.model.restack_command("front", 2), author="ana")
    assert ids(three) == ["middle", "back", "front"]


def test_the_history_says_where_from_and_where_to(three):
    command = three.model.restack_command("back", 0)
    assert command.summary == "Brought an object to the front: 3 → 1 of 3"
    assert three.model.restack_command("front", 2).summary == "Sent an object to the back: 1 → 3 of 3"
    assert three.model.restack_command("front", 1).summary == "Moved an object in the stack: 1 → 2 of 3"


def test_a_place_where_it_already_is_is_no_command(three):
    assert three.model.restack_command("front", 0) is None


@pytest.mark.parametrize("place", [-1, 3])
def test_there_is_no_place_outside_the_stack(three, place):
    with pytest.raises(ValueError, match="no place"):
        three.model.restack_command("back", place)


def test_the_command_goes_through_the_log_as_it_is():
    command = RestackObject("o1", 0, 2, 3)
    assert RestackObject.from_data(command.to_data(), None) == command


@pytest.fixture
def four(doc):
    for name in ("d", "c", "b", "a"):
        put(doc, text_box(name))
    assert ids(doc) == ["a", "b", "c", "d"]
    return doc


@pytest.mark.parametrize(
    ("chosen", "to", "after"),
    [
        (["b", "d"], "front", ["b", "d", "a", "c"]),
        (["d", "b"], "front", ["b", "d", "a", "c"]),  # the order they lie in, not the order they were chosen in
        (["a", "c"], "back", ["b", "d", "a", "c"]),
        (["a", "c"], "front", ["a", "c", "b", "d"]),
    ],
)
def test_several_objects_go_to_the_front_or_back_keeping_their_order_among_themselves(four, chosen, to, after):
    """D1745: several selected objects are arranged together, as one step in the history."""
    command = four.model.arrange_command(chosen, to)
    four.execute(command, author="ana")
    assert ids(four) == after
    four.undo("ana")
    assert ids(four) == ["a", "b", "c", "d"]


def test_several_objects_that_lie_there_already_are_no_command(four):
    assert four.model.arrange_command(["a", "b"], "front") is None
    assert four.model.arrange_command(["c", "d"], "back") is None


def test_one_object_is_arranged_as_it_always_was(four):
    assert four.model.arrange_command(["c"], "front") == four.model.restack_command("c", 0)


def test_arrange_knows_only_front_and_back(four):
    with pytest.raises(ValueError, match="front or back"):
        four.model.arrange_command(["c"], "up")


# ------------------------------------------------------------- the rows of the Objects here list (D1742)
@pytest.mark.parametrize(
    ("rows", "fixed", "after"),
    [
        # "b" and "d" lie at the spot; "d" dragged above "b": only their two places are used, "a" and "c" stay
        (["d", "b"], (), ["a", "d", "c", "b"]),
        (["d", "a", "b"], (), ["d", "a", "c", "b"]),
        # a row a colleague holds keeps its place; the others fill the places left, in the order given
        (["d", "a", "b"], ("b",), ["d", "b", "c", "a"]),
        (["c", "a", "b", "d"], ("a",), ["a", "c", "b", "d"]),
    ],
)
def test_rows_put_in_a_new_order_reuse_only_their_own_places(four, rows, fixed, after):
    """D1742: dragging rows of the list reuses the places of the rows shown; an object not listed keeps its place."""
    command = four.model.reorder_command(rows, fixed)
    four.execute(command, author="ana")
    assert ids(four) == after
    four.undo("ana")
    assert ids(four) == ["a", "b", "c", "d"]


def test_rows_in_the_order_they_lie_are_no_command(four):
    assert four.model.reorder_command(["a", "c", "d"]) is None
    assert four.model.reorder_command(["d", "c"], ("d", "c")) is None


def test_a_held_object_is_never_moved_by_a_reorder(four):
    """Every step of the command moves an object that is free: the held one keeps its place at every step."""
    command = four.model.reorder_command(["d", "a", "b", "c"], ("b",))
    moved = {step.id for step in getattr(command, "commands", (command,))}
    assert "b" not in moved


def test_the_rows_are_of_one_stack(doc):
    for name in ("back", "front"):
        put(doc, text_box(name))
    group = doc.model.group_command(["back", "front"], "g")
    doc.execute(group, author="ana")
    put(doc, text_box("other"))
    with pytest.raises(ValueError, match="one stack"):
        doc.model.reorder_command(["other", "back"])


def test_a_reorder_is_one_entry_in_the_history(four):
    command = four.model.reorder_command(["d", "b"])
    assert command.summary == "Changed the order of 2 objects"


def test_every_order_of_the_rows_is_reached_and_nothing_fixed_moves(four):
    """All 24 orders of four rows, with none or one of them held: the stack ends as the rows say, the held one where it
    lay, and an undo gives the stack back."""
    start = ids(four)
    for rows in itertools.permutations(start):
        for fixed in [(), *((one,) for one in start)]:
            command = four.model.reorder_command(rows, fixed)
            if command is None:
                continue
            assert not {step.id for step in command.commands} & set(fixed)
            four.execute(command, author="ana")
            after = ids(four)
            assert [o for o in after if o not in fixed] == [o for o in rows if o not in fixed]
            assert all(after.index(o) == start.index(o) for o in fixed)
            four.undo("ana")
            assert ids(four) == start
