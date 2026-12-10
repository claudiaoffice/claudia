"""Charts (E6.6).

A chart (E6.6) is a ``"chart"`` object on a sheet or a slide with a :class:`~claudia_computes.ChartSpec` *definition*
of its own — a cell range plus how to read it and its titles (E6.31, D1475). ``insert_chart`` makes both in one step,
on a new slide, on the slide shown or on a sheet; ``move_to_slide`` puts a chart of a sheet on a new slide,
``move_to_sheet`` a chart of a slide beside its cells; ``remove_object`` lets a chart's definition go with it, and a
slide with its last object (:mod:`claudia_computes.chart_steps`). The server assigns the ids, the way ``add_sheet``
assigns a sheet id, rather than the client making them up; ``chart_figure`` turns a definition plus its sheet's *live*
cells into the Plotly figure (``{"data": [...], "layout": {...}}``) both clients draw unchanged — a client asks for it
again after any ``cells`` push event whose ``sheet``/``positions`` could touch the chart's own range;
move/resize/rotate/remove already work on a chart object with no code of their own (E10.16's generic object commands
do not care what kind an object is)."""

from __future__ import annotations

from functools import lru_cache
from typing import cast

from claudia_computes import (
    CellAnchor,
    ChartSpec,
    SheetId,
    WorkbookModel,
    chart_steps,
)
from claudia_computes.chart_kinds import CATALOGUE, Column
from claudia_computes.chart_steps import NewChart
from claudia_computes.charts import FORMAT as CHART_FORMAT
from claudia_computes.charts import Drawing, Reader, sample_figure
from claudia_computes.names import PURPOSES, key_of  # noqa: F401
from claudia_computes.numformats import symbols_of
from claudia_computes.refs import column_name
from claudia_core import (
    DefineAsset,
    ForgetAsset,
    Refusal,
    clean_name,
)
from claudia_core.asset_store import CHART

from ...i18n import localized, message_of, msg, translate
from ...protocol import Context, Effect, MethodTable, RequestError
from ...thing_names import default_name
from ...wire import current_revision, done, fresh_id
from .workbook import known_chart, workbook_of


def _reader(ctx) -> Reader:
    return Reader(symbols_of(ctx.locale), lambda text: translate(text, ctx.locale))


def _reading(ctx, drawing: Drawing) -> dict:
    """What a panel shows beside a figure (see ``preview_figure``)."""
    columns, bound = drawing.columns, drawing.bound
    listed = () if columns is None else columns.columns
    place = {column: index for index, column in enumerate(listed)}
    return {
        "columns": [
            {
                "pointer": column.pointer,
                "name": _column_label(ctx, column, rows=columns is not None and columns.rows),
                "type": column.type,
            }
            for column in listed
        ],
        "channels": {key: [place[one] for one in found] for key, found in bound.channels.items()},
        "left_out": [place[one] for one in bound.left_out],
        "axis_titles": dict(bound.axis_titles),
        "options": dict(drawing.options),
        "problems": [
            {
                "text": problem.said(lambda text: translate(text, ctx.locale)),
                "hint": translate(problem.hint, ctx.locale) if problem.hint else "",
                "blocks": problem.blocks,
            }
            for problem in drawing.problems
        ],
    }


def _column_label(ctx, column: Column, *, rows: bool) -> str:
    """What a person calls a column of a source, in the language of the connection: its header, or its letter (the
    number of a row)."""
    if column.header and column.named:
        return column.header
    text = (
        msg("Row {number}", number=column.line + 1) if rows else msg("Column {letter}", letter=column_name(column.line))
    )
    return localized(text, ctx.locale)


def _check_drawable(workbook: WorkbookModel, definition: dict, before: ChartSpec | None = None) -> None:
    """Refuse a chart that has nothing to draw, for the reason the preview says. A result that is none at the moment is
    waited for, and a chart that is there (``before``) may be changed while what it reads is as it was."""
    drawing = workbook.draft_drawing(definition)
    blocking = next((problem for problem in drawing.problems if problem.blocks), None)
    if blocking is None:
        return
    draft = ChartSpec.from_data({**definition, "id": "draft", "format": CHART_FORMAT})
    waits = drawing.columns is None and workbook.name_with_id(draft.subplot.source.named) is not None
    same = before is not None and all(
        getattr(before.subplot, part) == getattr(draft.subplot, part) for part in ("source", "kind", "channels")
    )
    if not waits and not same:
        raise Refusal(blocking.template, **blocking.params)


