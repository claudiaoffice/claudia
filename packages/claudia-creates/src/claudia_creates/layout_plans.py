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
    MoveObject,
    ObjectBody,
    Refusal,
    RemoveObject,
    ResizeObject,
    RotateObject,
    SetObjectStyle,
    SlideAnchor,
    paragraph_for,
)

from .commands import RemoveSlide
from .layout_commands import DefineLayout, RemoveLayout, SetPlaceholder, SetSlideLayout
from .model import SlideModel, SlideObject, binding_of, is_empty, purpose_of

#: The kinds of object a placeholder is (E10.27): a text box (also for a list, by the style of its words) or a picture.
PLACEHOLDER_KINDS = ("text", "image")

#: The changes to an object that belong to the layout when the object does (E10.5): its place and size, its look, its
#: turn, and taking it away. What is written in it is not among them.
_DEVIATIONS = (MoveObject, ResizeObject, RotateObject, SetObjectStyle, RemoveObject)


def set_layout_command(model: SlideModel, slide: str, layout: str) -> Command:
    """The command that lets a slide follow ``layout``: what is bound to a placeholder follows the placeholder with
    the same purpose on the new layout, and where there is none it becomes a free box where it stands (E10.4). A
    provisional layout that nobody follows then and nobody named goes with the step (D1536)."""
    left = model.layout_of(slide)
    return _one((_follow(model, slide, layout), *_forgotten(model, left, {slide})))


def remove_slide_command(model: SlideModel, slide: str) -> Command:
    """The command that takes a slide away with its objects, and the provisional layout it was the last to follow if
    nobody named that (D1536)."""
    objects = tuple(RemoveObject(obj.id) for obj in model.objects_on(slide))
    return _one((*objects, RemoveSlide(slide), *_forgotten(model, model.layout_of(slide), {slide})))


def _follow(model: SlideModel, slide: str, layout: str) -> SetSlideLayout:
    """The step that lets ``slide`` follow ``layout``, with every bound object rebound by purpose."""
    by_purpose = {obj.anchor.purpose: obj.id for obj in model.objects_on(layout) if obj.anchor.purpose}
    rebind = tuple(
        (obj.id, by_purpose.get(model.objects[obj.anchor.bound_to_placeholder].anchor.purpose, ""))
        for obj in model.objects_on(slide)
        if obj.anchor.bound_to_placeholder in model.objects
    )
    return SetSlideLayout(slide, layout, rebind)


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
    steps: list[Command] = [DefineLayout(layout_id, name, to_name=True), *adding]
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


def delete_layout(model: SlideModel, layout: str, move_to: str) -> Command:
    """The command that takes a layout away: the slides that follow it follow ``move_to`` instead (their objects go to
    the placeholders with the same purpose, or stay as free boxes), and what is on the layout goes with it (E10.4)."""
    if move_to == layout:
        raise ValueError("the slides cannot move to the layout that is taken away")
    model.layouts.require(move_to)
    steps: list[Command] = [_follow(model, slide, move_to) for slide in model.slides_following(layout)]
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
    steps: list[Command] = []
    chosen: set[str] = {placeholder.id}
    for slide in model.slides_following(placeholder.holder):
        box_id = free_id(model, placeholder.id, chosen)
        chosen.add(box_id)
        anchor = SlideAnchor(slide, placeholder.anchor.x, placeholder.anchor.y, bound_to_placeholder=placeholder.id)
        steps.append(AddObject(_emptied(placeholder.body, box_id), anchor.to_data()))
    return steps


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
        anchor = replace(obj.anchor, slide=layout_id)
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
    if not isinstance(change, _DEVIATIONS):
        raise ValueError("this change does not belong to a layout")
    parent = model.layout_of(slide)
    target = model.get_object(change.id)
    on_slide = target.holder == slide and target.anchor.bound_to_placeholder in model.stack_of(parent)
    if not on_slide and target.holder != parent:
        raise ValueError("this object does not belong to the layout of its slide")
    return _Belonging(parent, on_slide, target.anchor.bound_to_placeholder if on_slide else target.id)


def _retargeted(change: Command, object_id: str, layout_id: str) -> Command:
    """``change`` as made to the object ``object_id`` of the layout ``layout_id``."""
    if isinstance(change, MoveObject | ResizeObject):
        return replace(change, id=object_id, anchor={**change.anchor, "holder": layout_id})
    if isinstance(change, RotateObject) and change.anchor is not None:
        return replace(change, id=object_id, anchor={**change.anchor, "holder": layout_id})
    return replace(change, id=object_id)  # type: ignore[type-var]  # every change here is a dataclass with an id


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
