"""What a person's wish about layouts comes to, as commands with final values (E10.4, E10.5, D1530).

A plan looks at the document as it is and returns the command (often a :class:`~claudia_core.Batch`) that does it, so
that the command itself decides nothing and undo, replay and every client end the same way."""

from __future__ import annotations

import re
from dataclasses import replace
from typing import NamedTuple

from claudia_core import (
    AddObject,
    Batch,
    Command,
    DefineAsset,
    DeleteText,
    ImageAsset,
    ImageImport,
    InsertText,
    MoveObject,
    ObjectBody,
    Refusal,
    RemoveObject,
    ResizeObject,
    RotateObject,
    SetObjectStyle,
    SlideAnchor,
    VisualObject,
    paragraph_for,
    word_changes,
)
from claudia_core.asset_store import IMAGE

from .commands import AddSlide, RemoveSlide
from .layout_commands import DefineLayout, DescribeLayout, RemoveLayout, RenameLayout, SetPlaceholder, SetSlideLayout
from .model import SlideModel, SlideObject, binding_of, is_empty, purpose_of

#: The kinds of object a placeholder is (E10.27): a text box (also for a list, by the style of its words) or a picture.
PLACEHOLDER_KINDS = ("text", "image")

#: The changes to an object that belong to the layout when the object does (E10.5): its place and size, its look, its
#: turn, and taking it away. What is written in a box is not among them; what is written in an object of the layout seen
#: on a slide (a footer) is (see :func:`_written`).
_DEVIATIONS = (MoveObject, ResizeObject, RotateObject, SetObjectStyle, RemoveObject)


def _written(change: Command) -> str:
    """The object whose words ``change`` writes, when it does nothing else (``write_words``: a delete and an insert in
    one paragraph, whose id is the object's); ``""`` otherwise."""
    steps = change.commands if isinstance(change, Batch) else (change,)
    if not steps or not all(isinstance(step, InsertText | DeleteText) for step in steps):
        return ""
    paragraphs = {step.paragraph for step in steps}  # type: ignore[attr-defined]  # each is a text command
    return paragraphs.pop() if len(paragraphs) == 1 else ""


def _changed_id(change: Command) -> str:
    """The object a change of one object is about: what it moves, turns, restyles or takes away, or whose words it
    writes; ``""`` for any other change."""
    return change.id if isinstance(change, _DEVIATIONS) else _written(change)


def set_layout_command(model: SlideModel, slide: str, layout: str) -> Command:
    """The command that lets a slide follow ``layout`` (E10.4, E10.5): what is bound to a placeholder follows the
    placeholder with the same purpose on the new layout; where there is none, a filled box becomes a free box where it
    stands and an empty one goes; every placeholder the slide then has nothing in gets an empty box. A provisional
    layout that nobody follows then and nobody named goes with the step (D1536)."""
    left = model.layout_of(slide)
    return _one((*_follow(model, slide, layout, set()), *_forgotten(model, left, {slide})))


def add_slide_command(
    model: SlideModel, slide: str, at: int | None = None, name: str = "", layout: str = ""
) -> Command:
    """The command that adds the empty slide ``slide`` at ``at`` (at the end if ``None``), on ``layout`` or else on the
    layout of the slide before it, with an empty box in each placeholder of that layout (E10.5): one step, one undo."""
    follows = model.layout_for_new_slide(layout, len(model.order) if at is None else at)
    added = AddSlide(slide, at, name=name, layout=follows)
    boxes = [AddObject(box.body, box.anchor.to_data()) for box in empty_boxes(model, slide, follows)]
    return Batch((added, *boxes), added.label) if boxes else added


def remove_slide_command(model: SlideModel, slide: str) -> Command:
    """The command that takes a slide away with its objects (a group with its members), and the provisional layout it
    was the last to follow if nobody named that (D1536)."""
    objects = tuple(model.remove_command(obj.id) for obj in model.objects_on(slide))
    return _one((*objects, RemoveSlide(slide), *_forgotten(model, model.layout_of(slide), {slide})))


