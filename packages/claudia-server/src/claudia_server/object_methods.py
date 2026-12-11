"""The methods that change one object, the same in every app that holds objects (CODE-27, D177).

The kernel's object layer is one for all apps (:class:`claudia_core.ObjectModel`): place an object, move it, size it,
turn it, describe it, take it away. These are its wire methods, registered once. What differs is only *where* an
object is: a cell of a sheet, a point on a slide, a character of a text. An app says that with a :class:`Placement`,
and :func:`add_object_methods` (and :func:`claudia_server.containers.add_container_methods`) build the rest from it.

What stays with an app is what is really its own: creates' shapes and text boxes (``add_object``, ``set_text``,
``set_snap``), computes' charts, composes' paragraphs. A rule that differs by app, such as a turned object staying
on its slide (D1022), is the kernel's, in the model's own ``turn_command``."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

from claudia_core import (
    ARRANGE_TO,
    MAX_SELECTION,
    AddObject,
    Batch,
    Command,
    DefineAsset,
    DescribeObject,
    GroupAnchor,
    ImageImport,
    MoveObject,
    ObjectBody,
    ObjectModel,
    RemoveObject,
    ResizeObject,
    VisualObject,
    decode_image,
    new_object_size,
)
from claudia_core.asset_store import IMAGE
from claudia_core.clock import utc_now

from .i18n import msg
from .images import image_bytes, picture_words
from .protocol import Context, Effect, MethodTable, RequestError
from .thing_names import default_name, default_names
from .wire import current_revision, done, fresh_id

IMAGE_STYLE = "plain-image"
PICTURE = "w:int h:int data:image alt:str source_name:str source_path:str? decorative:bool? fit:bool?"


@dataclass(frozen=True)
class Placement:
    """How one app says where an object is: its words on the wire and how they become an anchor.

    ``new`` are the words that place a new object (``"sheet:str row:int col:int"``), ``move`` those of
    ``move_object`` besides the id, ``frame`` those of ``resize_object`` besides the id and the size (``""``: a new
    size leaves the anchor as it is). ``anchor(model, held, **words)`` makes the anchor's plain data from them;
    ``held`` is the object's anchor today, ``None`` for a new object, so an app can keep what the words leave out (the
    sheet, the slide, the offset from a character). It raises :class:`~claudia_server.protocol.RequestError` for a
    place that is not there. ``says`` adds to a method's help, per method, what that app's words mean. ``seen_on`` are
    the words with which a change of an object names where the person sees it, when that is not where it is (a
    presentation: the slide a logo of its layout is changed on, E10.5; ``""``: none)."""

    new: str
    move: str
    frame: str
    anchor: Callable[..., dict]
    says: Mapping[str, str] = field(default_factory=dict)
    seen_on: str = ""

    def help(self, method: str, text: str) -> str:
        """``text`` with this app's own words about ``method`` after it."""
        return " ".join(part for part in (text, self.says.get(method, "")) if part)


def spec(*parts: str) -> str:
    return " ".join(part for part in parts if part)


def _documented[F: Callable](fn: F, doc: str) -> F:
    fn.__doc__ = doc
    return fn


