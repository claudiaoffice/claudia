"""Charts in an ods file (D462).

A chart of an ods file is a frame on a sheet (``draw:frame`` with a ``draw:object``) and, beside the sheet's own
content, a part of its own, ``Object 1/content.xml``, which is a small OpenDocument chart document: the kind of chart,
the titles, the legend and gridlines, and for each series the cells it reads (``Data.B2:Data.B5``) and the cells that
name it. The numbers are in the sheet, the chart only says where; the part also carries a copy of them (``local-table``)
for a program that does not calculate.

**What a chart of the model is in a file.** A bar chart of the model is one range with a header row and column the way
:meth:`~claudia_computes.WorkbookModel.chart_figure` reads it, so what is written is one series per column (or row)
of that range, named by its header, over categories from its first column (row). A chart that follows a named range or
table is written as the cells the name is today: a file has no chart that follows a name (``chart``, ``source``).

**What of a file the model can hold.** A frame of a bar chart that is drawn the way the model draws one, over one
range of one sheet of the file, in which the series are what the model would make of that range, is read as a
floating chart object (D462). Everything else, a chart of another kind, a stacked or a horizontal one, a chart over
several ranges, of a sheet that is not there, one that has series the range does not explain, is left alone in the
file and counted (``chart``): it is not read and it is not touched.

A chart is told apart from the others by where its frame sits, by its place in the document (the ``n``-th held chart is
``o{n}`` and its definition ``c{n}``), so that the model read from a file and the file it came from can be matched
again when an edit is patched in.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace

from lxml import etree

from claudia_computes import ChartSpec, SheetId, WorkbookModel
from claudia_computes.chart_colours import OUTLINE, SeriesLook
from claudia_computes.chart_kinds import SPLIT, Bound, OptionValue
from claudia_computes.chart_kinds.along import last_value, lone
from claudia_computes.chart_kinds.binder import BoundSeries
from claudia_computes.chart_kinds.histogram import SHOW_AS, bins, heights, iso
from claudia_computes.chart_kinds.pie import LABELLED, OTHER_COLOUR, slice_colours, slices
from claudia_computes.model import MIN_OBJECT_SIZE
from claudia_computes.refs import column_name
from claudia_odf_io import CM_PER_PIXEL, NS, local_name, qname, transform_of, xml_safe

from ._placed import Placed
from .chart_plan import Area, ReadChart, drawn_chart, end_names_back, number_text, plan_from, spec_of
from .ods_layout import pixels_of, text_of
from .ods_names import range_of

#: The media type of an embedded chart (the folder ``Object 1/`` in the manifest).
CHART_MEDIA = "application/vnd.oasis.opendocument.chart"
_DECLARATION = '<?xml version="1.0" encoding="UTF-8"?>\n'
_DECLARED = " ".join(f'xmlns:{prefix}="{uri}"' for prefix, uri in NS.items() if prefix != "xml")
_STYLE_OF_OBJECT = "plain-image"  # (a chart carries its own colours, as an image does)
_LABELS = {(True, True): "both", (True, False): "row", (False, True): "column", (False, False): "none"}
#: What a chart style may say that the model's bar chart does not: another direction, stacking, a third dimension.
_NOT_THE_MODELS = ("vertical", "stacked", "percentage", "three-dimensional", "deep", "lines", "symbol-type")

SheetIds = Callable[[str], SheetId | None]


def _q(name: str) -> str:
    return qname(name)


# ------------------------------------------------------------------------------------------------ addresses
def _sheet_text(name: str) -> str:
    return name if re.fullmatch(r"\w+", name) else "'" + name.replace("'", "''") + "'"


def _cell_text(cell: tuple[int, int]) -> str:
    return f"{column_name(cell[1])}{cell[0] + 1}"


def address(sheet: str, area: tuple[tuple[int, int], tuple[int, int]]) -> str:
    """``Data.B2:Data.B5``: the way a chart names cells (a single cell twice, as LibreOffice writes it)."""
    name = _sheet_text(sheet)
    return f"{name}.{_cell_text(area[0])}:{name}.{_cell_text(area[1])}"


def _read_area(text: str | None, sheet_ids: SheetIds) -> tuple[SheetId, tuple[tuple[int, int], tuple[int, int]]] | None:
    """The sheet and the cells an address of a chart names, or ``None`` for what is not one range of one sheet."""
    found = None if not text else range_of(text, sheet_ids)
    if found is None or found.sheet is None:
        return None
    return found.sheet, ((found.first.row, found.first.col), (found.last.row, found.last.col))


# ------------------------------------------------------------------------------------------------ writing
def _style(name: str, family: str, *properties: tuple[str, Mapping[str, str]]) -> str:
    inner = "".join(
        f"<style:{kind} " + " ".join(f'{key}="{value}"' for key, value in attributes.items()) + "/>"
        for kind, attributes in properties
    )
    return f'<style:style style:name="{name}" style:family="{family}">{inner}</style:style>'


def _escape(text: str) -> str:
    return xml_safe(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _title(text: str) -> str:
    return f"<chart:title><text:p>{_escape(text)}</text:p></chart:title>"


def _cell(number: float | None) -> str:
    if number is None:
        return "<table:table-cell/>"
    text = number_text(number)
    return (
        f'<table:table-cell office:value-type="float" office:value="{text}"><text:p>{text}</text:p></table:table-cell>'
    )


def _local_table(bound: Bound) -> str:
    """The copy of the numbers a chart carries (``local-table``): the series by column, the categories in the first (as
    numbers where they lie by time or value); a missing value is an empty cell."""
    series = bound.series
    categories = list(bound.categories) if series else []
    columns = "".join("<table:table-column/>" for _ in series)
    header = "<table:table-cell><text:p/></table:table-cell>" + "".join(
        f'<table:table-cell office:value-type="string"><text:p>{_escape(one.name)}</text:p></table:table-cell>'
        for one in series
    )
    rows = ""
    for place, category in enumerate(categories):
        if bound.places is None:
            cells = (
                f'<table:table-cell office:value-type="string"><text:p>{_escape(category)}</text:p></table:table-cell>'
            )
        else:
            cells = _cell(bound.places[place])
        cells += "".join(_cell(one.values[place]) for one in series)
        rows += f"<table:table-row>{cells}</table:table-row>"
    return (
        '<table:table table:name="local-table">'
        "<table:table-header-columns><table:table-column/></table:table-header-columns>"
        f"<table:table-columns>{columns or '<table:table-column/>'}</table:table-columns>"
        f"<table:table-header-rows><table:table-row>{header}</table:table-row></table:table-header-rows>"
        f"<table:table-rows>{rows}</table:table-rows></table:table>"
    )


#: Plotly's patterns as OpenDocument hatches: the style, the distance in cm and the angle in tenths of a degree.
_HATCHES = {
    "/": ("single", "0.1cm", 450), "\\": ("single", "0.1cm", 1350), "x": ("double", "0.1cm", 450),
    "-": ("single", "0.1cm", 0), "|": ("single", "0.1cm", 900), "+": ("double", "0.1cm", 0),
    ".": ("triple", "0.1cm", 450),
}  # fmt: skip


#: Plotly's dashes as OpenDocument stroke dashes, in the order of ``DASHES`` (D1928): the dots and dashes of each run
#: (a number and a length each) and the distance between them, in cm.
_STROKE_DASHES: tuple[tuple[str, ...], ...] = (
    (),
    ("1", "0.2cm", "0", "0", "0.1cm"),
    ("1", "0.02cm", "0", "0", "0.08cm"),
    ("1", "0.2cm", "1", "0.02cm", "0.1cm"),
    ("1", "0.4cm", "0", "0", "0.15cm"),
    ("1", "0.4cm", "1", "0.02cm", "0.15cm"),
    ("1", "0.4cm", "2", "0.02cm", "0.15cm"),
    ("1", "0.1cm", "0", "0", "0.05cm"),
)
#: Plotly's shapes of a point as OpenDocument's named symbols, in the order of ``SHAPES`` (D1928).
_SYMBOLS = ("circle", "square", "diamond", "arrow-up", "x", "plus", "star", "horizontal-bar")


def _hatch_name(look: SeriesLook) -> str:
    return f"h{list(_HATCHES).index(look.pattern)}{look.colour.removeprefix('#').lower()}"


def _dash_name(look: SeriesLook) -> str:
    return f"d{look.mark % len(_STROKE_DASHES)}"


def _fill(look: SeriesLook) -> dict[str, str]:
    if not look.pattern:
        return {"draw:fill": "solid", "draw:fill-color": look.colour}
    return {
        "draw:fill": "hatch",
        "draw:fill-hatch-name": _hatch_name(look),
        "draw:fill-hatch-solid": "false",
        "draw:fill-color": look.colour,
    }


def chart_styles(model: WorkbookModel, spec: ChartSpec) -> bytes | None:
    """The ``styles.xml`` of the embedded chart: the hatches and dashes its series are drawn in (D1928), or ``None``
    when all are plain."""
    kind = spec.subplot.kind
    defined = ""
    for look in dict.fromkeys(model.chart_drawing(spec.id).bound.looks):
        if look.pattern and kind in ("bar", "area"):
            style, distance, angle = _HATCHES[look.pattern]
            defined += (
                f'<draw:hatch draw:name="{_hatch_name(look)}" draw:style="{style}" draw:color="{look.colour}" '
                f'draw:distance="{distance}" draw:rotation="{angle}"/>'
            )
        if look.mark % len(_STROKE_DASHES) and kind == "line" and _dash_name(look) not in defined:
            dots1, length1, dots2, length2, distance = _STROKE_DASHES[look.mark % len(_STROKE_DASHES)]
            second = f' draw:dots2="{dots2}" draw:dots2-length="{length2}"' if dots2 != "0" else ""
            defined += (
                f'<draw:stroke-dash draw:name="{_dash_name(look)}" draw:style="rect" draw:dots1="{dots1}" '
                f'draw:dots1-length="{length1}"{second} draw:distance="{distance}"/>'
            )
    if not defined:
        return None
    content = (
        f'{_DECLARATION}<office:document-styles {_DECLARED} office:version="1.3"><office:styles>{defined}'
        "</office:styles></office:document-styles>"
    )
    return content.encode()


#: LibreOffice's own namespace of charts, for a time axis (OpenDocument has none), declared where it is used.
CHARTOOO = "http://openoffice.org/2010/chart"
_DOT = {"chart:symbol-type": "named-symbol", "chart:symbol-name": "circle"}


#: LibreOffice's namespace of its own properties, declared where it is used.
LOEXT = "urn:org:documentfoundation:names:experimental:office:xmlns:loext:1.0"
#: The dark outline of a bar hard to see (D1928).
_OUTLINED = {"draw:stroke": "solid", "svg:stroke-color": OUTLINE, "svg:stroke-width": "0.026cm"}


def _series_style(
    kind: str, look: SeriesLook, options: Mapping[str, OptionValue]
) -> tuple[tuple[str, dict[str, str]], ...]:
    """What a series of a kind is drawn with: a fill, a stroke, dots; its mark and its outline (D1928). A pie's slices
    are each a data point of their own (:func:`_slices`)."""
    if kind == "pie":
        return (("chart-properties", {"chart:data-label-number": "percentage", "chart:data-label-text": "true"}),)
    if kind == "bar":
        edge = _OUTLINED if look.outline else {"draw:stroke": "none"}
        return (("graphic-properties", {**edge, **_fill(look)}),)
    stroke = {"draw:stroke": "solid", "svg:stroke-color": look.colour, "svg:stroke-width": "0.079cm"}
    if kind == "line":
        dots = _DOT if options["markers"] else {"chart:symbol-type": "none"}
        if look.mark % len(_STROKE_DASHES):
            stroke |= {"draw:stroke": "dash", "draw:stroke-dash": _dash_name(look)}
        if look.outline:  # (a dark edge each side: a glow of LibreOffice's, D1928)
            stroke |= {"xmlns:loext": LOEXT, "loext:glow-radius": "0.035cm", "loext:glow-color": OUTLINE}
        return (("chart-properties", dots), ("graphic-properties", {**stroke, "draw:fill-color": look.colour}))
    if kind == "area":
        opacity = "80%" if options["stacked"] else "35%"
        stroke["svg:stroke-width"] = "0.035cm"
        if look.outline:
            stroke |= {"svg:stroke-color": OUTLINE, "svg:stroke-width": "0.04cm"}
        return (("graphic-properties", {**stroke, **_fill(look), "draw:opacity": opacity}),)
    lines = stroke if options["lines"] else {"draw:stroke": "none"}
    symbol = {"chart:symbol-type": "named-symbol", "chart:symbol-name": _SYMBOLS[look.mark % len(_SYMBOLS)]}
    return (("chart-properties", symbol), ("graphic-properties", {**lines, "draw:fill-color": look.colour}))


def _points(  # noqa: PLR0913 (a series, and the chart it is of)
    kind: str, number: int, one: BoundSeries, options: Mapping[str, OptionValue], styles: list[str], bound: Bound
) -> str:
    """The ``chart:data-point`` of a series of a line: a dot of a value that has no neighbour (Q16) and the name beside
    its last value (D1925); every other value as the series is. A pie's slices (:func:`_slices`); nothing for another
    kind."""
    if kind == "pie":
        return _slices(number, bound, styles)
    if kind != "line":
        return ""
    alone = [False] * len(one.values) if options["markers"] else lone(one.values)
    end = last_value(one) if options["end_names"] else None
    if not any(alone) and end is None:
        return ""
    said: list[str] = []
    for place, dot in enumerate(alone):
        properties = {**(_DOT if dot else {})}
        if place == end:
            properties |= {"chart:data-label-series": "true", "chart:label-position": "right"}
        name = ""
        if properties:
            name = f"chp{number}x{place}"
            styles.append(_style(name, "chart", ("chart-properties", properties)))
        said.append(name)
    out, place = "", 0
    while place < len(said):
        run = 1
        while place + run < len(said) and said[place + run] == said[place] == "":
            run += 1
        repeated = f' chart:repeated="{run}"' if run > 1 else ""
        named = f' chart:style-name="{said[place]}"' if said[place] else ""
        out += f"<chart:data-point{named}{repeated}/>"
        place += run
    return out


def _slices(number: int, bound: Bound, styles: list[str]) -> str:
    """A data point for each row of a pie: its colour as claudia draws it, "Other"'s grey for a folded one (D1943),
    and no label on a slice under 10 % (D1944)."""
    one = bound.series[0]
    pieces, _ = slices(bound)
    colours, outlined = slice_colours(pieces)
    by_name = {piece.name: (colour, out) for piece, colour, out in zip(pieces, colours, outlined, strict=True)}
    folded = {name for piece in pieces for name in piece.folded}
    total = sum(value for value in one.values if value is not None and value > 0) or 1.0
    out = ""
    for place, (name, value) in enumerate(zip(bound.categories, one.values, strict=False)):
        colour, edge = (OTHER_COLOUR, False) if name in folded else by_name.get(name, (OTHER_COLOUR, False))
        graphic = {"draw:fill": "solid", "draw:fill-color": colour, "draw:stroke": "solid"}
        graphic |= {"svg:stroke-color": OUTLINE if edge else "#ffffff", "svg:stroke-width": "0.035cm"}
        small = value is None or value / total < LABELLED or name in folded
        labels = {"chart:data-label-number": "none", "chart:data-label-text": "false"} if small else {}
        style = f"chp{number}x{place}"
        styles.append(_style(style, "chart", ("chart-properties", labels), ("graphic-properties", graphic)))
        out += f'<chart:data-point chart:style-name="{style}"/>'
    return out


def _bins_document(model: WorkbookModel, spec: ChartSpec, width: int, height: int) -> bytes | None:
    """The ``content.xml`` of a histogram in ods (D1941): a bar chart of the bins claudia counted, the bars touching,
    over a table of its own (the bins are in no cell), so LibreOffice draws the same bars; ``None`` when it reads
    nothing or is split."""
    drawing = model.chart_drawing(spec.id)
    bound = drawing.bound
    if drawing.columns is None or bound.blocked or not bound.series or SPLIT in spec.subplot.channels:
        return None
    found = bins(bound, drawing.options)
    shown = heights(found, drawing.options["show_as"])
    dated = found.unit != "number"
    labels = tuple(
        f"{iso(low) if dated else number_text(low)}–{iso(high) if dated else number_text(high)}"
        for low, high in zip(found.edges, found.edges[1:], strict=False)
    )
    drawn = replace(
        bound,
        categories=labels,
        places=None,
        series=tuple(replace(one, values=tuple(column)) for one, column in zip(bound.series, shown, strict=True)),
    )
    count = len(labels)
    titles = {
        axis: bound.axis_titles.get(axis, "") if typed is None else typed
        for axis, typed in spec.subplot.axis_titles.items()
    }
    grid = '<chart:grid chart:class="major" chart:style-name="ch6"/>' if drawing.options.get("gridlines") else ""
    styles = [
        _style(
            "ch1",
            "chart",
            ("graphic-properties", {"draw:stroke": "none", "draw:fill": "solid", "draw:fill-color": "#ffffff"}),
        ),
        _style("ch2", "chart", ("chart-properties", {"chart:auto-position": "true"})),
        _style("ch3", "chart", ("chart-properties", {"chart:include-hidden-cells": "false"})),
        _style("ch4", "chart", ("chart-properties", {"chart:display-label": "true"})),
        _style(
            "ch5",
            "chart",
            ("chart-properties", {"chart:display-label": "true", "chart:gap-width": "0", "chart:overlap": "0"}),
        ),
        _style("ch6", "chart", ("graphic-properties", {"svg:stroke-color": "#d9d9d9"})),
        _style("ch7", "chart", ("graphic-properties", {"draw:stroke": "none", "draw:fill": "none"})),
    ]
    series = ""
    for number, look in enumerate(bound.looks):
        edge = {"draw:stroke": "solid", "svg:stroke-color": OUTLINE if look.outline else "#ffffff"}
        styles.append(_style(f"chs{number}", "chart", ("graphic-properties", {**edge, **_fill(look)})))
        column = column_name(number + 1)
        series += (
            f'<chart:series chart:style-name="chs{number}" chart:class="chart:bar"'
            f' chart:values-cell-range-address="local-table.${column}$2:.${column}${count + 1}"'
            f' chart:label-cell-address="local-table.${column}$1"/>'
        )
    x_axis = (
        '<chart:axis chart:dimension="x" chart:name="primary-x" chart:style-name="ch4">'
        f"{_title(titles['x']) if titles.get('x') else ''}"
        f'<chart:categories table:cell-range-address="local-table.$A$2:.$A${count + 1}"/></chart:axis>'
    )
    y_axis = (
        '<chart:axis chart:dimension="y" chart:name="primary-y" chart:style-name="ch5">'
        f"{_title(bound.translate(dict(SHOW_AS)[str(drawing.options['show_as'])]))}{grid}</chart:axis>"
    )
    legend = (
        '<chart:legend chart:legend-position="end" style:legend-expansion="high" chart:style-name="ch2"/>'
        if spec.legend and len(bound.series) > 1
        else ""
    )
    content = (
        f'{_DECLARATION}<office:document-content {_DECLARED} office:version="1.3">'
        f"<office:automatic-styles>{''.join(styles)}</office:automatic-styles>"
        "<office:body><office:chart>"
        f'<chart:chart svg:width="{text_of(width)}" svg:height="{text_of(height)}" xlink:href=".." xlink:type="simple" '
        'chart:class="chart:bar" chart:style-name="ch1">'
        f"{_title(spec.title) if spec.title else ''}{legend}"
        '<chart:plot-area chart:style-name="ch3" chart:data-source-has-labels="both">'
        f'{x_axis}{y_axis}{series}<chart:wall chart:style-name="ch7"/></chart:plot-area>'
        f"{_local_table(drawn)}</chart:chart></office:chart></office:body></office:document-content>"
    )
    return content.encode()


def chart_document(model: WorkbookModel, spec: ChartSpec, width: int, height: int) -> bytes | None:  # noqa: PLR0914 (what a chart part says)
    """The ``content.xml`` of the embedded chart for ``spec`` drawn at ``width`` by ``height`` pixels, or ``None`` when
    a file has no such chart."""
    if spec.subplot.kind == "histogram":
        return _bins_document(model, spec, width, height)
    chart = drawn_chart(model, spec)
    if chart is None or chart.kind not in OWN_CHARTS:
        return None
    sheet, plan, kind, options, bound = (
        model.sheets[chart.sheet].name,
        chart.plan,
        chart.kind,
        chart.options,
        chart.bound,
    )
    x_title, y_title = chart.titles.get("x", ""), chart.titles.get("y", "")
    drawn_class = ("ring" if options["hole"] else "circle") if kind == "pie" else kind
    whole = "" if chart.whole is None else f' table:cell-range-address="{address(sheet, chart.whole)}"'
    plot: dict[str, str] = {"chart:include-hidden-cells": "false"}
    if kind != "bar":
        plot["chart:treat-empty-cells"] = "leave-gap"
    if kind == "area" and options["stacked"]:
        plot["chart:stacked"] = "true"
    by_time = kind in ("line", "area") and bound.places is not None
    x_axis_style = {"chart:display-label": "true"}
    if by_time or (kind == "scatter" and bound.dated):  # (the dates as the cells show them, D1872)
        x_axis_style["chart:link-data-style-to-source"] = "true"
    styles = [
        _style(
            "ch1",
            "chart",
            ("graphic-properties", {"draw:stroke": "none", "draw:fill": "solid", "draw:fill-color": "#ffffff"}),
        ),
        _style("ch2", "chart", ("chart-properties", {"chart:auto-position": "true"})),
        _style("ch3", "chart", ("chart-properties", plot)),
        _style("ch4", "chart", ("chart-properties", x_axis_style)),
        _style(
            "ch5",
            "chart",
            ("chart-properties", {"chart:display-label": "true", "chart:gap-width": "20", "chart:overlap": "-10"}),
        ),
        _style("ch6", "chart", ("graphic-properties", {"svg:stroke-color": "#d9d9d9"})),
        _style("ch7", "chart", ("graphic-properties", {"draw:stroke": "none", "draw:fill": "none"})),
    ]
    domain = (
        f'<chart:domain table:cell-range-address="{address(sheet, plan.categories)}"/>'
        if kind == "scatter" and plan.categories
        else ""
    )
    series_xml = ""
    for number, (one, drawn) in enumerate(zip(plan.series, bound.series, strict=False)):
        styles.append(_style(f"chs{number}", "chart", *_series_style(kind, bound.looks[number], options)))
        label = f' chart:label-cell-address="{address(sheet, (one.label, one.label))}"' if one.label else ""
        points = _points(kind, number, drawn, options, styles, bound)
        series_xml += (
            f'<chart:series chart:style-name="chs{number}"'
            f' chart:values-cell-range-address="{address(sheet, one.values)}"'
            f'{label} chart:class="chart:{drawn_class}"'
            + (f">{domain}{points}</chart:series>" if domain or points else "/>")
        )
    categories = (
        f'<chart:categories table:cell-range-address="{address(sheet, plan.categories)}"/>'
        if plan.categories and kind != "scatter"
        else ""
    )
    rows = ' chart:series-source="rows"' if spec.subplot.source.series_in == "rows" else ""
    labels = _LABELS[(plan.first_row_is_header, plan.first_column_is_header)]
    grid = '<chart:grid chart:class="major" chart:style-name="ch6"/>' if options.get("gridlines") else ""
    time, scale = "", ""
    if by_time:
        time = f' xmlns:chartooo="{CHARTOOO}" chartooo:axis-type="date"'
        scale = '<chartooo:date-scale chart:base-time-unit="days"/>'
    x_axis = (
        f'<chart:axis chart:dimension="x" chart:name="primary-x" chart:style-name="ch4"{time}>{scale}'
        f"{_title(x_title) if x_title else ''}{grid if kind == 'scatter' else ''}{categories}</chart:axis>"
    )
    y_axis = (
        '<chart:axis chart:dimension="y" chart:name="primary-y" chart:style-name="ch5">'
        f"{_title(y_title) if y_title else ''}{grid}</chart:axis>"
        if kind != "pie"
        else ""
    )
    named_at_ends = kind == "line" and options["end_names"]
    legend = (
        '<chart:legend chart:legend-position="end" style:legend-expansion="high" chart:style-name="ch2"/>'
        if spec.legend and not named_at_ends
        else ""
    )
    content = (
        f'{_DECLARATION}<office:document-content {_DECLARED} office:version="1.3">'
        f"<office:automatic-styles>{''.join(styles)}</office:automatic-styles>"
        "<office:body><office:chart>"
        f'<chart:chart svg:width="{text_of(width)}" svg:height="{text_of(height)}" xlink:href=".." xlink:type="simple" '
        f'chart:class="chart:{drawn_class}" chart:style-name="ch1">'
        f"{_title(spec.title) if spec.title else ''}{legend}"
        f'<chart:plot-area chart:style-name="ch3"{whole} '
        f'chart:data-source-has-labels="{labels}"{rows}>{x_axis}{y_axis}{series_xml}'
        '<chart:wall chart:style-name="ch7"/></chart:plot-area>'
        f"{_local_table(bound)}</chart:chart></office:chart></office:body></office:document-content>"
    )
    return content.encode()


def place_of(placed: Placed, rotation: int = 0) -> dict[str, str]:
    """Where a frame is and how big, as the attributes of a ``draw:frame``: its distance from the corner of its tab
    (``svg:x``, ``svg:y``) or, turned by ``rotation`` degrees, the ``draw:transform`` that turns it about its centre
    and puts it there. Every drawing of a tab is placed this way, a chart and a picture alike (D1477)."""
    size = {"svg:width": text_of(placed.width), "svg:height": text_of(placed.height)}
    box = tuple(pixels * CM_PER_PIXEL for pixels in (placed.x, placed.y, placed.width, placed.height))
    transform = transform_of(rotation, box)  # type: ignore[arg-type]
    if transform is None:
        return {**size, "svg:x": text_of(placed.x), "svg:y": text_of(placed.y)}
    return {**size, "draw:transform": transform}


def frame_element(folder: str, name: str, placed: Placed) -> etree._Element:
    """The ``draw:frame`` of a chart whose part is ``folder`` (``Object 1``), where ``placed`` says."""
    frame = etree.Element(_q("draw:frame"), nsmap={p: u for p, u in NS.items() if p != "xml"})
    for key, value in {"draw:z-index": str(placed.layer), "draw:name": name, **place_of(placed)}.items():
        frame.set(_q(key), value)
    chart = etree.SubElement(frame, _q("draw:object"))
    for key, value in {
        "xlink:href": f"./{folder}",
        "xlink:type": "simple",
        "xlink:show": "embed",
        "xlink:actuate": "onLoad",
    }.items():
        chart.set(_q(key), value)
    if placed.obj.body.description:
        etree.SubElement(frame, _q("svg:desc")).text = xml_safe(placed.obj.body.description)
    return frame


# ------------------------------------------------------------------------------------------------ reading
def _text_of(element: etree._Element | None) -> str:
    if element is None:
        return ""
    return "\n".join(
        "".join(str(part) for part in paragraph.itertext()) for paragraph in element.iterfind("text:p", NS)
    ).strip()


def _properties(root: etree._Element, name: str | None, kind: str = "chart") -> dict[str, str]:
    """The properties of the automatic style ``name`` of a chart part, by their local name: its ``chart:`` ones (or,
    with ``kind`` "graphic", its ``draw:`` ones)."""
    prefix, element = ("chart", "style:chart-properties") if kind == "chart" else ("draw", "style:graphic-properties")
    for style in root.iterfind("office:automatic-styles/style:style", NS):
        if name and style.get(_q("style:name")) == name:
            found: dict[str, str] = {}
            for properties in style.iterfind(element, NS):
                for key, value in properties.attrib.items():
                    if str(key).startswith(f"{{{NS[prefix]}}}"):
                        found[local_name(str(key))] = str(value)
            return found
    return {}


#: The kinds of the model, and what the styles of each may not say: what makes it another chart than the model draws.
_KINDS = {
    "chart:bar": ("bar", _NOT_THE_MODELS),
    "chart:line": ("line", ("vertical", "stacked", "percentage", "three-dimensional", "deep", "interpolation")),
    "chart:area": ("area", ("vertical", "percentage", "three-dimensional", "deep")),
    "chart:scatter": ("scatter", ("vertical", "stacked", "percentage", "three-dimensional", "deep", "interpolation")),
    "chart:circle": ("pie", ("three-dimensional", "deep")),
    "chart:ring": ("pie", ("three-dimensional", "deep")),
}
#: The kinds an embedded chart of ods holds; a histogram is a bar chart of its bins, the others pictures (D1941).
OWN_CHARTS = ("bar", "line", "area", "scatter", "pie")


def _is_the_models(root: etree._Element, chart: etree._Element, plot: etree._Element, kind: str) -> bool:
    """Whether the styles of a chart leave it a chart of ``kind`` as the model draws it: a bar chart upright, side by
    side, a line or a scatter chart straight and not stacked, an area chart not to 100 percent, in two dimensions."""
    _, not_ours = _KINDS[chart.get(_q("chart:class"), "")]
    styles = (chart.get(_q("chart:style-name")), plot.get(_q("chart:style-name")))
    for name in styles:
        found = _properties(root, name)
        if any(found.get(key) not in (None, "false", "none") for key in not_ours):
            return False
    return True


def _named_areas(  # noqa: PLR0912 (each way the cells are not one range of one sheet)
    plot: etree._Element, sheet_ids: SheetIds, kind: str
) -> tuple[SheetId, Area | None, list[tuple[Area, Area | None]]] | None:
    """The cells a chart names, all on one sheet: ``(sheet, categories, [(values, label), ...])``; ``None`` when it
    names cells of several sheets, of one that is not in the file, or something that is not a range. A scatter
    chart's categories are the X of each series (``chart:domain``), the same for all."""
    axis = next((a for a in plot.iterfind("chart:axis", NS) if a.get(_q("chart:dimension")) == "x"), None)
    named = None if axis is None else axis.find("chart:categories", NS)
    sheets: set[SheetId] = set()
    categories: Area | None = None
    if kind != "scatter" and named is not None and named.get(_q("table:cell-range-address")):
        found = _read_area(named.get(_q("table:cell-range-address")), sheet_ids)
        if found is None:
            return None
        sheets.add(found[0])
        categories = found[1]
    series: list[tuple[Area, Area | None]] = []
    for one in plot.iterfind("chart:series", NS):
        allowed = ("chart:circle", "chart:ring") if kind == "pie" else (f"chart:{kind}",)
        if one.get(_q("chart:class")) not in (None, *allowed):
            return None
        values = _read_area(one.get(_q("chart:values-cell-range-address")), sheet_ids)
        if values is None:
            return None
        sheets.add(values[0])
        label = None
        if one.get(_q("chart:label-cell-address")):
            found = _read_area(one.get(_q("chart:label-cell-address")), sheet_ids)
            if found is None or found[1][0] != found[1][1]:
                return None
            sheets.add(found[0])
            label = found[1]
        if kind == "scatter":
            domains = one.findall("chart:domain", NS)
            found = None if len(domains) != 1 else _read_area(domains[0].get(_q("table:cell-range-address")), sheet_ids)
            if found is None or (categories is not None and found[1] != categories):
                return None
            sheets.add(found[0])
            categories = found[1]
        series.append((values[1], label))
    if len(sheets) != 1 or not series:
        return None
    return next(iter(sheets)), categories, series