def _follow(
    model: SlideModel, slide: str, layout: str, chosen: set[str], gone: frozenset[str] = frozenset()
) -> list[Command]:
    """The steps that let ``slide`` follow ``layout``: every bound object rebound by purpose, an empty one without a
    placeholder of its purpose taken away, and an empty box for each placeholder nothing is bound to. ``chosen`` holds
    the ids of boxes other steps of the same command make, and gets the ones made here; ``gone`` the placeholders the
    same command takes away, which get no box."""
    placeholders = [obj for obj in model.painting_order(layout) if obj.anchor.purpose and obj.id not in gone]
    by_purpose = {obj.anchor.purpose: obj.id for obj in placeholders}
    removed: list[Command] = []
    rebind: list[tuple[str, str]] = []
    for obj in model.objects_on(slide):
        old = model.objects.get(obj.anchor.bound_to_placeholder) if obj.anchor.bound_to_placeholder else None
        if old is None:
            continue
        new = by_purpose.get(old.anchor.purpose, "")
        if not new and is_empty(obj):
            removed.append(RemoveObject(obj.id))
        else:
            rebind.append((obj.id, new))
    taken = {placeholder for _, placeholder in rebind}
    boxes = [_box(model, obj, slide, chosen) for obj in placeholders if obj.id not in taken]
    return [*removed, SetSlideLayout(slide, layout, tuple(rebind)), *boxes]


def offered(model: SlideModel, change: Command, slide: str = "") -> Command:
    """What ``change`` comes to when a person makes it (E10.5, D1533): to a box on a slide that takes a placeholder of
    the slide's layout, or to an object of a layout seen on ``slide`` (a logo, a footer), a deviation
    (:func:`deviate_layout`), or, on a slide that is the only one to follow a provisional layout nobody named yet, the
    change made on that layout (the offer is still open, Q35). Any other change is itself, and so is a change to an
    object of a layout named on no slide: the layout being edited. ``ValueError`` for an object of a layout changed on a
    slide that does not follow it."""
    changed = _changed_id(change)
    if changed not in model.objects:
        return change
    obj = model.objects[changed]
    if obj.holder in model.layouts and slide and slide != obj.holder:
        if slide not in model.slides or model.layout_of(slide) != obj.holder:
            raise ValueError(f"the slide {slide!r} does not follow the layout of {obj.id!r}")
    elif obj.holder in model.slides and model.placeholder_of(obj) is not None and isinstance(change, _DEVIATIONS):
        slide = obj.holder
    else:
        return change
    layout = model.layouts[model.layout_of(slide)]
    if layout.to_name and model.slides_following(layout.id) == [slide]:
        return update_layout(model, slide, change)
    return deviate_layout(model, slide, change)


def name_layout(model: SlideModel, layout: str, name: str, purpose: str) -> Command:
    """The command that gives a layout a name and says what it is for (New layout from this slide, E10.5): a
    provisional layout becomes a layout of the document. ``Refusal`` for a name another layout has."""
    if model.layouts[layout].name.casefold() != name.strip().casefold():
        model.layouts.check_name(name)
    return Batch((RenameLayout(layout, name.strip()), DescribeLayout(layout, purpose.strip())), "New layout")


def deviate_layout(model: SlideModel, slide: str, change: Command) -> Command:
    """The command that makes ``change`` to something the slide gets from its layout, and lets the slide follow a new,
    provisional layout that has the change, instead of changing the layout for every other slide (E10.5).

    The new layout is a whole copy of the layout the slide follows, named after it ("Two lists 2"); the slide's bound
    objects are bound to its placeholders, and the change is made there. One step, one undo. ``ValueError`` if the
    change is not one of those that belong to a layout, or the thing is not the layout's."""
    parent, on_slide, layout_object = _belonging(model, slide, change)
    removing = isinstance(change, RemoveObject)

    layout_id, name = _next_layout(model, parent)
    copies, adding = _copied(model, parent, layout_id, leaving_out=layout_object if removing else "")
    steps: list[Command] = [DefineLayout(layout_id, name, to_name=True, parent=parent), *adding]
    rebind = tuple(
        (obj.id, copies.get(obj.anchor.bound_to_placeholder, ""))
        for obj in model.objects_on(slide)
        if obj.anchor.bound_to_placeholder
    )
    steps.append(SetSlideLayout(slide, layout_id, rebind))
    if removing:
        if on_slide:
            steps.append(change)
    else:
        steps.append(_retargeted(change, copies[layout_object], layout_id))
    steps += _forgotten(model, parent, {slide})
    return Batch(tuple(steps))


