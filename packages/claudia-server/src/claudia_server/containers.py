"""Containers on the wire: the methods every app that holds objects shares (D390, D395).

A container is a *definition* (the text a person writes, kept as the truth) and an object that shows it. The wire only
ever changes the text. The picture is made by the render service (``claudia-render``) and comes back into the document
as an ordinary edit (:meth:`RenderDesk.render_into`), so the picture is part of the document's history, opens on a
machine without the tool, and is exported like any other.

Wire methods here are synchronous like every other method of this server (one thread serves every document), and
rendering takes seconds, so they never render: ``add_container`` and ``set_container_source`` change the text and the
job that makes the picture is the server's business (the job path, D92/E3.4, runs :meth:`RenderDesk.render_into` off the
request). What this module guarantees already is that the document and the render service meet in one place.

``container_types`` tells a client and the ai what can be made (title, settings, an example, a hint on the syntax); it
says nothing about *how* a tool is run."""

from __future__ import annotations

import weakref
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from claudia_core import (
    AddObject,
    Batch,
    DefineAsset,
    DescribeObject,
    FollowUp,
    ForgetAsset,
    ObjectBody,
    ObjectModel,
    ResizeObject,
    UpdateAsset,
    decode_image,
    new_object_size,
)
from claudia_core.asset_store import CONTAINER, IMAGE
from claudia_core.containers import ContainerDefinition

from .i18n import msg
from .object_methods import IMAGE_STYLE, Placement
from .protocol import Context, MethodTable, RequestError
from .thing_names import default_name
from .wire import fresh_id

if TYPE_CHECKING:
    from claudia_creates_io import Rasterise

    from claudia_render import RenderService

MAX_ALT = 500


