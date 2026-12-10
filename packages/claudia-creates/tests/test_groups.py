"""Groups of objects (E10.34, D1746 to D1749): a group is an object that holds its members; Group makes one where its
front-most member lay, Ungroup gives the members back, and a group moves, turns, goes and comes back whole."""

import pytest
from conftest import SLIDE, move, put, reopen, shape_object, text_box

from claudia_core import (
    GROUP,
    ChangeGroup,
    GroupAnchor,
    GroupObjects,
    ObjectBody,
    Refusal,
    RemoveObject,
    TableDef,
    UngroupObject,
    VisualObject,
)
from claudia_core.commands import core_commands
from claudia_creates import SlideAnchor


def ids(doc, holder=SLIDE):
    return [o.id for o in doc.model.objects_on(holder)]


@pytest.fixture
def three(doc):
    """ "head" in front, "arm" behind it, "body" at the back, overlapping."""
    put(doc, text_box("body", x=100, y=100, w=300, h=200))
    put(doc, text_box("arm", x=200, y=150, w=300, h=200))
    put(doc, text_box("head", x=300, y=200, w=300, h=200))
    assert ids(doc) == ["head", "arm", "body"]
    return doc


def group(doc, *members, group_id="g1", name="Group 1"):
    doc.execute(doc.model.group_command(list(members), group_id, name), author="ana")


@pytest.mark.must_not_break("E10.34")
def test_group_makes_one_object_that_moves_as_one_for_good(three):
    """The key risk of E10.34: the members stay where they are on the slide, move with the group, and the group is
    still a group after an undo and a redo and for the next one who opens the document."""
    group(three, "head", "body")
    model = three.model
    assert ids(three) == ["g1", "arm"], "the group lies where its front-most member lay; arm ends up behind it"
    assert ids(three, "g1") == ["head", "body"], "the members keep their order"
    g = model.get_object("g1")
    assert (g.body.kind, g.anchor.x, g.anchor.y, g.body.w, g.body.h) == (GROUP, 100, 100, 500, 300)
    assert (model.get_object("head").anchor.x, model.get_object("head").anchor.y) == (200, 100)
    three.execute(move("g1", 150, 120), author="ana")
    assert (model.get_object("head").anchor.x, model.get_object("body").anchor.x) == (200, 0), "relative to the group"
    again = reopen(three)
    assert ids(again) == ["g1", "arm"] and ids(again, "g1") == ["head", "body"]
    assert again.model.get_object("g1").anchor.x == 150
    three.undo("ana")
    three.undo("ana")
    assert ids(three) == ["head", "arm", "body"], "undo gives the members back exactly where they lay"
    assert model.get_object("head").anchor.x == 300
    three.redo("ana")
    assert ids(three, "g1") == ["head", "body"]


def test_ungroup_gives_the_members_back_where_they_are(three):
    group(three, "head", "body")
    three.execute(move("g1", 150, 120), author="ana")
    three.execute(three.model.ungroup_command("g1"), author="ana")
    model = three.model
    assert ids(three) == ["head", "body", "arm"], "they take the group's place, in their order"
    assert (model.get_object("head").anchor.x, model.get_object("head").anchor.y) == (350, 220)
    assert "g1" not in model.objects
    three.undo("ana")
    assert ids(three) == ["g1", "arm"] and model.get_object("g1").anchor.x == 150