@lru_cache(maxsize=8)
def _chart_kinds_in(locale: str) -> list[dict]:
    return [
        {**kind.described(lambda text: translate(text, locale)), "sample": sample_figure(kind.id)}
        for kind in CATALOGUE.values()
    ]


#: What a chart may be shown as, and the keys of its place: a tab to put a new slide after, the slide shown, or a cell
#: of a sheet and the size.
_PLACE_KEYS = {"slide": {"after"}, "on_slide": {"slide"}, "sheet": {"sheet", "row", "col", "w", "h"}}


def _check_place(workbook: WorkbookModel, show_as: str, place: dict) -> None:
    """``bad_request`` for a ``place`` that does not fit ``show_as``, ``command_error`` for a tab, slide or sheet the
    workbook does not have."""
    wanted = _PLACE_KEYS.get(show_as)
    if wanted is None:
        raise RequestError("bad_request", msg("insert_chart: show_as is one of {kinds}", kinds=", ".join(_PLACE_KEYS)))
    if not isinstance(place, dict) or set(place) != wanted:
        raise RequestError(
            "bad_request",
            msg(
                "insert_chart: the place of a chart shown as {how} is {keys}",
                how=show_as,
                keys=", ".join(sorted(wanted)),
            ),
        )
    if show_as == "slide" and place["after"] not in {tab.id for tab in workbook.tabs}:
        raise RequestError("command_error", msg("there is no sheet or slide {id!r}", id=place["after"]))
    if show_as == "on_slide" and place["slide"] not in workbook.slides:
        raise RequestError("command_error", msg("there is no slide {id!r}", id=place["slide"]))
    if show_as == "sheet":
        if place["sheet"] not in workbook.sheets:
            raise RequestError("command_error", msg("unknown sheet {sheet!r}", sheet=place["sheet"]))
        if not all(isinstance(place[key], int) and place[key] >= 0 for key in ("row", "col", "w", "h")):
            raise RequestError("bad_request", msg("insert_chart: row, col, w and h are whole numbers from 0"))


def _new_slide(ctx: Context, workbook: WorkbookModel) -> tuple[str, str]:
    """The id and the name of a slide made for a chart: the next free "Slide n" in the language of the one who asks."""
    return fresh_id("p", {tab.id for tab in workbook.tabs}), default_name(ctx, "slide")