def add_object_methods(
    table: MethodTable,
    *,
    model_of: Callable[[Context], ObjectModel],
    placement: Placement,
) -> None:
    """Register ``images``, ``add_image``, ``describe_object``, ``move_object``, ``resize_object``, ``rotate_object``,
    ``restack_object`` and ``remove_object`` on ``table``, the methods for several objects at once, and the ``image``
    parameter kind they take."""
    table.kind("image")(image_bytes)
    say = placement.help

    def images(ctx: Context) -> list[dict]:
        return model_of(ctx).images.to_data()

    table.method("images", effect=Effect.VIEW)(
        _documented(
            images,
            say(
                "images",
                "The decoded image assets this document has taken in (and what its image objects are drawn with), "
                "each as `{id, format, width, height, animated, data, first_frame}` (`data`/`first_frame` are "
                "base64). There is no library to pick from: an image always comes in through `add_image`.",
            ),
        )
    )

    def add_image(
        ctx: Context, *, w, h, data, alt, source_name, source_path, decorative, base, fit=None, **where
    ) -> dict:
        model = model_of(ctx)
        anchor = placement.anchor(model, None, **where)
        words = picture_words(alt, bool(decorative))
        asset = decode_image(data)
        if fit:  # a new picture from a file: within w × h, at least as tall as the body text, in its room (D1332)
            w, h = new_object_size(
                w,
                h,
                asset.width,
                asset.height,
                least=model.least_new_size(),
                room=model.room_for_new_object(model.anchor_from_data(anchor)),
                smallest=model.min_object_size,
            )
        steps: list = [] if asset.id in model.images else [DefineAsset(IMAGE.name, asset.to_data())]
        imported = picture_import(ctx, asset.id, words, source_name, source_path)
        object_id = fresh_id("o", model.objects)
        body = ObjectBody(
            object_id,
            "image",
            w,
            h,
            IMAGE_STYLE,
            ref=asset.id,
            imported=imported,
            decorative=bool(decorative),
            name=default_name(ctx, "image"),
        )
        steps.append(AddObject(body, anchor))
        command = steps[0] if len(steps) == 1 else Batch(tuple(steps), name="Add image")
        return done(ctx, command, base, object=object_id)

    table.method("add_image", spec(placement.new, PICTURE, "base:revision?"), write=True, effect=Effect.COMMAND)(
        _documented(
            add_image,
            say(
                "add_image",
                "Import a picture from disk and place it: `data` is the file's bytes, base64. `alt` is a "
                "short, required description of what it shows — unless the picture is only `decorative` (a "
                "flourish, a divider), when it has none and `alt` is empty. `source_name` is the file name as the "
                "client has it; `source_path` is its full path if the client knows it and the person wants it saved "
                '(everyone who can open the document reads it), otherwise `null` or `""` (a plain web browser '
                "never knows it, for its own security). Returns the new object's id and the revision. The "
                "image keeps its own proportions. With `fit`, `w` and `h` are only the most it may take: it is "
                "shown at its own size within them, but at least as tall as the body text's letters and no wider "
                "than the room it has, with its proportions (D1332); without, it is shown at `w` × `h`.",
            ),
        )
    )

    def describe_object(ctx: Context, *, id, description, decorative, base) -> dict:  # noqa: A002 - the wire name
        if model_of(ctx).get_object(id).body.kind == "image":
            picture_words(description, bool(decorative))
        return done(ctx, DescribeObject(id, description, bool(decorative)), base)

    table.method(
        "describe_object", "id:str description:text decorative:bool? base:revision?", write=True, effect=Effect.COMMAND
    )(
        _documented(
            describe_object,
            say(
                "describe_object",
                "Say what an object is to someone who cannot see it (`description`, a short sentence), or that it is "
                "only decoration (`decorative` true, and then no description). A picture needs one or the other.",
            ),
        )
    )

    def move_object(ctx: Context, *, id, base, slide="", **where) -> dict:  # noqa: A002
        model = model_of(ctx)
        held = model.get_object(id).anchor
        if isinstance(held, GroupAnchor):  # a member: its place in its group, which is refitted (D1746)
            anchor = placement.anchor(model, held, **where)
            return done(ctx, model.member_command(id, anchor["x"], anchor["y"]), base)
        return done(ctx, planned(model, MoveObject(id, placement.anchor(model, held, **where)), slide), base)

    table.method(
        "move_object",
        spec("id:str", placement.move, "base:revision?", placement.seen_on),
        write=True,
        effect=Effect.COMMAND,
    )(_documented(move_object, say("move_object", "Move an object; its size stays.")))

    def resize_object(ctx: Context, *, id, w, h, base, slide="", **frame) -> dict:  # noqa: A002
        model = model_of(ctx)
        held = model.get_object(id).anchor
        anchor = placement.anchor(model, held, **frame) if placement.frame else held.to_data()
        if isinstance(held, GroupAnchor):  # a member: its group is refitted (D1746)
            return done(ctx, model.member_resize_command(id, anchor["x"], anchor["y"], w, h), base)
        if model.is_group(id):  # a group: its members scale with it (D1746)
            x, y = model.corner_of(VisualObject(model.get_object(id).body, model.read_anchor(anchor)))
            return done(ctx, model.scale_command(id, x, y, w, h), base)
        return done(ctx, planned(model, ResizeObject(id, anchor, w, h), slide), base)

    table.method(
        "resize_object",
        spec("id:str", placement.frame, "w:int h:int base:revision?", placement.seen_on),
        write=True,
        effect=Effect.COMMAND,
    )(
        _documented(
            resize_object,
            say(
                "resize_object",
                "Give an object a new size. An image keeps its own proportions, so `w` and `h` must match them.",
            ),
        )
    )

    def rotate_object(ctx: Context, *, id, rotation, base, slide="") -> dict:  # noqa: A002
        model = model_of(ctx)
        return done(ctx, planned(model, model.turn_command(id, rotation), slide), base)

    table.method(
        "rotate_object",
        spec("id:str rotation:int base:revision?", placement.seen_on),
        write=True,
        effect=Effect.COMMAND,
    )(
        _documented(
            rotate_object,
            say(
                "rotate_object",
                "Turn an object about its centre to `rotation` whole degrees clockwise; any whole number does (-20 is "
                "340). A chart and a table do not turn.",
            ),
        )
    )

    def restack_object(ctx: Context, *, id, place, base) -> dict:  # noqa: A002
        command = model_of(ctx).restack_command(id, place)
        if command is None:
            return _unchanged(ctx)  # it lies there already: no step
        return done(ctx, command, base)

    table.method("restack_object", "id:str place:int base:revision?", write=True, effect=Effect.COMMAND)(
        _documented(
            restack_object,
            say(
                "restack_object",
                "Put an object at `place` of the stack it lies in, counted from the front (0 is the front; the last "
                "place, one less than the number of objects in the stack, is the back). A place it has already is no "
                "step.",
            ),
        )
    )

    def remove_object(ctx: Context, *, id, base, slide="") -> dict:  # noqa: A002
        model = model_of(ctx)
        return done(ctx, _removal(model, id, slide), base)

    table.method("remove_object", spec("id:str base:revision?", placement.seen_on), write=True, effect=Effect.COMMAND)(
        _documented(
            remove_object,
            say(
                "remove_object",
                "Take an object away. Undo brings it back where it was, in the same place of the stacking order.",
            ),
        )
    )
    _add_several_methods(table, model_of=model_of, placement=placement)
    _add_group_methods(table, model_of=model_of, placement=placement)
    _add_paste_method(table, model_of=model_of, placement=placement)