def test_ungroup_of_a_turned_group_adds_its_turn_to_the_members(three):
    group(three, "head", "body")
    three.execute(three.model.turn_command("g1", 90), author="ana")
    three.execute(three.model.ungroup_command("g1"), author="ana")
    head, body = three.model.get_object("head"), three.model.get_object("body")
    assert (head.body.rotation, body.body.rotation) == (90, 90)
    # the group's centre is (350, 250); head's centre (450, 300) turns a quarter about it to (300, 350)
    assert (head.anchor.x + head.body.w // 2, head.anchor.y + head.body.h // 2) == (300, 350)


def test_delete_on_a_group_takes_its_members_and_undo_brings_all_back(three):
    group(three, "head", "body")
    three.execute(RemoveObject("g1"), author="ana")
    assert ids(three) == ["arm"]
    assert not {"g1", "head", "body"} & set(three.model.objects)
    three.undo("ana")
    assert ids(three) == ["g1", "arm"] and ids(three, "g1") == ["head", "body"]
    assert ids(reopen(three), "g1") == ["head", "body"]


def test_a_group_can_be_a_member_of_another(three):
    group(three, "head", "body")
    group(three, "g1", "arm", group_id="g2", name="Group 2")
    assert ids(three) == ["g2"] and ids(three, "g2") == ["g1", "arm"] and ids(three, "g1") == ["head", "body"]
    assert three.model.outermost("head") == "g2"
    assert three.model.selection_of("head")[0].ids == frozenset({"g2"}), "a member is held with its outermost group"
    assert ids(reopen(three), "g1") == ["head", "body"]


def test_groups_go_eight_deep_at_most(doc):
    put(doc, text_box("a", x=0, y=0, w=100, h=100))
    put(doc, text_box("b", x=200, y=0, w=100, h=100))
    put(doc, text_box("c", x=400, y=0, w=100, h=100))
    group(doc, "a", "b", group_id="g1")
    for level in range(2, 9):
        put(doc, text_box(f"x{level}", x=100 * level, y=300, w=60, h=60))
        group(doc, f"g{level - 1}", f"x{level}", group_id=f"g{level}", name=f"Group {level}")
    with pytest.raises(Refusal, match="8 deep"):
        group(doc, "g8", "c", group_id="g9", name="Group 9")


@pytest.mark.parametrize("chosen", [["head"], ["head", "nothing"]])
def test_a_group_is_two_or_more_objects_that_exist(three, chosen):
    with pytest.raises((Refusal, ValueError)):
        group(three, *chosen)


def _table(doc, object_id="t", x=0, y=300):
    """A table object on the slide, its definition put straight into the model (a test slide has no table commands)."""
    doc.model.tables.put(TableDef.blank(f"def-{object_id}", 2, 2))
    body = ObjectBody(object_id, "table", 300, 100, "plain-box", ref=f"def-{object_id}")
    doc.model.insert_object(VisualObject(body, SlideAnchor(SLIDE, x, y)))


def test_a_group_with_a_table_does_not_turn(doc):
    """D1748: what does not turn, at any depth, keeps a group from turning, and the server says why."""
    put(doc, text_box("a", x=0, y=0, w=100, h=100))
    _table(doc)
    group(doc, "a", "t")
    assert doc.model.stiff_kind("g1") == "table"
    with pytest.raises(Refusal, match="A group with a table does not turn"):
        doc.model.turn_command("g1", 30)


def test_a_turned_group_takes_no_table_but_a_table_may_be_grouped_with_it(doc):
    put(doc, text_box("a", x=0, y=0, w=100, h=100))
    put(doc, shape_object("b", x=200, y=0))
    group(doc, "a", "b")
    doc.execute(doc.model.turn_command("g1", 30), author="ana")
    with pytest.raises(Refusal, match="A turned group cannot hold a table"):  # what a drop into it will be refused
        doc.model.tables.put(TableDef.blank("def-in", 2, 2))
        body = ObjectBody("in", "table", 100, 50, "plain-box", ref="def-in")
        doc.model.insert_object(VisualObject(body, GroupAnchor("g1", 0, 0)))
    _table(doc, x=0, y=500)
    group(doc, "g1", "t", group_id="g2", name="Group 2")
    assert doc.model.get_object("g2").body.rotation == 0, "the new group starts upright; g1 keeps its turn"
    assert doc.model.get_object("g1").body.rotation == 30


def test_a_member_is_not_taken_away_alone_when_that_would_leave_one(three):
    group(three, "head", "body")
    with pytest.raises(Refusal, match="at least two"):
        three.execute(RemoveObject("head"), author="ana")


def test_the_history_says_what_was_grouped(three):
    command = three.model.group_command(["head", "body"], "g1", "Group 1")
    assert (command.label, command.summary) == ("Group", "Grouped 2 objects")
    three.execute(command, author="ana")
    ungroup = three.model.ungroup_command("g1")
    assert (ungroup.label, ungroup.summary) == ("Ungroup", "Ungrouped 2 objects")


def test_the_commands_go_through_the_log_as_they_are(three):
    command = three.model.group_command(["head", "body"], "g1", "Group 1")
    assert GroupObjects.from_data(command.to_data(), core_commands) == command
    three.execute(command, author="ana")
    ungroup = three.model.ungroup_command("g1")
    assert UngroupObject.from_data(ungroup.to_data(), core_commands) == ungroup
    join = three.model.join_command("arm", "g1")
    assert ChangeGroup.from_data(join.to_data(), core_commands) == join


def test_a_group_in_a_group_is_not_taken_away_when_that_would_leave_one(three):
    group(three, "head", "body")
    group(three, "g1", "arm", group_id="g2", name="Group 2")
    with pytest.raises(Refusal, match="at least two"):
        three.execute(RemoveObject("g1"), author="ana")
    assert ids(three, "g2") == ["g1", "arm"]


# -- inside a group: the refit (D1746) ---------------------------------------------------------------------------
def frame(doc, object_id):
    o = doc.model.get_object(object_id)
    return (o.anchor.x, o.anchor.y, o.body.w, o.body.h)


def test_a_member_moved_out_past_the_frame_grows_the_group_and_the_others_stay_put(three):
    """g1 is 100..600 x 100..400 on the slide; head lies at (200, 100) in it."""
    group(three, "head", "body")
    three.execute(three.model.member_command("head", 400, 150), author="ana")
    assert frame(three, "g1") == (100, 100, 700, 350), "the group grows to the right and down"
    assert frame(three, "body") == (0, 0, 300, 200), "body stays where it is on the slide"
    assert frame(three, "head")[:2] == (400, 150)
    three.undo("ana")
    assert frame(three, "g1") == (100, 100, 500, 300) and frame(three, "head")[:2] == (200, 100)


def test_a_member_moved_up_and_left_moves_the_group_corner_not_the_others(three):
    group(three, "head", "body")
    three.execute(three.model.member_command("body", -50, -40), author="ana")
    assert frame(three, "g1")[:2] == (50, 60)
    assert frame(three, "body")[:2] == (0, 0)
    assert frame(three, "head")[:2] == (250, 140), "head stays at (300, 200) on the slide"


def test_a_member_of_a_turned_group_moved_leaves_the_others_where_they_lie(three):
    group(three, "head", "body")
    three.execute(three.model.turn_command("g1", 90), author="ana")
    before = three.model.drawn_on(SLIDE)
    where = {o.id: (o.anchor.x, o.anchor.y) for o in before}
    three.execute(three.model.member_command("head", 300, 100), author="ana")
    after = {o.id: (o.anchor.x, o.anchor.y) for o in three.model.drawn_on(SLIDE)}
    assert abs(after["body"][0] - where["body"][0]) <= 1 and abs(after["body"][1] - where["body"][1]) <= 1


def test_scaling_a_group_scales_the_frames_and_places_of_its_members(three):
    group(three, "head", "body")
    three.execute(three.model.scale_command("g1", 100, 100, 1000, 600), author="ana")
    assert frame(three, "g1") == (100, 100, 1000, 600)
    assert frame(three, "head") == (400, 200, 600, 400)
    assert frame(three, "body") == (0, 0, 600, 400)
    three.undo("ana")
    assert frame(three, "head") == (200, 100, 300, 200)


def test_members_resized_together_refit_their_group_once_and_undo_together(three):
    """E10.37's Same size on members of one group (D2504): one step, the group fitted around both."""
    group(three, "head", "body")
    three.execute(
        three.model.members_resize_command({"head": (200, 100, 400, 200), "body": (0, 0, 400, 300)}), author="ana"
    )
    assert frame(three, "head") == (200, 100, 400, 200)
    assert frame(three, "body") == (0, 0, 400, 300)
    assert frame(three, "g1") == (100, 100, 600, 300), "the group grows to the right around both"
    three.undo("ana")
    assert frame(three, "head") == (200, 100, 300, 200) and frame(three, "body") == (0, 0, 300, 200)
    assert frame(three, "g1") == (100, 100, 500, 300)


def test_a_member_taken_away_leaves_its_group_fitted(three):
    put(three, text_box("leg", x=150, y=450, w=100, h=100))
    group(three, "head", "body", "leg")
    three.execute(three.model.remove_command("leg"), author="ana")
    assert frame(three, "g1") == (100, 100, 500, 300)
    three.undo("ana")
    assert ids(three, "g1") == ["leg", "head", "body"] and frame(three, "g1") == (100, 100, 500, 450)


def test_when_the_second_last_member_goes_the_group_goes_too(three):
    group(three, "head", "body")
    three.execute(three.model.remove_command("head"), author="ana")
    assert ids(three) == ["body", "arm"] and "g1" not in three.model.objects
    assert frame(three, "body") == (100, 100, 300, 200)
    three.undo("ana")
    assert ids(three) == ["g1", "arm"] and ids(three, "g1") == ["head", "body"]


def test_a_member_turned_refits_its_group_and_turns_back_exactly(three):
    group(three, "head", "body")
    three.execute(three.model.turn_command("head", 90), author="ana")
    g = frame(three, "g1")
    assert three.model.get_object("head").body.rotation == 90
    assert g[3] > 300, "head's turned outline is taller than the group was"
    three.undo("ana")
    assert frame(three, "g1") == (100, 100, 500, 300) and three.model.get_object("head").body.rotation == 0


# ------------------------------------------------------------------ membership changed in the objects list (D1750)
def drop(doc, dragged, target, group_id="g2", name="Group 2"):
    command, joined = doc.model.drop_command(dragged, target, group_id, name)
    doc.execute(command, author="ana")
    return joined


def test_an_object_dropped_on_a_group_joins_it_as_its_last_member_where_it_lies(three):
    group(three, "head", "body")
    assert drop(three, "arm", "g1") == "g1"
    assert ids(three) == ["g1"] and ids(three, "g1") == ["head", "body", "arm"]
    assert frame(three, "arm") == (100, 50, 300, 200), "arm stays at (200, 150) on the slide"
    assert frame(three, "g1") == (100, 100, 500, 300)
    three.undo("ana")
    assert ids(three) == ["g1", "arm"] and frame(three, "arm") == (200, 150, 300, 200)


def test_a_group_dropped_on_an_object_takes_it_in(three):
    group(three, "head", "body")
    assert drop(three, "g1", "arm") == "g1"
    assert ids(three, "g1") == ["head", "body", "arm"]


def test_an_object_joining_a_group_beyond_its_frame_grows_it(three):
    group(three, "head", "arm")  # g1 at (200, 150), 400 by 250
    assert drop(three, "body", "g1") == "g1"
    assert frame(three, "g1") == (100, 100, 500, 300)
    assert frame(three, "body") == (0, 0, 300, 200) and frame(three, "head") == (200, 100, 300, 200)


def test_a_member_of_a_turned_group_lies_where_it_lay_and_turns_back_with_it(three):
    group(three, "head", "body")
    three.execute(three.model.turn_command("g1", 90), author="ana")
    drop(three, "arm", "g1")
    arm = three.model.get_object("arm")
    assert arm.body.rotation == 270, "its own angle less the group's turn"
    three.execute(three.model.ungroup_command("g1"), author="ana")
    back = three.model.get_object("arm")
    assert back.body.rotation == 0
    assert abs(back.anchor.x - 200) <= 1 and abs(back.anchor.y - 150) <= 1


def test_two_objects_or_two_groups_dropped_on_each_other_make_a_new_group(three):
    assert drop(three, "body", "head") is None
    assert ids(three) == ["g2", "arm"] and ids(three, "g2") == ["head", "body"]


def test_an_object_dropped_on_a_member_makes_a_group_inside_the_group(three):
    put(three, text_box("leg", x=150, y=450, w=100, h=100))
    group(three, "head", "body")
    drop(three, "leg", "body")
    assert ids(three) == ["g1", "arm"]
    assert ids(three, "g1") == ["head", "g2"] and ids(three, "g2") == ["body", "leg"]
    assert three.model.drawn_on(SLIDE) and frame(three, "g1") == (100, 100, 500, 450)
    three.undo("ana")
    assert ids(three) == ["leg", "g1", "arm"] and ids(three, "g1") == ["head", "body"]


def test_a_member_taken_out_lies_behind_its_group_and_the_group_fits_the_rest(three):
    group(three, "head", "body", "arm")
    three.execute(three.model.take_out_command("body"), author="ana")
    assert ids(three) == ["g1", "body"] and ids(three, "g1") == ["head", "arm"]
    assert frame(three, "body") == (100, 100, 300, 200)
    assert frame(three, "g1") == (200, 150, 400, 250)
    three.undo("ana")
    assert ids(three, "g1") == ["head", "arm", "body"] and frame(three, "g1") == (100, 100, 500, 300)


def test_taking_one_of_two_out_lets_the_group_go(three):
    group(three, "head", "body")
    command = three.model.take_out_command("head")
    assert command.summary == "Took an object out of a group, which had one object left and is gone"
    three.execute(command, author="ana")
    assert ids(three) == ["body", "head", "arm"] and "g1" not in three.model.objects
    three.undo("ana")
    assert ids(three) == ["g1", "arm"] and ids(three, "g1") == ["head", "body"]


def test_only_what_lies_in_one_place_is_dropped_together(three):
    group(three, "head", "body")
    with pytest.raises(Refusal, match="cannot be dropped"):
        three.model.drop_command("head", "arm", "g2", "Group 2")  # a member onto an object outside its group
    with pytest.raises(Refusal):
        three.model.drop_command("g1", "head", "g2", "Group 2")  # a group onto its own member


def test_a_turned_group_takes_no_table_from_a_drop(doc):
    put(doc, text_box("a", x=0, y=0, w=100, h=100))
    put(doc, shape_object("b", x=200, y=0))
    group(doc, "a", "b")
    doc.execute(doc.model.turn_command("g1", 30), author="ana")
    _table(doc, x=0, y=500)
    with pytest.raises(Refusal, match="A turned group cannot hold a table"):
        doc.model.drop_command("t", "g1", "g2", "Group 2")
    assert ids(doc) == ["t", "g1"]
