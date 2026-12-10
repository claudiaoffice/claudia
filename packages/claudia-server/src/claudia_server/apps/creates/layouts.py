"""What the layout editor of a presentation reads and does (E10.27, D1545-D1547): ``layouts`` and ``layout`` read them,
``new_layout`` makes one as a copy, ``name_layout`` names one (E10.5), ``describe_layout`` says what one is for,
``add_placeholder``, ``mark_placeholder`` and ``unmark_placeholder`` make and unmake placeholders, and
``set_slide_layout`` lets a slide follow a layout (E10.4).

The objects on a layout are moved, sized, styled and taken away with the ordinary object methods, which take a layout
id where they take a slide id (D1545). Who else edits a layout is ``presence`` with the layout's id as the holder of
the region (D1547)."""

from __future__ import annotations

from claudia_core import ObjectBody, decode_image, paragraph_for
from claudia_creates import DescribeLayout, SlideAnchor, SlideModel, SlideObject, VisualObject
from claudia_creates.layout_plans import (
    add_placeholder,
    copy_layout,
    mark_placeholder,
    name_layout,
    put_picture,
    set_layout_command,
    unmark_placeholder,
    update_layout_instead,
)

from ...i18n import localized, msg
from ...images import picture_words
from ...object_methods import IMAGE_STYLE, picture_import
from ...protocol import Context, Effect, MethodTable, RequestError
from ...shape_methods import PARAGRAPH_STYLE_OF_KIND, STYLE_OF_KIND
from ...thing_names import default_name
from ...wire import current_revision, done, fresh_id

#: The kinds of placeholder ``add_placeholder`` makes, and the kind of object each is.
PLACEHOLDER_KINDS = {"text": "text", "picture": "image"}


def add_layout_methods(table: MethodTable, *, model_of) -> None:  # noqa: ANN001 - the app's own accessor
    """Add the layout methods to the method table of presentations."""

    @table.method("layouts", effect=Effect.READ)
    def _layouts(ctx: Context):
        """The layouts in the order a person sees them, each as `{id, name, purpose, origin, hidden, slides, to_name}`:
        what it is for (`""`: not said), where it comes from (`builtin`, `template` or `document`; a built-in one is
        not changed), whether it is kept out of the choice of a slide's layout, how many slides follow it, and whether
        it is a provisional layout nobody named yet (E10.5: a change on a slide made it, and the offer is open), and the
        layout such a one was copied from (`parent`, `""` for none)."""
        deck: SlideModel = model_of(ctx)
        return [_summary(deck, layout.id) for layout in deck.layouts]

    @table.method("layout", "layout:str", effect=Effect.READ)
    def _layout(ctx: Context, *, layout):
        """One layout as `{revision, layout, objects}` like `slide`, and what `layouts` says of it: its objects, the
        one in front first as in `slide` (D1740), with a placeholder's `purpose` in its `anchor`. `command_error` for
        an unknown layout."""
        deck: SlideModel = model_of(ctx)
        _require(deck, layout)
        return {
            "revision": current_revision(ctx),
            "layout": layout,
            "objects": [obj.to_data() for obj in deck.all_on(layout)],
            **{key: value for key, value in _summary(deck, layout).items() if key != "id"},
        }

    @table.method("new_layout", "copy_of:str name:str purpose:text base:revision?", write=True, effect=Effect.COMMAND)
    def _new_layout(ctx: Context, *, copy_of, name, purpose, base):
        """New layout…: a layout of this presentation named `name`, for `purpose`, as a copy of the layout `copy_of`
        (its placeholders and its objects). No slide follows it. One step. Returns `{layout, revision}`.
        `command_error` for a name that is taken or an unknown layout."""
        deck: SlideModel = model_of(ctx)
        _require(deck, copy_of)
        layout, command = copy_layout(deck, copy_of, name, purpose)
        return done(ctx, command, base, layout=layout)

    @table.method("describe_layout", "layout:str purpose:text base:revision?", write=True, effect=Effect.COMMAND)
    def _describe_layout(ctx: Context, *, layout, purpose, base):
        """Say what a layout is for ("Compare two things"); `""` says nothing. `command_error` for a built-in layout."""
        _require(model_of(ctx), layout)
        return done(ctx, DescribeLayout(layout, purpose), base)

    @table.method(
        "add_placeholder",
        "layout:str kind:str purpose:str x:int y:int w:int h:int base:revision?",
        write=True,
        effect=Effect.COMMAND,
    )
    def _add_placeholder(ctx: Context, *, layout, kind, purpose, x, y, w, h, base):
        """Add a placeholder of `kind` (`text` or `picture`) for `purpose` to a layout, its top left corner at (`x`,
        `y`): every slide that follows the layout gets an empty box in its place (D1544). One step. Returns
        `{object, revision}`. `command_error` for a built-in layout or a purpose the layout has already."""
        deck: SlideModel = model_of(ctx)
        _require(deck, layout)
        if kind not in PLACEHOLDER_KINDS:
            raise RequestError("bad_request", msg("a placeholder is text or a picture"))
        object_id = fresh_id("o", deck.objects)
        body = _placeholder_body(ctx, object_id, PLACEHOLDER_KINDS[kind], w, h)
        placeholder = VisualObject(body, SlideAnchor(layout, x, y, purpose))
        return done(ctx, add_placeholder(deck, placeholder), base, object=object_id)

    @table.method("mark_placeholder", "id:str purpose:str base:revision?", write=True, effect=Effect.COMMAND)
    def _mark_placeholder(ctx: Context, *, id, purpose, base):  # noqa: A002 - the wire's word
        """Make placeholder: make a free text box or picture of a layout a placeholder for `purpose` (a text box's
        words become its hint, a picture is dropped and its frame stays, D1542, D1543), and give every slide that
        follows the layout an empty box in its place; or give a placeholder another purpose. One step.
        `command_error` for an object of a slide, another kind, or a purpose the layout has already."""
        return done(ctx, mark_placeholder(model_of(ctx), id, purpose), base)

    @table.method("unmark_placeholder", "id:str base:revision?", write=True, effect=Effect.COMMAND)
    def _unmark_placeholder(ctx: Context, *, id, base):  # noqa: A002 - the wire's word
        """Make a text placeholder a free object of its layout again: what a slide holds in its place stays there as a
        free box, an empty box goes (D1544). One step. `command_error` for a picture placeholder (delete it instead)."""
        return done(ctx, unmark_placeholder(model_of(ctx), id), base)

    @table.method("set_slide_layout", "slide:str layout:str base:revision?", write=True, effect=Effect.COMMAND)
    def _set_slide_layout(ctx: Context, *, slide, layout, base):
        """Let a slide follow a layout (E10.4, E10.5): what is bound to a placeholder follows the placeholder with the
        same purpose; where there is none, a filled box stays free where it is and an empty one goes; the slide gets an
        empty box in each placeholder it has nothing in. One step. `command_error` for an unknown slide or layout."""
        deck: SlideModel = model_of(ctx)
        _require(deck, layout)
        return done(ctx, set_layout_command(deck, slide, layout), base)

    _add_offer_methods(table, model_of=model_of)
    _add_picture_box_methods(table, model_of=model_of)