def update_layout(model: SlideModel, slide: str, change: Command) -> Command:
    """The command that makes ``change`` to something the slide gets from its layout, on the layout itself, so that
    every slide that follows it gets the change (E10.5). Taking a placeholder away takes the empty objects bound to it
    away with it; what is filled stays on its slide as a free box where it stands. ``ValueError`` as for
    :func:`deviate_layout`."""
    parent, _, layout_object = _belonging(model, slide, change)
    if not isinstance(change, RemoveObject):
        return _retargeted(change, layout_object, parent)
    return remove_from_layout(model, layout_object)


def update_layout_instead(model: SlideModel, slide: str) -> Command:
    """Update layout · n slides instead (E10.5): the command that makes what was changed on ``slide``'s provisional
    layout on the layout it was copied from, for every slide that follows that, and puts ``slide`` back on it, with any
    other slide that follows the provisional layout (one a colleague added after it); the provisional layout goes. A
    placeholder is matched by its purpose: its place, size, turn and look are copied; one the
    provisional layout no longer has is taken away, its filled boxes freed and its empty ones with it (D1544). Any other
    object of the layout (a logo, a footer) is matched by what its copy was copied from, and taken away too when the
    provisional layout no longer has a copy of it. One step, one undo. ``ValueError`` if the slide does not follow a
    provisional layout with a parent."""
    provisional = model.layouts[model.layout_of(slide)]
    if not provisional.to_name or provisional.parent not in model.layouts:
        raise ValueError("this slide does not follow a provisional layout with a layout to update")
    parent = provisional.parent
    changed = {obj.anchor.purpose: obj for obj in model.objects_on(provisional.id) if obj.anchor.purpose}
    copies = {obj.anchor.copied_from: obj for obj in model.objects_on(provisional.id) if obj.anchor.copied_from}
    steps: list[Command] = []
    gone: set[str] = set()
    taken_off: list[str] = []
    for original in model.objects_on(parent):
        purpose = original.anchor.purpose
        if not purpose:  # a logo, a footer: matched by what it was copied from
            if original.id in copies:
                steps += _made_like(original, copies[original.id], parent)
                steps += _worded_like(original, copies[original.id])
            else:
                taken_off.append(original.id)
            continue
        if purpose not in changed:
            gone.add(original.id)
            steps += _freeing(model, original)
            continue
        steps += _made_like(original, changed[purpose], parent)
    followers = model.slides_following(provisional.id)  # a slide added after the changed one follows it too
    chosen: set[str] = set()
    for follower in followers:
        steps += _follow(model, follower, parent, chosen, frozenset(gone))
    steps += [RemoveObject(object_id) for object_id in (*gone, *taken_off)]
    steps += _forgotten(model, provisional.id, set(followers))
    return Batch(tuple(steps), "Update layout")


def _worded_like(original: SlideObject, like: SlideObject) -> list[Command]:
    """The steps that give ``original`` the words of ``like``, changing only what differs (a footer, E10.5)."""
    if original.body.paragraph is None or like.body.paragraph is None:
        return []
    return list(word_changes(original.body.paragraph.id, original.body.paragraph.text, like.body.paragraph.text))


def _made_like(placeholder: SlideObject, like: SlideObject, layout: str) -> list[Command]:
    """The steps that give ``placeholder`` (on ``layout``) the place, size, turn and look of ``like``."""
    steps: list[Command] = []
    if (placeholder.anchor.x, placeholder.anchor.y, placeholder.body.w, placeholder.body.h) != (
        like.anchor.x,
        like.anchor.y,
        like.body.w,
        like.body.h,
    ):
        anchor = replace(like.anchor, slide=layout).to_data()
        steps.append(ResizeObject(placeholder.id, anchor, like.body.w, like.body.h))
    if placeholder.body.rotation != like.body.rotation:
        steps.append(RotateObject(placeholder.id, like.body.rotation))
    if placeholder.body.style != like.body.style:
        steps.append(SetObjectStyle(placeholder.id, like.body.style))
    return steps


def delete_layout(model: SlideModel, layout: str, move_to: str) -> Command:
    """The command that takes a layout away: the slides that follow it follow ``move_to`` instead (their objects go to
    the placeholders with the same purpose, or stay as free boxes), and what is on the layout goes with it (E10.4)."""
    if move_to == layout:
        raise ValueError("the slides cannot move to the layout that is taken away")
    model.layouts.require(move_to)
    chosen: set[str] = set()
    steps: list[Command] = [
        step for slide in model.slides_following(layout) for step in _follow(model, slide, move_to, chosen)
    ]
    steps += [RemoveObject(obj.id) for obj in model.objects_on(layout)]
    steps.append(RemoveLayout(layout))
    return Batch(tuple(steps))