def picture_import(ctx: Context, asset: str, words: str, source_name: str, source_path: str | None) -> ImageImport:
    """The record of a picture imported from disk now by the person on ``ctx``: what it shows (``words``, see
    ``picture_words``), and the file it came from."""
    return ImageImport.from_data(
        {
            "asset": asset,
            "alt": words,
            "imported_by": ctx.user,
            "imported_at": utc_now(),
            "source": "disk",
            "source_name": source_name,
            "source_path": source_path,
        }
    )


def planned(model: ObjectModel, command: Command, slide: str) -> Command:
    """``command`` as the model plans it when a person makes it, seen on ``slide`` (``""``: where it is), E10.5;
    ``command_error`` in words for a slide it cannot be seen on."""
    try:
        return model.planned(command, slide)
    except ValueError:
        raise RequestError("command_error", msg("This object is not on that slide's layout.")) from None


def _removal(model: ObjectModel, object_id: str, slide: str) -> Command:
    """What taking an object away comes to: an object of a layout taken off the one ``slide`` it is seen on is offered,
    when the plan makes something else of it (E10.5); anything else is the model's removal."""
    if slide:
        plain = RemoveObject(object_id)
        if (offer := planned(model, plain, slide)) is not plain:
            return offer
    return planned(model, model.remove_command(object_id), "")


def _unchanged(ctx: Context) -> dict:
    """The answer of a method that had nothing to do: the revision as it is, and no step."""
    return {"revision": current_revision(ctx)}


