"""The methods of the presentation app: what a slide view needs to show a slide and to take what people do on it.

``creates_methods`` is ``core_methods`` plus ``slides``, ``slide``, ``shapes``, ``styles``, ``add_slide``,
``remove_slide``, ``move_slide``, ``set_slide_notes``, ``set_slide_time`` (speaker notes and planned times, D342, D343),
``search_find``, ``search_preview`` and ``search_replace`` (:mod:`claudia_server.apps.creates.search`, E10.19),
``add_object``, ``add_image``, ``move_object``, ``resize_object``, ``set_text``, ``write_words``, ``set_snap`` and
``remove_object``. Positions and sizes are whole units of the slide space (1600 by 900). A shape is chosen by its
id from the server's shape library;
the first time a document uses it, its outline is copied into the document, in the same step of the history as the
object, so a document never depends on the library of the server it is opened on. An image is decoded from the
bytes the client sends (``add_image``); the first time a document sees that exact picture, the decoded asset is
copied into the document the same way. Importing from the clipboard or by drag-and-drop is not implemented yet
(``add_image`` only takes a file's bytes, as a disk import does). Every write may carry the ``base`` revision of the
client's view, as ``apply`` does.

``creates_methods_with(library)`` makes the table for a server whose library holds more than the built-in shapes.
"""

from __future__ import annotations

from claudia_core import (
    AddObject,
    GroupAnchor,
    ObjectBody,
    PageSetupError,
    SetSnap,
    Toc,
    paragraph_for,
)
from claudia_creates import (
    MoveSlide,
    PrintSetup,
    PrintSetupError,
    SetPrintSetup,
    SetSlideNotes,
    SetSlideTime,
    ShapeLibrary,
    SlideAnchor,
    SlideModel,
)
from claudia_creates.layout_plans import add_slide_command, remove_slide_command

from ...containers import add_container_methods
from ...document_fonts import add_fonts_in_document_methods
from ...i18n import message_of, msg
from ...object_methods import Placement, add_object_methods
from ...office_export import document_info, export_later
from ...printing import add_language_methods, people_only
from ...protocol import Context, Effect, MethodTable, RequestError, core_methods
from ...replay import add_replay_methods
from ...scrapbook_methods import add_scrapbook_methods
from ...shape_methods import PARAGRAPH_STYLE_OF_KIND, STYLE_OF_KIND, add_shape_methods
from ...structure_methods import add_structure_methods
from ...styles import add_style_methods
from ...thing_names import add_name_methods, default_name
from ...what_if import add_what_if_methods
from ...wire import current_revision, done, fresh_id
from .layouts import add_layout_methods
from .search import add_search_methods
from .templates import add_template_methods


def _deck(ctx: Context) -> SlideModel:
    model = ctx.document.model
    if not isinstance(model, SlideModel):
        raise RequestError("command_error", msg("this document is not a presentation"))
    return model


def _set_snap(ctx, *, id, snap, base):
    """Hold an object to the grid (`snap` true) or release it (false). The grid is only a helper the view
    draws, never part of the slide, but this choice is: it has its own place in the document's history."""
    return done(ctx, SetSnap(id, snap), base)


def _on_slide(_deck: SlideModel, held: SlideAnchor | GroupAnchor | None, *, x: int, y: int, slide: str = "") -> dict:
    """Where an object of a presentation is: its top left corner on a slide. A new one names its slide; a moved one
    stays on its own, and a member of a group in its group's plane (D1746)."""
    if isinstance(held, GroupAnchor):
        return GroupAnchor(held.group, x, y).to_data()
    return SlideAnchor(slide if held is None else held.slide, x, y).to_data()


#: What ``slide`` means where a change of an object takes it (E10.5).
SEEN_ON = (
    "`slide` names the slide a person changes an object of its layout on (a logo, a footer): then only that slide "
    "changes, following a layout of its own with the change, named after its layout and to be named yet "
    "(`update_layout_instead` makes the change on the layout for every slide instead). Without it an object of a "
    "layout is changed on the layout."
)


ON_SLIDE = Placement(
    new="slide:str x:int y:int",
    move="x:int y:int",
    frame="x:int y:int",
    anchor=_on_slide,
    says={
        "add_image": "`x` and `y` are its top left corner.",
        "move_object": "`x` and `y` are its top left corner now. " + SEEN_ON,
        "resize_object": "The top left corner (`x`, `y`) comes with the size, since resizing from the left or top "
        "moves the corner. " + SEEN_ON,
        "remove_object": SEEN_ON,
        "rotate_object": "A slide keeps the turned outline of what is on it on the slide, so a turn that would push a "
        "corner off also moves the object just far enough in, in the same step of the history; one that cannot fit at "
        "all is refused. " + SEEN_ON,
    },
    seen_on="slide:str?",
)