class RenderDesk:
    """What a server offers for containers: the types, and making a picture for a document.

    ``service`` is a :class:`~claudia_render.RenderService` (anything with its ``plugins`` and ``render``)."""

    def __init__(self, service: RenderService, rasteriser: Rasterise | None = None) -> None:
        self.service = service
        self.rasteriser = rasteriser  # draws an SVG as a PNG for office files; ``None``: they get the SVG alone (D394)
        # containers whose frame is only a cap until their first picture comes, by document: that picture is then
        # shown at its own size if that is smaller. Lost when the server stops; the frame then stays as given.
        self._capped: weakref.WeakKeyDictionary[Any, set[str]] = weakref.WeakKeyDictionary()

    def cap_first_picture(self, document, object_id: str) -> None:  # noqa: ANN001 - Document
        """The frame of ``object_id`` is the most its first picture may take (``add_container`` with ``fit``)."""
        self._capped.setdefault(document, set()).add(object_id)

    def types(self) -> list[dict]:
        """What clients and the ai are told of each type (identity, settings, hints); never how it is run."""
        return [plugin.manifest.to_data() for plugin in self.service.plugins.plugins()]

    def check(self, kind: str, source: str, params: dict[str, Any]) -> dict[str, object]:
        """The settings of ``kind`` with defaults filled in, if ``source`` and ``params`` are acceptable; ``ValueError``
        (`UnknownType` is one) says what is wrong, in words for the person."""
        manifest = self.service.plugins.get(kind).manifest
        if len(source) > manifest.max_source_chars:
            raise ValueError(
                f"the text is too long for {manifest.title}: at most {manifest.max_source_chars} characters"
            )
        return manifest.check_params(params)

    async def render_into(self, document, user: str, container_id: str):  # noqa: ANN001, ANN201 - Document, Rendered
        """Make the picture of one container and take it into ``document`` as an edit of ``user``.

        Returns what the service made, or ``None`` if it no longer fits the document: the text or the settings changed
        while the tool ran (a newer job will make the picture of the newer text), or the container is gone. Nothing is
        changed then. An unchanged picture changes nothing. The picture it replaces is let go of if nobody else holds
        it, so that editing a diagram twenty times does not leave twenty pictures in the file."""
        from claudia_render import default_alt  # loaded with the service that made the picture (#705)

        model: ObjectModel = document.model
        definition = model.containers[container_id]
        rendered = await self.service.render(definition.type, definition.source, dict(definition.params))
        current = model.containers.get(container_id)
        if current is None or (current.source, dict(current.params)) != (definition.source, dict(definition.params)):
            return None
        if not model.containers.users(container_id):
            return None  # taken away while the tool ran: its picture would be an undo step of nothing (UX-129)
        asset = decode_image(rendered.svg.encode("utf-8"), checked_drawing=True)
        if (current.image, current.renderer) == (asset.id, rendered.renderer):
            return rendered
        steps: list = [] if asset.id in model.images else [DefineAsset(IMAGE.name, asset.to_data())]
        steps.append(
            UpdateAsset(CONTAINER.name, container_id, current.with_picture(asset.id, rendered.renderer).to_data())
        )
        old = current.image
        if old and old != asset.id and not self._held_elsewhere(model, old, container_id):
            steps.append(ForgetAsset(IMAGE.name, old))
        first = current.image is None
        before = model.images.get(old) if old else None
        alt = default_alt(current.type, current.source, rendered.svg)
        for object_id in model.containers.users(container_id):
            shown = model.get_object(object_id)
            said = shown.body.description
            ours = not said or _said_by_renderer(said, current.type, before)
            if not shown.body.decorative and said != alt and ours:
                steps.append(DescribeObject(object_id, alt, False))
            w, h = shown.body.w, shown.body.h
            if first and object_id in self._capped.get(document, ()):
                # a new container: its picture's own size within the frame it was given, at least as tall as the body
                # text, no wider than its room, its proportions kept (D1229, D1332)
                w, fitted = new_object_size(
                    w,
                    h,
                    asset.width,
                    asset.height,
                    least=model.least_new_size(),
                    room=model.room_for_new_object(shown.anchor),
                    smallest=model.min_object_size,
                )
            else:
                fitted = round(w * asset.height / asset.width)  # the width stays
                if fitted < model.min_object_size:
                    # raised to the smallest height, it widens with it: a frame out of the picture's proportions is
                    # written into a file that no app then shows the picture of (UX-136)
                    fitted = model.min_object_size
                    w = max(w, round(fitted * asset.width / asset.height))
            self._capped.get(document, set()).discard(object_id)
            if (w, fitted) != (shown.body.w, shown.body.h):
                steps.append(ResizeObject(object_id, shown.anchor.to_data(), w, fitted))
        # the picture belongs to the step that wrote the text: one undo takes both away (UX-129)
        document.execute(FollowUp(tuple(steps), name="Render", of=container_id), author=user)
        return rendered

    @staticmethod
    def _held_elsewhere(model: ObjectModel, image_id: str, container_id: str) -> bool:
        return any(user != container_id for user in model.images.users(image_id))


def _said_by_renderer(said: str, kind: str, before) -> bool:  # noqa: ANN001 - the ImageAsset of the earlier picture
    """Did the renderer write this description, so that it follows the text (UX-131)? It writes the picture's own title
    or "<kind>: <its text>" (``default_alt``); what a person wrote is neither, and is kept."""
    if said.startswith(f"{kind}: "):
        return True
    if before is None or before.format != "svg":
        return False
    from claudia_render import default_alt  # noqa: PLC0415 - loaded with the service that made the picture (#705)

    return said == default_alt(kind, "", before.data.decode("utf-8", "replace"))


def _desk(ctx: Context) -> RenderDesk:
    if ctx.renderings is None:
        raise RequestError("unavailable", msg("this server does not make containers"))
    return ctx.renderings


def _types(ctx: Context) -> dict:
    """What can be made as a container, as `{types}`; each is `{type, version, title, tier, requires, params,
    editor, max_source_chars}`: its settings (name, type, default, choices, bounds) and for an editor and the ai an
    `example` and a short `ai_hint` on the syntax. A server that makes none says `{types: []}`."""
    return {"types": [] if ctx.renderings is None else ctx.renderings.types()}