def _add_arrange_methods(
    table: MethodTable,
    *,
    moved: Callable[[Context, object, str], Command],
    model_of: Callable[[Context], ObjectModel],
    placement: Placement,
) -> None:
    """The arrange bar's steps that resize (E10.37): ``size_objects``, ``fill_objects`` and ``stretch_objects``, each
    the sizes or frames the bar worked out as one command named for what was done, all or none (D2501); and those that
    only move (``_add_moving_methods``)."""
    say = placement.help
    _add_moving_methods(table, moved=moved, say=say)

    def resized(ctx: Context, frames: list, label: str) -> Command:
        """New sizes as one command named ``label``; a frame with ``x`` and ``y`` moves its anchor there too."""
        model = model_of(ctx)
        steps: list[Command] = []
        members: dict[str, tuple[int, int, int, int]] = {}  # resized in their groups' planes, refitted once (D1746)
        for frame in frames:
            object_id, w, h = _size({k: v for k, v in frame.items() if k not in ("x", "y")})
            held = model.get_object(object_id).anchor
            if "x" in frame:  # placed as move_object places it, its base left out
                words = table.bound("move_object", {"id": object_id, "x": frame["x"], "y": frame["y"]}, ctx.limits)
                words.pop("id"), words.pop("base")
                anchor = placement.anchor(model, held, **words)
            else:
                anchor = held.to_data()
            if isinstance(held, GroupAnchor):
                at = model.frame_in_holder(object_id)
                members[object_id] = (anchor["x"], anchor["y"], w, h) if "x" in frame else (at.x, at.y, w, h)
            elif model.is_group(object_id):  # a group: its members scale with it (D1746)
                x, y = model.corner_of(VisualObject(model.get_object(object_id).body, model.read_anchor(anchor)))
                steps.append(model.scale_command(object_id, x, y, w, h))
            else:
                steps.append(planned(model, ResizeObject(object_id, anchor, w, h), ""))
        if members:
            steps.append(model.members_resize_command(members))
        return Batch(tuple(steps), label)

    def size_objects(ctx: Context, *, sizes, measure, base) -> dict:
        if measure not in MEASURES:
            raise RequestError("bad_request", msg("a size names a measure: {measures}", measures=", ".join(MEASURES)))
        given = _several(sizes)
        if not all(isinstance(size, dict) and set(size) == {"id", "w", "h"} for size in given):
            raise RequestError("bad_request", msg("a size names an object's id and its w and h"))
        return done(ctx, resized(ctx, given, f"Made {_objects(given)} the same {measure}"), base)

    table.method("size_objects", "sizes:list measure:str base:revision?", write=True, effect=Effect.COMMAND)(
        _documented(
            size_objects,
            say(
                "size_objects",
                "Make several objects the same width, height or size as one step named for it (E10.37, D2504): "
                "`sizes` holds, for each, its `id` and new `w` and `h`, worked out by the arrange bar; each keeps its "
                "top-left corner, a group scales with its members. `measure` is width, height or size. All of them "
                "change, or none; if somebody else holds one, none (D2501).",
            ),
        )
    )

    def reached(verb: str):
        def reach_objects(ctx: Context, *, frames, axis, base) -> dict:
            if axis not in AXES:
                raise RequestError("bad_request", msg("a step names a direction: {axes}", axes=", ".join(AXES)))
            given = _several(frames)
            if not all(isinstance(frame, dict) and set(frame) == {"id", "x", "y", "w", "h"} for frame in given):
                raise RequestError("bad_request", msg("a frame names an object's id, its x and y, and its w and h"))
            return done(ctx, resized(ctx, given, f"{verb} {_objects(given)} {axis}"), base)

        return reach_objects

    for name, verb, what in (
        ("fill_objects", "Filled", "up to the anchor's near edge, closing the gap"),
        ("stretch_objects", "Stretched", "to the anchor's far edge, spanning it"),
    ):
        table.method(name, "frames:list axis:str base:revision?", write=True, effect=Effect.COMMAND)(
            _documented(
                reached(verb),
                say(
                    name,
                    f"Make several objects larger {what}, as one step named for it (E10.37, D2507): `frames` holds, "
                    "for each, its `id`, the new place of its anchor (`x`, `y`, as `move_object` takes them) and its "
                    "new `w` and `h`, worked out by the arrange bar; a group scales with its members. `axis` is across "
                    "or down. All of them change, or none; if somebody else holds one, none (D2501).",
                ),
            )
        )