def _add_object_methods(table: MethodTable) -> None:
    """The methods that change one object, the same in every app (CODE-27), and what only a slide's objects have:
    words of their own and a hold to the grid."""
    add_object_methods(table, model_of=_deck, placement=ON_SLIDE)
    add_container_methods(table, model_of=_deck, placement=ON_SLIDE)
    table.method("set_snap", "id:str snap:bool base:revision?", write=True, effect=Effect.COMMAND)(_set_snap)


def _add_print_methods(table: MethodTable) -> None:
    """How the presentation is printed (D917), and its language (the kernel's, the same methods as composes')."""
    add_language_methods(table)

    @table.method("print_setup", effect=Effect.VIEW)
    def _print_setup(ctx):
        """How the presentation is printed (D917): `{layout, page}`, `layout` one of `slides`, `handouts-2`,
        `handouts-3`, `handouts-4`, `handouts-6`, `handouts-9`, and `page` as composes' `page` (paper, width,
        height, orientation, margins, page_numbers; lengths in mpt)."""
        return _deck(ctx).print_setup.to_data()

    @table.method("set_print_setup", "setup:dict base:revision?", write=True, effect=Effect.PRINT)
    def _set_print_setup(ctx, *, setup, base):
        """Print the presentation another way (`setup` as `print_setup` returns it). One step for everybody, in
        the history. `command_error` names what is wrong with a setup that cannot be used."""
        people_only(ctx)
        try:
            command = SetPrintSetup(PrintSetup.from_data(setup))
        except (PrintSetupError, PageSetupError) as exc:
            raise RequestError("command_error", message_of(exc)) from None
        return done(ctx, command, base)


def _add_plan_methods(table: MethodTable) -> None:
    """The speaker notes (D342) and planned times (D343) of the slides: what a talk is prepared with."""

    @table.method("set_slide_notes", "slide:str notes:text base:revision?", write=True, effect=Effect.COMMAND)
    def _set_slide_notes(ctx, *, slide, notes, base):
        """Set the speaker notes of a slide (D342), Markdown, shown formatted in the presenter view only; `""` clears
        them. `command_error` for an unknown slide or notes that cannot be kept."""
        return done(ctx, SetSlideNotes(slide, notes), base)

    @table.method("set_slide_time", "slide:str seconds:int? base:revision?", write=True, effect=Effect.COMMAND)
    def _set_slide_time(ctx, *, slide, seconds, base):
        """Set the planned time of a slide (D343) in whole seconds, 1 to 86400; `null` clears it. `command_error`
        for an unknown slide or a time that makes no sense."""
        return done(ctx, SetSlideTime(slide, seconds), base)


def _add_shared_methods(table: MethodTable) -> None:
    """What presentations answer the way the other apps do: ``styles``, ``palette``, ``change_style``,
    ``rename_style``, ``check_css`` and ``set_object_style`` (E1.10, D200), the objects (E10.16), the notes and
    planned times (D342, D343), search and replace (E10.19), printing and the language (D917), and lists in text
    boxes, numbered slide titles and numbering schemes (:mod:`claudia_server.structure_methods`, E9.21, E9.22)."""
    add_style_methods(table)
    _add_object_methods(table)
    add_name_methods(table)
    add_replay_methods(table)
    add_what_if_methods(table)
    add_scrapbook_methods(table)
    add_fonts_in_document_methods(table)
    _add_print_methods(table)
    _add_plan_methods(table)
    add_search_methods(table)
    add_structure_methods(table)