def add_chart_methods(table: MethodTable) -> None:
    """Register the methods of charts on computes' method table."""

    @table.method("charts", effect=Effect.VIEW)
    def _charts(ctx):
        """The chart definitions this document knows (E6.6), each as `{format, id, title, legend, subplots}` (D1861). A
        subplot, of which there is one, is `{source, kind, channels, options, axis_titles}`: `source` is `{range}`, or
        `{named}` for one that follows a named table or result (the id of the name, E6.5), or `{gone: true}` when its
        cells were deleted, with `series_in` and `header_row`; `range` is `{first, last}`, each a cell reference naming
        its own sheet. `channels` has a list of columns for each channel that is not automatic (D1873): the id of a
        table's column, the name of a result's, else a position, `null` for one that was deleted. `options` and
        `axis_titles` are those of the kind (`chart_kinds`); an axis title is a text, `""` for none, or `null` for the
        automatic one (D1875). A definition is not itself placed anywhere."""
        return [spec.to_data() for spec in workbook_of(ctx).charts.values()]

    @table.method("chart_figure", "chart:str", effect=Effect.VIEW)
    def _chart_figure(ctx, *, chart):
        """A chart's Plotly figure, read live off the sheet its range names, as `{revision, figure}` — the same
        `figure` for every client, computed once here rather than twice (`e0-3-web-surface-notes.md`). Ask again
        after any `cells` push event whose `sheet`/`positions` might overlap the chart's own range; this server
        does not push a fresh figure on its own, since working out which charts are even open to a given client is
        the client's business, not this document's. Dates, and what an empty chart says, are in the language of the
        connection."""
        workbook = workbook_of(ctx)
        known_chart(workbook, chart, "chart_figure")
        return {"revision": current_revision(ctx), "figure": workbook.chart_figure(chart, _reader(ctx))}

    @table.method("chart_kinds", effect=Effect.READ)
    def _chart_kinds(ctx):
        """The catalogue of chart kinds (E6.33, D1860), in the order to show them, each as `{id, purpose, name,
        channels, options, axes, sample}`: `channels` as `{id, name, required, many, accepts, same_as}` (the types of
        column it takes, and the channel of other kinds whose columns it takes over when the kind is changed, `""` for
        none; the last one, `split`, is unset unless it is chosen), `options` as `{id, name, default}` (`default`
        `null`: automatic, D1925), `axes` as `{id, name}`, and `sample` the figure of the kind's sample data. The words
        are in the language of the connection."""
        return _chart_kinds_in(ctx.locale)

    @table.method("preview_figure", "draft:dict", effect=Effect.READ)
    def _preview_figure(ctx, *, draft):
        """The figure of a chart that is not in the document (D1863), as `{revision, figure, reading}`: `draft` is a
        `definition` as `insert_chart` takes it, and the figure the one the chart has once it is inserted. `reading` is
        what was read for it: `columns` of the source as `{pointer, name, type}` (`pointer` `null` for one that cannot
        be chosen), which of them, by number, fill each of the `channels` and which are `left_out`, the automatic
        `axis_titles`, what each of the `options` is for this chart (an automatic one by its rule), and `problems`, each
        a sentence `text`, what to do about it (`hint`) and whether there is nothing to draw (`blocks`), in the language
        of the connection. Nothing in the document is changed. For those who may insert a chart; `command_error` with
        the reason for a draft that would be refused."""
        if not ctx.account.can_write:
            raise RequestError("forbidden", msg("{name} needs the editor role", name="preview_figure"))
        if "id" in draft or "format" in draft:
            raise RequestError("bad_request", msg("preview_figure: id and format are assigned by the server"))
        try:
            drawing = workbook_of(ctx).draft_drawing(draft, _reader(ctx))
        except (ValueError, KeyError, TypeError) as exc:
            raise RequestError("command_error", message_of(exc)) from None
        return {"revision": current_revision(ctx), "figure": drawing.figure, "reading": _reading(ctx, drawing)}


def add_chart_definition_methods(table: MethodTable) -> None:
    """Register the definitions of charts on computes' method table: ``define_chart``, ``update_chart`` and
    ``forget_chart``."""

    @table.method("define_chart", "definition:dict base:revision?", write=True, effect=Effect.COMMAND)
    def _define_chart(ctx, *, definition, base):
        """Take a new chart definition into the document: `definition` is `{subplots, title, legend}` as `charts` lists
        it (E6.6) — the id and format are this server's to assign, not the client's, so neither is sent. Returns the new
        definition's id and the revision. A chart is made with its definition in one step by `insert_chart`; this is for
        a definition shown nowhere yet."""
        if "id" in definition or "format" in definition:
            raise RequestError("bad_request", msg("define_chart: id and format are assigned by the server"))
        workbook = workbook_of(ctx)
        chart_id = fresh_id("g", workbook.charts)
        command = DefineAsset(CHART.name, {**definition, "id": chart_id, "format": CHART_FORMAT})
        return done(ctx, command, base, chart=chart_id)

    @table.method(
        "update_chart", "id:str definition:dict was:dict? name:str? base:revision?", write=True, effect=Effect.COMMAND
    )
    def _update_chart(ctx, *, id, definition, was, name, base):
        """Redefine a chart in place (E6.6): what a chart already showing `id` updates to, with nothing to re-place, and
        with `name` what it is called, in one step. `definition` as for `define_chart`; the id and format are unchanged.
        `was` is the definition the one who changes it knows: `conflict` when the chart is another one by now, so that
        nobody's change is overwritten unseen (D1876). `command_error` for a definition with nothing to draw, unless it
        reads what the chart reads already."""
        workbook = workbook_of(ctx)
        known_chart(workbook, id, "update_chart")
        now = cast(ChartSpec, workbook.charts[id])
        if was is not None and ChartSpec.from_data({**was, "id": id, "format": CHART_FORMAT}) != now:
            raise RequestError("conflict", msg("This chart has been changed by someone else"), detail="chart_changed")
        _check_drawable(workbook, definition, now)
        return done(ctx, chart_steps.changed(workbook, id, definition, clean_name(name or "")), base)

    @table.method("forget_chart", "id:str base:revision?", write=True, effect=Effect.COMMAND)
    def _forget_chart(ctx, *, id, base):
        """Let a chart definition go. Refused while a chart still shows it; `remove_object` on a chart lets its
        definition go with it."""
        return done(ctx, ForgetAsset(CHART.name, id), base)