def _add_picture_box_methods(table: MethodTable, *, model_of) -> None:  # noqa: ANN001 - the app's own accessor
    """Putting a picture into the picture box of a slide (E10.27): what a double click on the box offers."""

    @table.method(
        "put_picture",
        "id:str data:image alt:str source_name:str source_path:str? decorative:bool? base:revision?",
        write=True,
        effect=Effect.COMMAND,
    )
    def _put_picture(ctx: Context, *, id, data, alt, source_name, source_path, decorative, base):  # noqa: A002
        """Put a picture from disk into the picture box `id` of a slide (a box that takes a picture placeholder, D1543):
        `data`, `alt`, `source_name`, `source_path` and `decorative` as for `add_image`. The box keeps the frame of its
        placeholder, and the picture fills it, cut to fill and never stretched, whatever its own proportions. One
        step. `command_error` for anything but a slide's picture box."""
        deck: SlideModel = model_of(ctx)
        asset = decode_image(data)
        imported = picture_import(ctx, asset.id, picture_words(alt, bool(decorative)), source_name, source_path)
        try:
            command = put_picture(deck, id, asset, imported, bool(decorative))
        except (KeyError, ValueError):
            raise RequestError(
                "command_error", msg("Only the picture box of a slide takes a picture this way.")
            ) from None
        return done(ctx, command, base)


def _add_offer_methods(table: MethodTable, *, model_of) -> None:  # noqa: ANN001 - the app's own accessor
    """The methods of the offer on a slide (E10.5, D1533): ``name_layout`` (New layout from this slide),
    ``update_layout_instead`` (Update layout · n slides instead) and ``update_layout_preview``, what that would do."""

    @table.method("name_layout", "layout:str name:str purpose:text base:revision?", write=True, effect=Effect.COMMAND)
    def _name_layout(ctx: Context, *, layout, name, purpose, base):
        """New layout from this slide (E10.5): give a layout, usually a provisional one a change on a slide made, a
        name and say what it is for; it is then a layout of the document like any other. One step. `command_error`
        for a name another layout has or an unknown layout."""
        deck: SlideModel = model_of(ctx)
        _require(deck, layout)
        return done(ctx, name_layout(deck, layout, name, purpose), base)

    @table.method("update_layout_instead", "slide:str base:revision?", write=True, effect=Effect.COMMAND)
    def _update_layout_instead(ctx: Context, *, slide, base):
        """Update layout · n slides instead (E10.5): what was changed on the provisional layout `slide` follows is made
        on the layout it was copied from, for every slide that follows that; `slide` follows it again and the
        provisional layout goes. One step. `command_error` if the slide follows no provisional layout."""
        deck: SlideModel = model_of(ctx)
        if slide not in deck.slides:
            raise RequestError("command_error", msg("unknown slide {slide!r}", slide=slide))
        try:
            command = update_layout_instead(deck, slide)
        except ValueError:
            raise RequestError("command_error", msg("This slide follows no layout to update.")) from None
        return done(ctx, command, base)

    @table.method("update_layout_preview", "slide:str", effect=Effect.READ)
    def _update_layout_preview(ctx: Context, *, slide):
        """What *Update layout · n slides instead* would do (E10.5), worked out on a scratch copy and changing nothing:
        `{layout, slides}`, `layout` the name of the layout that would be updated, and for each slide it reaches, in
        the order of the slides, `{slide, here, changed, freed, removed, taken_off}`: `here` for the slide the change
        was made on, `changed` the boxes and the objects its layout draws on it (a logo) that get another place, size,
        turn, look or words (`{id, x, y, w, h, rotation, style}` as they would be, with `text` when the words
        change), `freed` the boxes that would stay as free
        boxes, `removed` those that would go, `taken_off` the objects of the layout that would no longer be drawn on
        it. `command_error` if the slide follows no provisional layout."""
        deck: SlideModel = model_of(ctx)
        if slide not in deck.slides:
            raise RequestError("command_error", msg("unknown slide {slide!r}", slide=slide))
        try:
            command = update_layout_instead(deck, slide)
        except ValueError:
            raise RequestError("command_error", msg("This slide follows no layout to update.")) from None
        provisional = deck.layouts[deck.layout_of(slide)]
        reached = set(deck.slides_following(provisional.parent)) | set(deck.slides_following(provisional.id))
        scratch = ctx.document.scratch()
        scratch.execute(command, author=ctx.user)
        after: SlideModel = scratch.model  # type: ignore[assignment]  # a copy of this presentation
        return {
            "layout": deck.layouts[provisional.parent].name,
            "slides": [_reached(deck, after, one, one == slide) for one in deck.order if one in reached],
        }