def _add_moving_methods(
    table: MethodTable, *, moved: Callable[[Context, object, str], Command], say: Callable[[str, str], str]
) -> None:
    """The arrange bar's steps that only move (E10.37): ``align_objects``, ``distribute_objects``, ``stack_objects``,
    ``dock_objects`` and ``swap_objects``, each the moves the bar worked out as one command named for what was done,
    all or none (D2501)."""

    def named(ctx: Context, moves: object, label: str) -> Command:
        """The moves as one command named ``label``, even a single move."""
        command = moved(ctx, moves, label)
        return command if isinstance(command, Batch) else Batch((command,), label)

    def shifted(verb: str):
        def shift_objects(ctx: Context, *, moves, axis, base) -> dict:
            if axis not in AXES:
                raise RequestError("bad_request", msg("a step names a direction: {axes}", axes=", ".join(AXES)))
            return done(ctx, named(ctx, moves, f"{verb} {_objects(_several(moves))} {axis}"), base)

        return shift_objects

    for name, verb, what in (
        ("stack_objects", "Stacked", "edge to edge in the order they were picked (D2505)"),
        ("dock_objects", "Docked", "along until they touch the anchor, the nearest first (D2506)"),
    ):
        table.method(name, "moves:list axis:str base:revision?", write=True, effect=Effect.COMMAND)(
            _documented(
                shifted(verb),
                say(
                    name,
                    f"Move several objects {what}, as one step named for it (E10.37): `moves` as `move_objects` takes "
                    "them, worked out by the arrange bar, and `axis` across or down. All of them move, or none; if "
                    "somebody else holds one, none (D2501).",
                ),
            )
        )

    def swap_objects(ctx: Context, *, moves, base) -> dict:
        if len(_several(moves)) != 2:  # noqa: PLR2004 - a swap is of two
            raise RequestError("bad_request", msg("a swap moves two objects"))
        return done(ctx, named(ctx, moves, "Swapped 2 objects"), base)

    table.method("swap_objects", "moves:list base:revision?", write=True, effect=Effect.COMMAND)(
        _documented(
            swap_objects,
            say(
                "swap_objects",
                "Swap the places of two objects as one step (E10.37, D2508): `moves` as `move_objects` takes them, "
                "each to the top-left corner of the other's box, worked out by the arrange bar. Both move, or "
                "neither; if somebody else holds one, neither (D2501).",
            ),
        )
    )

    def align_objects(ctx: Context, *, moves, edge, base) -> dict:
        if edge not in ALIGNED_AT:
            raise RequestError("bad_request", msg("an alignment names an edge: {edges}", edges=", ".join(ALIGNED_AT)))
        return done(ctx, named(ctx, moves, f"Aligned {_objects(_several(moves))} {ALIGNED_AT[edge]}"), base)

    table.method("align_objects", "moves:list edge:str base:revision?", write=True, effect=Effect.COMMAND)(
        _documented(
            align_objects,
            say(
                "align_objects",
                "Align several objects as one step named for the alignment (E10.37): `moves` as `move_objects` "
                "takes them, worked out by the arrange bar, and `edge` the line they were aligned at (left, centre, "
                "right, top, middle or bottom). All of them move, or none; if somebody else holds one, none (D2501).",
            ),
        )
    )

    def distribute_objects(ctx: Context, *, moves, axis, gap, base) -> dict:
        if axis not in AXES:
            raise RequestError("bad_request", msg("a distribution names a direction: {axes}", axes=", ".join(AXES)))
        if gap is not None and gap < 0:
            raise RequestError("bad_request", msg("a gap is zero or more"))
        spacing = "evenly" if gap is None else f"{gap} apart"
        return done(ctx, named(ctx, moves, f"Distributed {_objects(_several(moves))} {axis}, {spacing}"), base)

    table.method(
        "distribute_objects", "moves:list axis:str gap:int? base:revision?", write=True, effect=Effect.COMMAND
    )(
        _documented(
            distribute_objects,
            say(
                "distribute_objects",
                "Space several objects out as one step named for it (E10.37, D2503): `moves` as `move_objects` "
                "takes them, worked out by the arrange bar, `axis` across or down, and `gap` the fixed gap in slide "
                "units, or none for evenly. All of them move, or none; if somebody else holds one, none (D2501).",
            ),
        )
    )