def add_chart_placing_methods(table: MethodTable) -> None:
    """Register what puts a chart on a sheet or a slide on computes' method table: ``insert_chart``,
    ``move_to_slide`` and ``move_to_sheet``."""

    @table.method(
        "insert_chart",
        "definition:dict show_as:str place:dict name:str? base:revision?",
        write=True,
        effect=Effect.COMMAND,
    )
    def _insert_chart(ctx, *, definition, show_as, place, name, base):
        """Make a chart with a definition of its own, in one step of the history (E6.31, D1475). `definition` is as for
        `define_chart`. `show_as` is `slide` (a new slide right after the tab `place.after`, the chart filling its
        frame), `on_slide` (on the slide `place.slide`, half the frame in its middle) or `sheet` (floating on
        `place.sheet` at `row`, `col`, `w` by `h` pixels). A new slide is the next free "Slide n" in the language of the
        request; the chart is called `name`, or the next free "Chart n". Returns `{object, slide, chart, revision}`
        (`slide` is `null` for a chart on a sheet). `command_error` for a name another thing has and for a chart with
        nothing to draw, `bad_request` for a place that does not fit `show_as`."""
        if "id" in definition or "format" in definition:
            raise RequestError("bad_request", msg("insert_chart: id and format are assigned by the server"))
        workbook = workbook_of(ctx)
        _check_place(workbook, show_as, place)
        _check_drawable(workbook, definition)
        chosen = clean_name(name or "") or default_name(ctx, "chart")
        new_chart = NewChart(fresh_id("g", workbook.charts), fresh_id("o", workbook.objects), chosen, definition)
        slide: str | None = None
        if show_as == "slide":
            slide, slide_name = _new_slide(ctx, workbook)
            step = chart_steps.as_new_slide(
                workbook, new_chart, slide_id=slide, slide_name=slide_name, after=place["after"]
            )
        elif show_as == "on_slide":
            slide = place["slide"]
            step = chart_steps.on_slide(workbook, new_chart, slide)
        else:
            anchor = CellAnchor(SheetId(place["sheet"]), place["row"], place["col"])
            step = chart_steps.on_sheet(workbook, new_chart, anchor, place["w"], place["h"])
        return done(ctx, step, base, object=new_chart.object_id, slide=slide, chart=new_chart.spec_id)

    @table.method("move_to_slide", "object:str base:revision?", write=True, effect=Effect.COMMAND)
    def _move_to_slide(ctx, *, object, base):  # noqa: A002 - the wire name
        """ "Move to Slide" (E6.31, D1475): a new slide right after the sheet the chart `object` floats on, the chart
        moved onto it and filling its frame, in one step. The slide is the next free "Slide n" in the language of the
        request; the chart keeps its name and its definition. Undo puts the chart back; the slide goes with the undo
        while it is empty. Returns `{slide, revision}`; `command_error` for anything but a chart on a sheet."""
        workbook = workbook_of(ctx)
        if object not in workbook.objects:
            raise RequestError("command_error", msg("there is no object {id!r}", id=object))
        slide, slide_name = _new_slide(ctx, workbook)
        try:
            step = chart_steps.to_new_slide(workbook, object, slide_id=slide, slide_name=slide_name)
        except ValueError as exc:
            raise RequestError("command_error", message_of(exc)) from None
        return done(ctx, step, base, slide=slide)

    @table.method("move_to_sheet", "object:str base:revision?", write=True, effect=Effect.COMMAND)
    def _move_to_sheet(ctx, *, object, base):  # noqa: A002 - the wire name
        """ "Move to Sheet" (UX-119, D1867, D1869): the chart `object` of a slide beside the cells it reads, 480 by 300
        pixels, or, when the name it reads is gone, beside what is written on the nearest sheet, in one step. The chart
        keeps its name and its definition; the slide goes when it is left empty, and undo brings it back. Returns
        `{sheet, revision}`; `command_error` for anything but a chart on a slide, and in a workbook with no sheet."""
        workbook = workbook_of(ctx)
        if object not in workbook.objects:
            raise RequestError("command_error", msg("there is no object {id!r}", id=object))
        answer = done(ctx, chart_steps.to_sheet(workbook, object), base)
        return {**answer, "sheet": workbook.get_object(object).holder}