def copy_layout(model: SlideModel, layout: str, name: str, purpose: str) -> tuple[str, Command]:
    """The id of a new layout of this document named ``name``, for ``purpose``, and the command that makes it as a copy
    of ``layout``: its placeholders and its objects, lying as they do there (New layout…, E10.27). No slide follows it
    yet. ``Refusal`` if the name is taken."""
    model.layouts.check_name(name)
    layout_id = free_id(model, "l", set(), start=1)
    _, adding = _copied(model, layout, layout_id)
    return layout_id, Batch((DefineLayout(layout_id, name, purpose=purpose), *adding), "New layout")


def add_placeholder(model: SlideModel, placeholder: SlideObject) -> Command:
    """The command that puts a new placeholder on a layout and gives every slide that follows the layout an empty box
    in its place (D1544): one step, one undo. ``ValueError`` if it has no purpose; ``Refusal`` where the layout refuses
    it (a built-in layout, a purpose it has already)."""
    if not purpose_of(placeholder):
        raise ValueError("a placeholder has a purpose")
    model.check_anchor(placeholder.anchor, placeholder.body)
    return Batch((AddObject(placeholder.body, placeholder.anchor.to_data()), *_boxes_for(model, placeholder)))


def put_picture(model: SlideModel, box: str, asset: ImageAsset, imported: ImageImport, decorative: bool) -> Command:
    """The command that puts a picture into the picture box ``box`` of a slide (E10.27): the box keeps the frame of its
    placeholder and its place in the stack, and the picture fills it, cut to fill and never stretched
    (``SlideModel.fills_its_frame``); a picture the document does not hold yet comes with it. One step, one undo.
    ``ValueError`` for anything but a slide's box that takes a picture placeholder."""
    obj = model.get_object(box)
    if obj.holder not in model.slides or obj.body.kind != "image" or model.placeholder_of(obj) is None:
        raise ValueError("only a slide's picture box takes a picture this way")
    body = replace(obj.body, ref=asset.id, imported=imported, decorative=decorative)
    steps: list[Command] = [] if asset.id in model.images else [DefineAsset(IMAGE.name, asset.to_data())]
    at = model.stack_of(obj.holder).index(box)
    steps += [RemoveObject(box), AddObject(body, obj.anchor.to_data(), at)]
    return Batch(tuple(steps), "Put picture")


def mark_placeholder(model: SlideModel, object_id: str, purpose: str) -> Command:
    """The command that makes a free object of a layout a placeholder for ``purpose`` (Make placeholder, E10.27), or
    gives a placeholder another purpose:
    its frame and look stay; a text box's words become the hint (D1542), a picture is dropped and its frame stays as
    the place for one (D1543). Every slide that follows the layout gets an empty box in its place (D1544). ``Refusal``
    for an object of a slide, or of a kind that is no placeholder, or a purpose the layout has already."""
    obj = model.get_object(object_id)
    if purpose_of(obj):  # a placeholder already: it gets another purpose, and its boxes stay bound
        return SetPlaceholder(object_id, purpose)
    if obj.holder not in model.layouts:
        raise Refusal("only an object of a layout is made a placeholder")
    if obj.body.kind not in PLACEHOLDER_KINDS:
        raise Refusal("only a text box or a picture is made a placeholder")
    body = obj.body if obj.body.kind == "text" else _without_picture(obj.body)
    marked = replace(obj, body=body, anchor=replace(obj.anchor, purpose=purpose))
    model.check_anchor(marked.anchor, marked.body)
    if body is obj.body:
        steps: tuple[Command, ...] = (SetPlaceholder(object_id, purpose),)
    else:  # the picture goes: the object is put back, where it lay, as the place for one
        at = model.stack_of(obj.holder).index(object_id)
        steps = (RemoveObject(object_id), AddObject(marked.body, marked.anchor.to_data(), at))
    return Batch((*steps, *_boxes_for(model, marked)))