def _add_several_methods(
    table: MethodTable, *, model_of: Callable[[Context], ObjectModel], placement: Placement
) -> None:
    """Several objects at once (E10.34, D1745), one command and one entry each: ``move_objects``, ``remove_objects``
    and ``restack_objects``."""
    say = placement.help

    def moved(ctx: Context, moves: object, label: str) -> Command:
        """The moves as one command: ``label`` names it when it is more than one step."""
        model = model_of(ctx)
        steps: list[Command] = []
        members: dict[str, tuple[int, int]] = {}  # placed in their groups' planes, the groups refitted once (D1746)
        for move in _several(moves):
            words = table.bound("move_object", move, ctx.limits)  # each as move_object takes it, its base left out
            object_id, _base = words.pop("id"), words.pop("base")
            held = model.get_object(object_id).anchor
            anchor = placement.anchor(model, held, **words)
            if isinstance(held, GroupAnchor):
                members[object_id] = (anchor["x"], anchor["y"])
            else:
                steps.append(MoveObject(object_id, anchor))
        if members:
            steps.append(model.members_command(members))
        return steps[0] if len(steps) == 1 else Batch(tuple(steps), label)

    def move_objects(ctx: Context, *, moves, base) -> dict:
        return done(ctx, moved(ctx, moves, f"Moved {len(_several(moves))} objects"), base)

    _add_arrange_methods(table, moved=moved, model_of=model_of, placement=placement)

    table.method("move_objects", "moves:list base:revision?", write=True, effect=Effect.COMMAND)(
        _documented(
            move_objects,
            say(
                "move_objects",
                "Move several objects as one step: `moves` holds, for each, its `id` and its new place in the words "
                "of `move_object` (without `base`). All of them move, or none.",
            ),
        )
    )

    def remove_objects(ctx: Context, *, ids, base) -> dict:
        chosen = _ids(ids)
        model = model_of(ctx)
        steps = tuple(model.remove_command(object_id) for object_id in chosen)
        return done(ctx, steps[0] if len(steps) == 1 else Batch(steps, f"Removed {len(steps)} objects"), base)

    table.method("remove_objects", "ids:list base:revision?", write=True, effect=Effect.COMMAND)(
        _documented(
            remove_objects,
            say(
                "remove_objects",
                "Take several objects away as one step. Undo brings each back in its place of the stacking order.",
            ),
        )
    )

    def restack_objects(ctx: Context, *, ids, to, base) -> dict:
        if to not in ARRANGE_TO:
            raise RequestError("bad_request", msg("objects go to the front or the back"))
        command = model_of(ctx).arrange_command(_ids(ids), to)
        if command is None:
            return _unchanged(ctx)  # they lie there already: no step
        return done(ctx, command, base)

    table.method("restack_objects", "ids:list to:str base:revision?", write=True, effect=Effect.COMMAND)(
        _documented(
            restack_objects,
            say(
                "restack_objects",
                'Bring several objects to the front of their stack (`to` "front") or send them to the back ("back"), '
                "in the order they lie in among themselves, as one step. Where they lie already is no step.",
            ),
        )
    )

    def reorder_objects(ctx: Context, *, ids, base) -> dict:
        model = model_of(ctx)
        rows = _ids(ids)
        # a row a colleague holds can be passed, not moved (D1742): it keeps its place
        held = [i for i in rows if ctx.document.presence.conflicts(ctx.user, list(model.selection_of(i)))]
        command = model.reorder_command(rows, held)
        if command is None:
            return _unchanged(ctx)  # they lie in this order already: no step
        return done(ctx, command, base)

    table.method("reorder_objects", "ids:list base:revision?", write=True, effect=Effect.COMMAND)(
        _documented(
            reorder_objects,
            say(
                "reorder_objects",
                "Put objects of one stack in this order, front first, as one step: they take the places they have "
                "among themselves, so an object not named keeps its place, and so does one a colleague holds (the "
                "Objects here list). The order they lie in already is no step.",
            ),
        )
    )