def _containers(model_of: Callable[[Context], ObjectModel]):
    def containers(ctx: Context) -> list[dict]:
        """The definitions of the containers this document holds, each as `{format, id, type, source, params,
        image, renderer}`: the text is the truth, `image` the id of the picture last made from it (see `images`), and
        `renderer` says what made it. A container without a picture yet has `image: null`. `outcome` is what the last
        try to draw it said, as in the event `render_result` (`{id, ok, diagnostics, message, unavailable}`), or `null`
        when no try has finished since its text last changed: with `image: null` that means it is being drawn."""
        outcomes = ctx.render_outcomes()
        return [
            {**d.to_data(), "outcome": outcomes.get(container_id)}
            for container_id, d in sorted(model_of(ctx).containers.items())
        ]

    return containers


def _add(model_of: Callable[[Context], ObjectModel], placement: Placement):
    def add_container(  # noqa: PLR0913 - the wire name `type`
        ctx: Context,
        *,
        w,
        h,
        type,
        source,
        params,
        alt,
        base,
        fit=None,
        **where,  # noqa: A002
    ):
        """Put a container where the person points: `type` is one of `container_types`, `source` the text
        (the truth the picture is made from), `params` its settings (defaults fill the rest), `alt` a short description
        for whoever cannot see the picture (one is made from the text if left out). With `fit`, `w` and `h` are only
        the most the container may take: its first picture is shown at its own size if that is smaller, so a new
        container does not fill the page by accident. Returns the new `object`, its `container` and the revision. The
        text is not drawn yet: the picture arrives as a later edit."""
        desk, model = _desk(ctx), model_of(ctx)
        anchor = placement.anchor(model, None, **where)
        settings = desk.check(type, source, params or {})
        container_id = fresh_id("r", model.containers)
        object_id = fresh_id("o", model.objects)
        words = (alt or "")[:MAX_ALT]
        body = ObjectBody(
            object_id,
            "container",
            w,
            h,
            IMAGE_STYLE,
            ref=container_id,
            description=words,
            name=default_name(ctx, "container"),
        )
        definition = ContainerDefinition(container_id, type, source, settings)  # type: ignore[arg-type]
        command = Batch(
            (DefineAsset(CONTAINER.name, definition.to_data()), AddObject(body, anchor)), name="Add container"
        )
        applied = ctx.document.execute(command, author=ctx.user, base=base)
        if fit:
            desk.cap_first_picture(ctx.document, object_id)
        return {"object": object_id, "container": container_id, "revision": applied.revision.to_data()}

    return add_container


def _set_source(model_of: Callable[[Context], ObjectModel]):
    def set_container_source(ctx: Context, *, id, source, params, base):  # noqa: A002
        """Change the text of a container (and, if `params` is given, its settings; the others keep their
        value). The picture stays as it is until the new one is made."""
        desk, model = _desk(ctx), model_of(ctx)
        if id not in model.containers:
            raise RequestError("command_error", msg("this document has no container with the id {id!r}", id=id))
        current = model.containers[id]
        settings = desk.check(current.type, source, {**dict(current.params), **(params or {})})
        changed = ContainerDefinition(id, current.type, source, settings, current.image, current.renderer)  # type: ignore[arg-type]
        applied = ctx.document.execute(UpdateAsset(CONTAINER.name, id, changed.to_data()), author=ctx.user, base=base)
        return {"container": id, "revision": applied.revision.to_data()}

    return set_container_source


def add_container_methods(
    table: MethodTable,
    *,
    model_of: Callable[[Context], ObjectModel],
    placement: Placement,
) -> None:
    """Register ``container_types``, ``containers`` and the methods that change containers on ``table``.
    ``placement`` is how the app places an object, the same one its
    :func:`~claudia_server.object_methods.add_object_methods` takes."""
    table.method("container_types")(_types)
    table.method("containers")(_containers(model_of))
    table.method(
        "add_container",
        f"{placement.new} w:int h:int type:str source:text params:dict? alt:text? fit:bool? base:revision?",
        write=True,
    )(_add(model_of, placement))
    table.method("set_container_source", "id:str source:text params:dict? base:revision?", write=True)(
        _set_source(model_of)
    )


__all__ = ["RenderDesk", "add_container_methods"]