def unmark_placeholder(model: SlideModel, object_id: str) -> Command:
    """The command that makes a placeholder a free object of its layout again: what the slides hold in its place stays
    as a free box where it stands, an empty box goes (D1544). ``Refusal`` for a picture placeholder, which has no
    picture to stand as a free object with: it is deleted instead."""
    obj = model.get_object(object_id)
    if not purpose_of(obj):
        raise Refusal("this object is not a placeholder")
    if obj.body.kind == "image":
        raise Refusal("a picture placeholder has no picture to keep: delete it instead")
    return Batch((*_freeing(model, obj), SetPlaceholder(object_id, "")))


def remove_from_layout(model: SlideModel, object_id: str) -> Command:
    """The command that takes an object of a layout away. If it is a placeholder, what the slides hold in its place
    stays as a free box where it stands, and an empty box goes with it (D1544)."""
    obj = model.get_object(object_id)
    if obj.holder not in model.layouts:
        raise ValueError("this object is not on a layout")
    return Batch((*_freeing(model, obj), RemoveObject(object_id)))


def _freeing(model: SlideModel, placeholder: SlideObject) -> list[Command]:
    """The steps that free the boxes of the slides bound to ``placeholder``: an empty one is taken away, one that holds
    something is no longer bound and stays where it stands."""
    steps: list[Command] = []
    for slide in model.slides_following(placeholder.holder):
        bound = [obj for obj in model.objects_on(slide) if binding_of(obj) == placeholder.id]
        steps += [RemoveObject(obj.id) for obj in bound if is_empty(obj)]
        if kept := tuple((obj.id, "") for obj in bound if not is_empty(obj)):
            steps.append(SetSlideLayout(slide, placeholder.holder, kept))
    return steps


def _boxes_for(model: SlideModel, placeholder: SlideObject) -> list[Command]:
    """An empty box bound to ``placeholder`` for every slide that follows its layout, in its place."""
    chosen: set[str] = {placeholder.id}
    return [_box(model, placeholder, slide, chosen) for slide in model.slides_following(placeholder.holder)]


def _box(model: SlideModel, placeholder: SlideObject, slide: str, chosen: set[str]) -> Command:
    """The step that puts an empty box bound to ``placeholder`` on ``slide`` (see :func:`_empty_box`)."""
    box = _empty_box(model, placeholder, slide, chosen)
    return AddObject(box.body, box.anchor.to_data())


def empty_boxes(model: SlideModel, slide: str, layout: str) -> list[SlideObject]:
    """An empty box for every placeholder of ``layout``, for ``slide``, in its place, back to front as the layout has
    them (E10.5): what a new slide on the layout holds."""
    chosen: set[str] = set()
    return [_empty_box(model, obj, slide, chosen) for obj in model.painting_order(layout) if obj.anchor.purpose]


def _empty_box(model: SlideModel, placeholder: SlideObject, slide: str, chosen: set[str]) -> SlideObject:
    """An empty box bound to ``placeholder`` on ``slide``, in its place, with an id that is not in ``chosen``, which
    gets it."""
    box_id = free_id(model, placeholder.id, chosen)
    chosen.add(box_id)
    anchor = SlideAnchor(slide, placeholder.anchor.x, placeholder.anchor.y, bound_to_placeholder=placeholder.id)
    return VisualObject(_emptied(placeholder.body, box_id), anchor)


def _emptied(body: ObjectBody, object_id: str) -> ObjectBody:
    """A box like ``body`` with nothing a person put in it: no words, no picture, no name, no description."""
    if body.kind == "image":
        return replace(_without_picture(body), id=object_id, name="")
    words = paragraph_for(object_id, body.paragraph.style) if body.paragraph is not None else None
    return replace(body, id=object_id, name="", description="", paragraph=words)


def _without_picture(body: ObjectBody) -> ObjectBody:
    """An image body without its picture: the place for one (D1543)."""
    return replace(body, ref=None, imported=None, description="")


def _copied(
    model: SlideModel, parent: str, layout_id: str, leaving_out: str = ""
) -> tuple[dict[str, str], list[Command]]:
    """The ids of the copies of the objects of ``parent`` on the layout ``layout_id``, by the id of each original, and
    the steps that add them, back to front: each copy is put in front of those before it, so the copy lies as the
    layout does (D1740). ``leaving_out`` is the id of an object not copied."""
    kept = [obj for obj in model.painting_order(parent) if obj.id != leaving_out]
    copies: dict[str, str] = {}
    for obj in kept:
        copies[obj.id] = free_id(model, obj.id, set(copies.values()))
    steps: list[Command] = []
    for obj in kept:
        body = obj.body
        if body.paragraph is not None:
            body = replace(body, paragraph=replace(body.paragraph, id=copies[obj.id]))
        anchor = replace(obj.anchor, slide=layout_id, copied_from=obj.id)
        steps.append(AddObject(replace(body, id=copies[obj.id], name=""), anchor.to_data()))
    return copies, steps