def _add_group_methods(table: MethodTable, *, model_of: Callable[[Context], ObjectModel], placement: Placement) -> None:
    """Groups (E10.34, D1746, D1747): ``group_objects`` and ``ungroup_object``, one command and one entry each."""
    say = placement.help

    def group_objects(ctx: Context, *, ids, base) -> dict:
        model = model_of(ctx)
        group_id = fresh_id("o", model.objects)
        command = model.group_command(_ids(ids), group_id, default_name(ctx, "group"))
        return done(ctx, command, base, group=group_id)

    table.method("group_objects", "ids:list base:revision?", write=True, effect=Effect.COMMAND)(
        _documented(
            group_objects,
            say(
                "group_objects",
                "Make a group of two or more objects of one slide, sheet or group: the group lies where the front-most "
                'of them lay, they keep their order in it, and it gets the first free name "Group n". Answers with '
                "its id as `group`.",
            ),
        )
    )

    def ungroup_object(ctx: Context, *, id, base) -> dict:  # noqa: A002
        return done(ctx, model_of(ctx).ungroup_command(id), base)

    table.method("ungroup_object", "id:str base:revision?", write=True, effect=Effect.COMMAND)(
        _documented(
            ungroup_object,
            say(
                "ungroup_object",
                "Let a group go: its members take its place, in their order, where they lie now (a turned group's turn "
                "is added to their own).",
            ),
        )
    )

    def drop_object(ctx: Context, *, id, on, base) -> dict:  # noqa: A002
        model = model_of(ctx)
        group_id = fresh_id("o", model.objects)
        command, joined = model.drop_command(id, on, group_id, default_name(ctx, "group"))
        return done(ctx, command, base, group=None if joined else group_id, joined=joined)

    table.method("drop_object", "id:str on:str base:revision?", write=True, effect=Effect.COMMAND)(
        _documented(
            drop_object,
            say(
                "drop_object",
                "What a row of the Objects here list dropped on the middle of another row does, in one step: where "
                "exactly one of the two is a group, the other joins it as its last member (answered as `joined`); two "
                "objects or two groups make a new group with the first free name (answered as `group`); an object "
                "dropped on a member makes a group inside that member's group.",
            ),
        )
    )

    def take_out_object(ctx: Context, *, id, base) -> dict:  # noqa: A002
        model = model_of(ctx)
        group_id = model.get_object(id).holder
        answer = done(ctx, model.take_out_command(id), base)
        return {**answer, "gone": None if group_id in model.objects else group_id}

    table.method("take_out_object", "id:str base:revision?", write=True, effect=Effect.COMMAND)(
        _documented(
            take_out_object,
            say(
                "take_out_object",
                "Take a member out of its group: it lies right behind the group, where it lies now, and the group fits "
                "the rest; a group left with one object goes (answered as `gone`).",
            ),
        )
    )


def _add_paste_method(table: MethodTable, *, model_of: Callable[[Context], ObjectModel], placement: Placement) -> None:
    """Paste (E10.34, D1751): objects copied, a group with what it holds, put back whole as new objects."""
    say = placement.help

    def paste_objects(ctx: Context, *, objects, holder, base) -> dict:
        model = model_of(ctx)
        trees = [_tree(item) for item in _several(objects)]
        everything = [data for root, members in trees for data in (root, *members)]
        taken = set(model.objects)
        new_ids: dict[str, str] = {}
        for data in everything:
            new_ids[str(data.get("id"))] = fresh_id("o", taken | set(new_ids.values()))
        kinds = [str(data.get("kind")) for data in everything]
        name_of = dict(zip((str(data.get("id")) for data in everything), default_names(ctx, kinds), strict=True))
        roots = [_renewed(root, new_ids, name_of[str(root.get("id"))]) for root, _members in trees]
        placed = [(_read_anchor(model, {**anchor, "holder": holder}), body) for body, anchor in roots]
        anchors = model.paste_anchors(placed)
        steps = []
        # the back one first, each put in front: they keep their order
        for (_root, members), (body, _), anchor in reversed(list(zip(trees, roots, anchors, strict=True))):
            inside = []
            for member in members:
                member_body, member_anchor = _renewed(member, new_ids, name_of[str(member.get("id"))])
                held_by = str(member_anchor.get("holder"))
                member_anchor["holder"] = new_ids.get(held_by, held_by)
                inside.append({**member_body.to_data(), "anchor": member_anchor})
            steps.append(AddObject(body, anchor.to_data(), 0, tuple(inside)))
        pasted = [new_ids[str(root.get("id"))] for root, _members in trees]
        return done(ctx, Batch(tuple(steps), "Paste"), base, objects=pasted)

    table.method("paste_objects", "objects:list holder:str base:revision?", write=True, effect=Effect.COMMAND)(
        _documented(
            paste_objects,
            say(
                "paste_objects",
                "Put copied objects on `holder` (a slide, a sheet) in front of everything, in their order, in one "
                "step: each of `objects` is `{object, members}`, an object as `slide` sends it and, for a group, "
                "what it holds in the order the group lists it. Everything gets a new id and the first free "
                'generic name ("Group 2", "Shape 4"). Answers with the new ids as `objects`.',
            ),
        )
    )