def _reached(before: SlideModel, after: SlideModel, slide: str, here: bool) -> dict:
    """What an update does to one slide, read from the state before it and after it: its own boxes that change, stay
    free or go, and the objects its layout draws on it (a logo, a footer) that change or are taken off. Such an object
    of the slide's own provisional layout is the same as the original it was copied from."""
    changed, freed, removed, taken_off = [], [], [], []
    for obj in before.objects_on(slide):
        if obj.id not in after.objects:
            removed.append(obj.id)
            continue
        if obj.anchor.bound_to_placeholder and not after.objects[obj.id].anchor.bound_to_placeholder:
            freed.append(obj.id)
        changed += _change(obj, after.objects[obj.id])
    for obj in before.layout_objects_of(slide):
        new = after.objects.get(obj.id) or after.objects.get(obj.anchor.copied_from)
        if new is None:
            taken_off.append(obj.id)
            continue
        changed += _change(obj, new)
    return {
        "slide": slide,
        "here": here,
        "changed": changed,
        "freed": freed,
        "removed": removed,
        "taken_off": taken_off,
    }


def _change(old: SlideObject, new: SlideObject) -> list[dict]:
    """The frame, turn and look ``old`` takes from ``new``, by ``old``'s id, if any of them changes, and its words
    (``text``) when they change too (a footer, E10.5)."""
    place = (new.anchor.x, new.anchor.y, new.body.w, new.body.h, new.body.rotation, new.body.style)
    text = new.body.paragraph.text if new.body.paragraph else None
    worded = text is not None and old.body.paragraph is not None and text != old.body.paragraph.text
    if not worded and place == (old.anchor.x, old.anchor.y, old.body.w, old.body.h, old.body.rotation, old.body.style):
        return []
    x, y, w, h, rotation, style = place
    said = {"id": old.id, "x": x, "y": y, "w": w, "h": h, "rotation": rotation, "style": style}
    return [{**said, "text": text} if worded else said]


def _summary(deck: SlideModel, layout_id: str) -> dict:
    """What ``layouts`` says of one layout."""
    layout = deck.layouts[layout_id]
    return {
        "id": layout.id,
        "name": layout.name,
        "purpose": layout.purpose,
        "origin": layout.origin,
        "hidden": layout.hidden,
        "slides": len(deck.slides_following(layout.id)),
        "to_name": layout.to_name,
        "parent": layout.parent,
    }


def _require(deck: SlideModel, layout: str) -> None:
    """``command_error`` unless the presentation has this layout."""
    if layout not in deck.layouts:
        raise RequestError("command_error", msg("unknown layout {layout!r}", layout=layout))


def _placeholder_body(ctx: Context, object_id: str, kind: str, w: int, h: int) -> ObjectBody:
    """The body of a new placeholder: a text box in the styles a new one has, whose words are its hint ("Click to add
    text" in the person's language, D1542; the slides' boxes start empty), or the place of a picture (D1543)."""
    name = default_name(ctx, kind)
    if kind == "image":
        return ObjectBody(object_id, "image", w, h, IMAGE_STYLE, None, name=name)
    hint = localized(msg("Click to add text"), ctx.locale)
    words = paragraph_for(object_id, PARAGRAPH_STYLE_OF_KIND["text"], hint, ctx.user)
    return ObjectBody(object_id, "text", w, h, STYLE_OF_KIND["text"], words, name=name)


__all__ = ["PLACEHOLDER_KINDS", "add_layout_methods"]