def creates_methods_with(library: ShapeLibrary) -> MethodTable:
    """The method table of presentations on a server whose shape library is ``library``."""
    table = core_methods.extended()
    _add_shared_methods(table)
    add_shape_methods(table, model_of=_deck, library=library, placement=ON_SLIDE)
    add_template_methods(table, model_of=_deck)
    add_layout_methods(table, model_of=_deck)

    @table.method("slides", effect=Effect.VIEW)
    def _slides(ctx):
        """The slides in order, each as `{id, name, objects, seconds, has_notes}`: its name (`""` for a slide from
        before names, see `name_unnamed`), how many things are on it, its planned time in seconds (`null` when it has
        none, D343) and whether it has speaker notes (D342, read them with `slide`)."""
        deck = _deck(ctx)
        return [
            {
                "id": slide,
                "objects": len(deck.objects_on(slide)),
                "seconds": deck.times.get(slide),
                "has_notes": slide in deck.notes,
                "name": deck.slides[slide].name,
            }
            for slide in deck.order
        ]

    @table.method("slide", "slide:str", effect=Effect.VIEW)
    def _slide(ctx, slide):
        """One slide as `{revision, slide, layout, objects, under, notes, seconds}`: the layout it follows, its objects,
        the one in front first (D1740), what its layout shows beneath them (`under`: the layout's objects but its
        placeholders, back to front, D1546), its speaker notes in Markdown (`""` if none, D342) and its planned time
        in seconds (`null` if none, D343). An object is
        `{id, kind, w, h, style, text, shape, image, imported, rotation, snap, anchor}` — the same shape in all
        three apps except for `anchor`, which here is `{kind: "slide", holder: <slide>, x, y}` (E10.16).
        `imported`'s `source_path` is the picture's full path if it was saved on import (`null` if not), the same
        for everyone who can open the document. `snap` is whether the object holds to the grid, a helper the view
        draws and is free to show or hide on its own — `snap` is unaffected by that and is the document's own state,
        set with `set_snap`."""
        deck = _deck(ctx)
        if slide not in deck.order:
            raise RequestError("command_error", msg("unknown slide {slide!r}", slide=slide))
        objects = [obj.to_data() for obj in deck.all_on(slide)]  # a group with its members (D1746)
        return {
            "revision": current_revision(ctx),
            "slide": slide,
            "layout": deck.layout_of(slide),
            "objects": objects,
            "under": [obj.to_data() for obj in deck.layout_objects_of(slide)],
            "notes": deck.notes_of(slide),
            "seconds": deck.time_of(slide),
        }

    @table.method("export_office", "format:str", leaves="export", late=True, effect=Effect.READ)
    def _export_office(ctx, *, format):
        """The document's current content as bytes of a PowerPoint file (`format` `"pptx"`) or an OpenDocument
        presentation (`"odp"`), wrapped for the wire as `{format, content_type, data}` (`data` base64); an odp's
        answer also has `losses` (a pptx's too), what the file could not hold, as `{kind, detail, count}` codes. No
        tracked changes, no history, no chat -- just the deck as it stands now (D212); an odp says in its metadata
        when the deck was made and last changed, and by whom, read from the log (D411)."""
        if format not in ("pptx", "odp"):
            raise RequestError("bad_request", msg('export_office: format must be "pptx" or "odp"'))
        _deck(ctx)  # a document of this app (else `command_error`, as every method of it says)
        info = document_info(ctx.reader.log(ctx.document), ctx.document.branch)  # none from a history she cannot read
        return export_later(ctx, format, info)

    @table.method("add_slide", "base:revision?", write=True, effect=Effect.COMMAND)
    def _add_slide(ctx, base):
        """Add a slide at the end, on the layout of the slide before it, with an empty box in each placeholder of that
        layout (E10.5). One step. Returns its id and the revision."""
        deck = _deck(ctx)
        slide = fresh_id("s", deck.order)
        return done(ctx, add_slide_command(deck, slide, name=default_name(ctx, "slide")), base, slide=slide)

    @table.method("remove_slide", "slide:str base:revision?", write=True, effect=Effect.COMMAND)
    def _remove_slide(ctx, *, slide, base):
        """Take a slide away with everything on it, its notes and its planned time (Edit ▸ Delete Slide), and the
        layout nobody named that it was the last slide to follow (E10.5, D1536). One step; undo brings it all back.
        `command_error` for an unknown slide, and for the only one: a presentation keeps at least one slide."""
        deck = _deck(ctx)
        if slide not in deck.slides:
            raise RequestError("command_error", msg("unknown slide {slide!r}", slide=slide))
        if len(deck.order) == 1:
            raise RequestError("command_error", msg("A presentation keeps at least one slide."))
        return done(ctx, remove_slide_command(deck, slide), base)

    @table.method("move_slide", "slide:str at:int base:revision?", write=True, effect=Effect.COMMAND)
    def _move_slide(ctx, *, slide, at, base):
        """Put a slide at place `at` (from 0) in the order of the presentation, the others keeping theirs (Edit ▸ Move
        Slide Left, Right, to Start, to End, and dragging a slide tab; D2221, D2222). One step; undo puts it back.
        `command_error` for an unknown slide, a place the presentation does not have, and the place it has already."""
        return done(ctx, MoveSlide(slide, at), base)

    @table.method("insert_agenda", "slide:str base:revision?", write=True, effect=Effect.COMMAND)
    def _insert_agenda(ctx, *, slide, base):
        """Put an agenda on a slide (E9.31): a text box whose words are the titles of all slides with their slide
        numbers, derived, so it follows every new, retitled or moved slide. Its options are `set_contents`'; it is
        taken away as any object is. One step. Returns the new object's id and the revision."""
        deck = _deck(ctx)
        object_id = fresh_id("o", deck.objects)
        x, y, w, h = AGENDA_BOX
        words = paragraph_for(object_id, PARAGRAPH_STYLE_OF_KIND["text"], "", ctx.user).with_generated(Toc(1, 1))
        body = ObjectBody(object_id, "text", w, h, STYLE_OF_KIND["text"], words, name=default_name(ctx, "text"))
        return done(ctx, AddObject(body, SlideAnchor(slide, x, y).to_data()), base, object=object_id)

    return table


#: Where an agenda goes on its slide, in slide units (the 1600 by 900 stage): below the title, across the slide.
AGENDA_BOX = (160, 250, 1280, 560)

creates_methods = creates_methods_with(ShapeLibrary.load())