def _tree(item: object) -> tuple[dict, list[dict]]:
    """An object copied and what it holds, as a paste sends them; ``bad_request`` for anything else."""
    if (
        not isinstance(item, dict)
        or not isinstance(item.get("object"), dict)
        or not isinstance(item.get("members", []), list)
    ):
        raise RequestError("bad_request", msg("a pasted object is an object and the members it holds"))
    members = item.get("members", [])
    if not all(isinstance(m, dict) for m in members):
        raise RequestError("bad_request", msg("a pasted object is an object and the members it holds"))
    return item["object"], members


def _renewed(data: dict, new_ids: dict[str, str], name: str) -> tuple[ObjectBody, dict]:
    """A copied object's body with its new id and name (its words' paragraph has the object's id), and its anchor."""
    fields = {key: value for key, value in data.items() if key != "anchor"}
    new_id = new_ids[str(data.get("id"))]
    paragraph = fields.get("paragraph")
    if isinstance(paragraph, dict):
        fields["paragraph"] = {**paragraph, "id": new_id}
    try:
        body = ObjectBody.from_data({**fields, "id": new_id, "name": name})
    except (KeyError, TypeError, ValueError) as error:
        raise RequestError("bad_request", msg("a pasted object is an object as the document sends it")) from error
    anchor = data.get("anchor")
    if not isinstance(anchor, dict):
        raise RequestError("bad_request", msg("a pasted object is an object as the document sends it"))
    return body, dict(anchor)


def _read_anchor(model: Any, data: dict) -> Any:
    """A pasted object's anchor, or ``bad_request``."""
    try:
        return model.read_anchor(data)
    except (KeyError, TypeError, ValueError) as error:
        raise RequestError("bad_request", msg("a pasted object is an object as the document sends it")) from error


ALIGNED_AT = {
    "left": "at the left",
    "centre": "on the centre",
    "right": "at the right",
    "top": "at the top",
    "middle": "on the middle",
    "bottom": "at the bottom",
}
"""The edges ``align_objects`` takes (E10.37), each with the words its step is named with in the history."""

AXES = ("across", "down")
"""The directions ``distribute_objects`` takes (E10.37): left to right, top to bottom."""

MEASURES = ("width", "height", "size")
"""What ``size_objects`` makes the objects alike in (E10.37)."""


def _several(items: object) -> list:
    """A list of one to ``MAX_SELECTION`` items, or ``bad_request``."""
    if not isinstance(items, list) or not 1 <= len(items) <= MAX_SELECTION:
        raise RequestError("bad_request", msg("name one to {limit} objects", limit=MAX_SELECTION))
    return items


def _objects(items: list) -> str:
    """ "1 object" or "n objects", for a step's name in the history."""
    return "1 object" if len(items) == 1 else f"{len(items)} objects"


def _size(size: object) -> tuple[str, int, int]:
    """An object's id and its new width and height, each one or more, or ``bad_request``."""
    if not isinstance(size, dict) or set(size) != {"id", "w", "h"} or not isinstance(size["id"], str):
        raise RequestError("bad_request", msg("a size names an object's id and its w and h"))
    w, h = size["w"], size["h"]
    if not all(isinstance(n, int) and not isinstance(n, bool) and n >= 1 for n in (w, h)):
        raise RequestError("bad_request", msg("a width and a height are whole numbers of one or more"))
    return size["id"], w, h


def _ids(ids: object) -> list[str]:
    """Object ids, each once, in the order given."""
    chosen = _several(ids)
    if not all(isinstance(object_id, str) for object_id in chosen):
        raise RequestError("bad_request", msg("an object is named by its id"))
    return list(dict.fromkeys(chosen))


__all__ = ["Placement", "add_object_methods", "spec"]