def _labelled_at_an_end(root: etree._Element, one: etree._Element) -> bool:
    """Whether a series has its name written beside one of its values, as the model writes it at the last (D1925)."""
    return any(
        _properties(root, point.get(_q("chart:style-name"))).get("data-label-series") == "true"
        for point in one.iterfind("chart:data-point", NS)
    )


def _options_of(root: etree._Element, plot: etree._Element, kind: str) -> dict[str, OptionValue]:
    """The options of a kind (beside the gridlines) as the styles of a chart say them."""
    series = plot.findall("chart:series", NS)
    styled = [one.get(_q("chart:style-name")) for one in series]
    if kind == "line":
        markers = all(_properties(root, name).get("symbol-type") not in (None, "none") for name in styled)
        labelled = all(_labelled_at_an_end(root, one) for one in series)
        return {"markers": markers, "end_names": end_names_back(labelled, len(series))}
    if kind == "area":
        return {"stacked": _properties(root, plot.get(_q("chart:style-name"))).get("stacked") == "true"}
    if kind == "scatter":
        return {"lines": all(_properties(root, name, "graphic").get("stroke") != "none" for name in styled)}
    return {}


def read_chart(content: bytes, sheet_ids: SheetIds) -> ReadChart | None:  # noqa: PLR0911 (each way a chart is not the model's)
    """The chart of an embedded chart part (``Object 1/content.xml``) as the model holds it, or ``None`` when it is
    not a chart of one of the model's kinds that is drawn the way the model draws one over cells of one sheet of this
    file. ``sheet_ids`` says which sheet a name is. The width and the height are those of the chart itself, a frame's
    own replace them."""
    try:
        root = etree.fromstring(content, etree.XMLParser(resolve_entities=False, no_network=True))
    except etree.XMLSyntaxError:
        return None
    chart = root.find("office:body/office:chart/chart:chart", NS)
    plot = None if chart is None else chart.find("chart:plot-area", NS)
    if chart is None or plot is None or chart.get(_q("chart:class")) not in _KINDS:
        return None
    kind, _ = _KINDS[chart.get(_q("chart:class"), "")]
    if not _is_the_models(root, chart, plot, kind):
        return None
    named = _named_areas(plot, sheet_ids, kind)
    if named is None:
        return None
    sheet, categories, series = named
    (r0, c0), (r1, c1) = series[0][0]
    rows = plot.get(_q("chart:series-source")) == "rows" or (r0 == r1 and c0 != c1)
    drawn = plan_from(sheet, categories, series, rows)
    if drawn is None:
        return None
    first, last, header_row, _ = drawn
    x_axis = next((a for a in plot.iterfind("chart:axis", NS) if a.get(_q("chart:dimension")) == "x"), None)
    y_axis = next((a for a in plot.iterfind("chart:axis", NS) if a.get(_q("chart:dimension")) == "y"), None)
    options = _options_of(root, plot, kind)
    if kind == "pie":
        options = {"hole": chart.get(_q("chart:class")) == "chart:ring"}
    named_at_ends = kind == "line" and all(_labelled_at_an_end(root, one) for one in plot.iterfind("chart:series", NS))
    spec = spec_of(
        first,
        last,
        rows=rows,
        header_row=header_row,
        title=_text_of(chart.find("chart:title", NS)),
        x_title=_text_of(None if x_axis is None else x_axis.find("chart:title", NS)),
        y_title=_text_of(None if y_axis is None else y_axis.find("chart:title", NS)),
        legend=named_at_ends or chart.find("chart:legend", NS) is not None,
        gridlines=y_axis is not None and y_axis.find("chart:grid", NS) is not None,
        kind=kind,
        options=options,
    )
    if spec is None:
        return None
    width, height = (pixels_of(chart.get(_q(f"svg:{side}"))) for side in ("width", "height"))
    return ReadChart(spec, width or 0, height or 0, "")