def _one(steps: tuple[Command, ...]) -> Command:
    """The one step, or the steps as a batch."""
    return steps[0] if len(steps) == 1 else Batch(steps)


def _forgotten(model: SlideModel, layout: str, leaving: set[str]) -> list[Command]:
    """The steps that take ``layout`` away once the slides in ``leaving`` no longer follow it: if it is provisional and
    nobody named it, and no other slide follows it (D1536)."""
    if not model.layouts[layout].to_name or set(model.slides_following(layout)) - leaving:
        return []
    return [*(RemoveObject(obj.id) for obj in model.objects_on(layout)), RemoveLayout(layout)]


class _Belonging(NamedTuple):
    """What a change to an object of a slide is about (see :func:`_belonging`)."""

    layout: str  # the layout the slide follows
    own: bool  # a slide's own object bound to the layout, not an object of the layout seen on the slide
    layout_object: str  # the object of the layout the change belongs to


def _belonging(model: SlideModel, slide: str, change: Command) -> _Belonging:
    """What a change to an object of a slide is about: the layout the slide follows, whether the object is a slide's
    own object that is bound to the layout (not an object of the layout seen on the slide), and the object of the
    layout it belongs to. ``ValueError`` if the change is not one that belongs to a layout, or the object is not the
    layout's."""
    if not _changed_id(change):
        raise ValueError("this change does not belong to a layout")
    parent = model.layout_of(slide)
    target = model.get_object(_changed_id(change))
    on_slide = target.holder == slide and target.anchor.bound_to_placeholder in model.stack_of(parent)
    if not on_slide and target.holder != parent:
        raise ValueError("this object does not belong to the layout of its slide")
    return _Belonging(parent, on_slide, target.anchor.bound_to_placeholder if on_slide else target.id)


def _retargeted(change: Command, object_id: str, layout_id: str) -> Command:
    """``change`` as made to the object ``object_id`` of the layout ``layout_id``."""
    if not isinstance(change, _DEVIATIONS):  # its words (see _written)
        steps = change.commands if isinstance(change, Batch) else (change,)
        return Batch(tuple(replace(step, paragraph=object_id) for step in steps), "Edit text")  # type: ignore[type-var]
    if isinstance(change, MoveObject | ResizeObject):
        return replace(change, id=object_id, anchor={**change.anchor, "holder": layout_id})
    if isinstance(change, RotateObject) and change.anchor is not None:
        return replace(change, id=object_id, anchor={**change.anchor, "holder": layout_id})
    return replace(change, id=object_id)  # type: ignore[type-var, unused-ignore]  # every change here is a dataclass with an id


def _next_layout(model: SlideModel, parent: str) -> tuple[str, str]:
    """The id and the name of the layout that deviates from ``parent``: the next free id ``l1``, ``l2``…, and the name
    of the layout with a number, the first that is free. A deviation that nobody named yet is counted on from the layout
    it came from ("Two lists 2" gives "Two lists 3"); a name a person gave stays whole ("Top 10" gives "Top 10 2")."""
    layout = model.layouts[parent]
    base_name = re.sub(r" \d+$", "", layout.name) if layout.to_name else layout.name
    taken = {other.name.casefold() for other in model.layouts}
    number = 2
    while f"{base_name} {number}".casefold() in taken:
        number += 1
    return free_id(model, "l", set(), start=1), f"{base_name} {number}"


def free_id(model: SlideModel, base: str, chosen: set[str], start: int = 2) -> str:
    """An id of the form ``base-N`` (``baseN`` for the layouts' ``l``) that no object, slide or layout has and that is
    not one of ``chosen`` already."""
    stem = re.sub(r"-\d+$", "", base)
    joint = "" if base == "l" else "-"
    number = start
    while (
        (candidate := f"{stem}{joint}{number}") in model.objects
        or candidate in model.slides
        or candidate in model.layouts
        or candidate in chosen
    ):
        number += 1
    return candidate