def holds_a_chart(frame: etree._Element) -> str | None:
    """The folder a frame's embedded object is in (``Object 1``), or ``None`` for a frame that holds none."""
    held = frame.find("draw:object", NS)
    href = None if held is None else held.get(_q("xlink:href"))
    if not href:
        return None
    return href.removeprefix("./").rstrip("/") or None


def sizes_of(frame: etree._Element, chart: ReadChart) -> tuple[int, int] | None:
    """The size in pixels a frame gives its chart (the frame's own, then the chart's), or ``None`` when the model cannot
    hold an object so small."""
    width = pixels_of(frame.get(_q("svg:width"))) or chart.width
    height = pixels_of(frame.get(_q("svg:height"))) or chart.height
    return (width, height) if min(width, height) >= MIN_OBJECT_SIZE else None


# ------------------------------------------------------------------------------------------------ a file's charts
Parts = dict[str, tuple[bytes | None, str]]


@dataclass
class ChartOut:
    """One chart ready for a file: its frame, and the parts it needs (the folder and its ``content.xml``)."""

    frame: etree._Element
    parts: Parts


def a_chart(model: WorkbookModel, spec: ChartSpec, number: int, placed: Placed) -> ChartOut | None:
    """The chart for ``spec`` as ``Object {number}``, where ``placed`` says; ``None`` when it reads no cells."""
    document = chart_document(model, spec, round(placed.width), round(placed.height))
    if document is None:
        return None
    folder = f"Object {number}"
    parts: Parts = {f"{folder}/": (None, CHART_MEDIA), f"{folder}/content.xml": (document, "text/xml")}
    styles = chart_styles(model, spec)
    if styles is not None:
        parts[f"{folder}/styles.xml"] = (styles, "text/xml")
    return ChartOut(frame_element(folder, placed.obj.body.name or f"Chart {number}", placed), parts)


def new_shapes() -> etree._Element:
    """An empty ``table:shapes``."""
    return etree.Element(_q("table:shapes"), nsmap={p: u for p, u in NS.items() if p != "xml"})
