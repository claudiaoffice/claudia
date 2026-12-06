"""Charts in an xlsx file (D463).

A chart of an xlsx file is a ``graphicFrame`` in the drawing of a sheet (``xl/drawings/drawing1.xml``), pinned by an
anchor to a cell, and a part of its own (``xl/charts/chart1.xml``) that says what kind of chart it is, its titles,
legend and gridlines, and for each series the cells it reads (``Data!$B$2:$B$5``) and the cell that names it, with a
copy of the numbers (``numCache``) for a program that does not calculate.

What of the model's charts is written, and what of a file's is read, is what the ods does (:mod:`.ods_charts`, D462): a
bar chart over one range, one series per column (or row), read back as the same definition; every other chart of a
file stays in it, untouched, and is counted (``chart``). The differences are the file's own: a chart is told apart by
its **anchor** (a ``oneCellAnchor`` has the size the chart is, a ``twoCellAnchor`` two cells it reaches, from which
the size is worked out with the widths and heights the sheet has), and Excel has **no direction of series**: whether
the series of a chart are the columns or the rows of its range is told by the cells they read.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from functools import cache
from io import BytesIO
from xml.sax.saxutils import escape

from lxml import etree

from claudia_computes import MAX_OBJECTS_PER_SHEET, ChartSpec, SheetId, WorkbookModel
from claudia_computes.chart_colours import OUTLINE, SeriesLook
from claudia_computes.chart_kinds import OptionValue
from claudia_computes.chart_kinds.along import last_value, lone
from claudia_computes.chart_kinds.pie import LABELLED, OTHER_COLOUR, slice_colours, slices
from claudia_computes.limits import MAX_COLS, MAX_ROWS
from claudia_computes.model import MIN_OBJECT_SIZE
from claudia_computes.refs import column_index, column_name
from claudia_core.assets import MAX_ALT_CHARS
from claudia_odf_io import xml_safe
from claudia_opc_io import EMU_PER_PIXEL, turning_angle

from ._charts import FileChart as SharedFileChart
from ._placed import Pin, Placed
from .chart_plan import Area, DrawnChart, ReadChart, drawn_chart, end_names_back, number_text, plan_from, spec_of
from .xlsx_layout import PIXELS_PER_CHARACTER, POINTS_PER_PIXEL
from .xlsx_read import Package, WorksheetPart, parse_xml, related, relationships

NS = {
    "c": "http://schemas.openxmlformats.org/drawingml/2006/chart",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "xdr": "http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "x": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
}
#: The media types of a chart and of a drawing.
CHART_TYPE = "application/vnd.openxmlformats-officedocument.drawingml.chart+xml"
DRAWING_TYPE = "application/vnd.openxmlformats-officedocument.drawing+xml"
_DECLARATION = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
_ROOT = 'xmlns:c="{c}" xmlns:a="{a}" xmlns:r="{r}"'.format(**NS)
_ANCHORS = ("oneCellAnchor", "twoCellAnchor")
_ADDRESS = re.compile(
    r"^(?:'(?P<quoted>(?:[^']|'')+)'|(?P<plain>[^'!()]+))!"
    r"\$?(?P<c1>[A-Za-z]{1,3})\$?(?P<r1>\d+)(?::\$?(?P<c2>[A-Za-z]{1,3})\$?(?P<r2>\d+))?$"
)


def _q(prefix: str, tag: str) -> str:
    return f"{{{NS[prefix]}}}{tag}"


# ------------------------------------------------------------------------------------------------ addresses
def sheet_text(name: str) -> str:
    """A sheet's name as a formula writes it: bare when it can be, else in quotes."""
    plain = re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name) and not re.fullmatch(r"[A-Za-z]{1,3}\d+|[Rr]\d*[Cc]\d*", name)
    return name if plain else "'" + name.replace("'", "''") + "'"


def _cell_text(cell: tuple[int, int]) -> str:
    return f"${column_name(cell[1])}${cell[0] + 1}"


def address(sheet: str, area: Area) -> str:
    """``Data!$B$2:$B$5``: the way a chart names cells (one cell as a single one)."""
    first, last = area
    cells = _cell_text(first) if first == last else f"{_cell_text(first)}:{_cell_text(last)}"
    return f"{sheet_text(sheet)}!{cells}"


def read_address(text: str | None, sheet_ids: Mapping[str, SheetId]) -> tuple[SheetId, Area] | None:
    """The sheet and the cells of an address of a chart, or ``None`` for what is not one range of a sheet of the file
    (a union, a name, a sheet that is not there, a cell off the grid). ``sheet_ids`` maps names, folded, to sheets."""
    found = _ADDRESS.match((text or "").strip())
    if found is None:
        return None
    name = found["quoted"].replace("''", "'") if found["quoted"] is not None else found["plain"]
    sheet = sheet_ids.get(name.casefold())
    first_column, first_row = column_index(found["c1"]), int(found["r1"]) - 1
    last_column = column_index(found["c2"]) if found["c2"] else first_column
    last_row = int(found["r2"]) - 1 if found["r2"] else first_row
    low, high = (
        (min(first_row, last_row), min(first_column, last_column)),
        (
            max(first_row, last_row),
            max(first_column, last_column),
        ),
    )
    if sheet is None or high[0] >= MAX_ROWS or high[1] >= MAX_COLS or low[0] < 0:
        return None
    return sheet, (low, high)


# ------------------------------------------------------------------------------------------------ writing
def _text(value: str) -> str:
    return escape(xml_safe(value))


def _title(text: str, *, vertical: bool = False) -> str:
    rotation = ' rot="-5400000" vert="horz"' if vertical else ""
    return (
        f"<c:title><c:tx><c:rich><a:bodyPr{rotation}/><a:lstStyle/><a:p><a:r><a:t>{_text(text)}</a:t></a:r></a:p>"
        '</c:rich></c:tx><c:overlay val="0"/></c:title>'
    )


def _strings(sheet: str, area: Area, values: Sequence[str]) -> str:
    points = "".join(f'<c:pt idx="{place}"><c:v>{_text(value)}</c:v></c:pt>' for place, value in enumerate(values))
    return (
        f'<c:strRef><c:f>{_text(address(sheet, area))}</c:f><c:strCache><c:ptCount val="{len(values)}"/>{points}'
        "</c:strCache></c:strRef>"
    )


def _numbers(sheet: str, area: Area, values: Sequence[float | None], code: str = "General") -> str:
    """A reference to numbers with a copy of them; a missing one has no point in the copy (``dispBlanksAs``)."""
    points = "".join(
        f'<c:pt idx="{place}"><c:v>{number_text(value)}</c:v></c:pt>'
        for place, value in enumerate(values)
        if value is not None
    )
    return (
        f"<c:numRef><c:f>{_text(address(sheet, area))}</c:f><c:numCache><c:formatCode>{_text(code)}</c:formatCode>"
        f'<c:ptCount val="{len(values)}"/>{points}</c:numCache></c:numRef>'
    )


#: Plotly's patterns as DrawingML presets.
_PRESETS = {
    "/": "wdUpDiag", "\\": "wdDnDiag", "x": "diagCross", "-": "horz", "|": "vert", "+": "cross", ".": "pct50",
}  # fmt: skip


def _colour(colour: str, alpha: float = 1.0) -> str:
    value = colour.removeprefix("#").upper()
    if alpha >= 1:
        return f'<a:srgbClr val="{value}"/>'
    return f'<a:srgbClr val="{value}"><a:alpha val="{round(alpha * 100000)}"/></a:srgbClr>'


#: Plotly's dashes as DrawingML presets, in the order of ``DASHES`` (D1928).
_DASHES = ("solid", "dash", "sysDot", "dashDot", "lgDash", "lgDashDot", "lgDashDotDot", "sysDash")
#: Plotly's shapes of a point as DrawingML's, in the order of ``SHAPES`` (D1928).
_SHAPES = ("circle", "square", "diamond", "triangle", "x", "plus", "star", "dash")
#: The dark outline of a bar or a point hard to see (D1928).
_OUTLINE = f'<a:ln w="9525"><a:solidFill>{_colour(OUTLINE)}</a:solidFill></a:ln>'
#: The dark edge each side of a line hard to see: a glow of the outline's colour (D1928).
_EDGE = f'<a:effectLst><a:glow rad="12700">{_colour(OUTLINE)}</a:glow></a:effectLst>'


def _fill(look: SeriesLook, alpha: float = 1.0) -> str:
    color = _colour(look.colour, alpha)
    if not look.pattern:
        return f"<a:solidFill>{color}</a:solidFill>"
    return (
        f'<a:pattFill prst="{_PRESETS[look.pattern]}"><a:fgClr>{color}</a:fgClr>'
        '<a:bgClr><a:srgbClr val="FFFFFF"/></a:bgClr></a:pattFill>'
    )


def _line(colour: str | None, width: int = 28575, dash: int = 0) -> str:
    """The stroke of a line, dashed as the ``dash``-th of :data:`_DASHES`, or none."""
    if colour is None:
        return '<a:ln w="19050"><a:noFill/></a:ln>'
    dashed = f'<a:prstDash val="{_DASHES[dash % len(_DASHES)]}"/>' if dash else ""
    return f'<a:ln w="{width}" cap="rnd"><a:solidFill>{_colour(colour)}</a:solidFill>{dashed}<a:round/></a:ln>'


def _marker(colour: str | None, size: int = 5, look: SeriesLook | None = None) -> str:
    """A dot of each value, or none; with ``look``, in its shape and with its outline."""
    if colour is None:
        return '<c:marker><c:symbol val="none"/></c:marker>'
    shape = "circle" if look is None else _SHAPES[look.mark % len(_SHAPES)]
    edge = _OUTLINE if look is not None and look.outline else _line(colour, 9525)
    dot = f"<a:solidFill>{_colour(colour)}</a:solidFill>{edge}"
    return f'<c:marker><c:symbol val="{shape}"/><c:size val="{size}"/><c:spPr>{dot}</c:spPr></c:marker>'


_LABEL_OFF = (
    '<c:showLegendKey val="0"/><c:showVal val="0"/><c:showCatName val="0"/><c:showSerName val="0"/>'
    '<c:showPercent val="0"/><c:showBubbleSize val="0"/>'
)


def _end_name(at: int | None) -> str:
    """The name of a series written beside its last value (D1925)."""
    if at is None:
        return ""
    name = _LABEL_OFF.replace('<c:showSerName val="0"/>', '<c:showSerName val="1"/>')
    return f'<c:dLbls><c:dLbl><c:idx val="{at}"/><c:dLblPos val="r"/>{name}</c:dLbl>{_LABEL_OFF}</c:dLbls>'


def _lone_dots(values: Sequence[float | None], colour: str) -> str:
    """A dot of each value that has no neighbour, which a line alone does not show (Q16)."""
    return "".join(
        f'<c:dPt><c:idx val="{place}"/>{_marker(colour)}<c:bubble3D val="0"/></c:dPt>'
        for place, alone in enumerate(lone(values))
        if alone
    )


_GRID = (
    '<c:majorGridlines><c:spPr><a:ln w="9525"><a:solidFill><a:srgbClr val="D9D9D9"/></a:solidFill></a:ln>'
    "</c:spPr></c:majorGridlines>"
)
_TICKS = '<c:majorTickMark val="out"/><c:minorTickMark val="none"/><c:tickLblPos val="nextTo"/>'


def _value_axis(axis: int, crosses: int, position: str, title: str, *, grid: bool, code: str = "General") -> str:
    vertical = position == "l"
    return (
        f'<c:valAx><c:axId val="{axis}"/><c:scaling><c:orientation val="minMax"/></c:scaling><c:delete val="0"/>'
        f'<c:axPos val="{position}"/>{_GRID if grid else ""}{_title(title, vertical=vertical) if title else ""}'
        f'<c:numFmt formatCode="{_text(code)}" sourceLinked="1"/>{_TICKS}<c:crossAx val="{crosses}"/>'
        f'<c:crosses val="autoZero"/><c:crossBetween val="{"between" if vertical else "midCat"}"/></c:valAx>'
    )


def _category_axis(title: str, code: str | None, *, by_time: bool) -> str:
    """The axis of the categories: one step each (also of dates in a bar, which a file must not take for a time axis,
    Q25), or a time axis of dates in the number format they are shown in (D1872)."""
    titled = _title(title) if title else ""
    if by_time:
        return (
            '<c:dateAx><c:axId val="500000001"/><c:scaling><c:orientation val="minMax"/></c:scaling>'
            f'<c:delete val="0"/><c:axPos val="b"/>{titled}<c:numFmt formatCode="{_text(code or "General")}"'
            f' sourceLinked="1"/>{_TICKS}<c:crossAx val="500000002"/><c:crosses val="autoZero"/><c:auto val="1"/>'
            '<c:lblOffset val="100"/><c:baseTimeUnit val="days"/></c:dateAx>'
        )
    auto, shown = ("0", code) if code else ("1", "General")
    return (
        '<c:catAx><c:axId val="500000001"/><c:scaling><c:orientation val="minMax"/></c:scaling><c:delete val="0"/>'
        f'<c:axPos val="b"/>{titled}<c:numFmt formatCode="{_text(shown)}" sourceLinked="1"/>{_TICKS}'
        f'<c:crossAx val="500000002"/><c:crosses val="autoZero"/><c:auto val="{auto}"/>'
        '<c:lblAlgn val="ctr"/><c:lblOffset val="100"/><c:noMultiLvlLbl val="0"/></c:catAx>'
    )


_AXES = '<c:axId val="500000001"/><c:axId val="500000002"/>'


def _series(chart: DrawnChart, sheet: str) -> str:
    """The ``c:ser`` of each series, as its kind draws it: bars, a line, an area, or points of X against Y."""
    plan, bound, options, kind = chart.plan, chart.bound, chart.options, chart.kind
    code = chart.date_code or "General"
    along = "" if plan.categories is None else _strings(sheet, plan.categories, list(bound.categories))
    if plan.categories is not None and bound.places is not None:  # (along time or values: the numbers themselves)
        along = _numbers(sheet, plan.categories, list(bound.places), code)
    if kind == "pie":
        return _pie_series(chart, sheet, along)
    written = ""
    for number, (one, drawn) in enumerate(zip(plan.series, bound.series, strict=False)):
        name = "" if one.label is None else f"<c:tx>{_strings(sheet, (one.label, one.label), [drawn.name])}</c:tx>"
        head = f'<c:ser><c:idx val="{number}"/><c:order val="{number}"/>{name}'
        look = bound.looks[number]
        colour = look.colour
        values = _numbers(sheet, one.values, drawn.values)
        categories = f"<c:cat>{along}</c:cat>" if along else ""
        if kind == "bar":
            shape = f"{_fill(look)}{_OUTLINE if look.outline else ''}"
            body = f'<c:spPr>{shape}</c:spPr><c:invertIfNegative val="0"/>{categories}<c:val>{values}</c:val>'
        elif kind == "line":
            dots = "" if options["markers"] else _lone_dots(drawn.values, colour)
            label = _end_name(last_value(drawn)) if options["end_names"] else ""
            marker = _marker(colour if options["markers"] else None)
            stroke = _line(colour, dash=look.mark) + (_EDGE if look.outline else "")
            body = (
                f'<c:spPr>{stroke}</c:spPr>{marker}{dots}{label}{categories}<c:val>{values}</c:val><c:smooth val="0"/>'
            )
        elif kind == "area":
            see = _fill(look, 0.8 if options["stacked"] else 0.35)
            edge = _line(OUTLINE if look.outline else colour, 19050 if look.outline else 12700)
            body = f"<c:spPr>{see}{edge}</c:spPr>{categories}<c:val>{values}</c:val>"
        else:
            stroke = _line(colour, 19050) if options["lines"] else _line(None)
            x_values = f"<c:xVal>{along}</c:xVal>" if along else ""
            points = f"{_marker(colour, 7, look)}{x_values}<c:yVal>{values}</c:yVal>"
            body = f'<c:spPr>{stroke}</c:spPr>{points}<c:smooth val="0"/>'
        written += f"{head}{body}</c:ser>"
    return written


def _pie_series(chart: DrawnChart, sheet: str, along: str) -> str:
    """The one ``c:ser`` of a pie: a slice for each row, in the colour claudia draws it (D1943), the slices folded into
    "Other" in its grey, and the name and percent on a slice of 10 % or more (D1944)."""
    plan, bound = chart.plan, chart.bound
    one, drawn = plan.series[0], bound.series[0]
    pieces, _ = slices(bound)
    colours, outlined = slice_colours(pieces)
    by_name = {piece.name: (colour, out) for piece, colour, out in zip(pieces, colours, outlined, strict=True)}
    folded = {name for piece in pieces for name in piece.folded}
    total = sum(value for value in drawn.values if value is not None and value > 0) or 1.0
    points, labels = "", ""
    for index, (name, value) in enumerate(zip(bound.categories, drawn.values, strict=False)):
        colour, out = (OTHER_COLOUR, False) if name in folded else by_name.get(name, (OTHER_COLOUR, False))
        fill = f"<a:solidFill>{_colour(colour)}</a:solidFill>"
        edge = _OUTLINE if out else _GAP
        points += f'<c:dPt><c:idx val="{index}"/><c:bubble3D val="0"/><c:spPr>{fill}{edge}</c:spPr></c:dPt>'
        if value is None or value / total < LABELLED or name in folded:
            labels += f'<c:dLbl><c:idx val="{index}"/><c:delete val="1"/></c:dLbl>'
    shown = '<c:showLegendKey val="0"/><c:showVal val="0"/><c:showCatName val="1"/><c:showSerName val="0"/>'
    shown += '<c:showPercent val="1"/><c:showBubbleSize val="0"/>'
    label = f'<c:dLbls>{labels}<c:dLblPos val="inEnd"/>{shown}<c:separator>\n</c:separator></c:dLbls>'
    name = "" if one.label is None else f"<c:tx>{_strings(sheet, (one.label, one.label), [drawn.name])}</c:tx>"
    values = _numbers(sheet, one.values, drawn.values)
    categories = f"<c:cat>{along}</c:cat>" if along else ""
    head = '<c:ser><c:idx val="0"/><c:order val="0"/>'
    return f"{head}{name}{points}{label}{categories}<c:val>{values}</c:val></c:ser>"


#: The surface gap between two slices, white as the page.
_GAP = '<a:ln w="19050"><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill></a:ln>'


def _plot(chart: DrawnChart, sheet: str) -> str:
    """What the ``c:plotArea`` of a chart holds: its kind's chart of its series, and its axes."""
    kind, options, series = chart.kind, chart.options, _series(chart, sheet)
    if kind == "pie":  # (no axes; a donut is Excel's doughnut chart)
        start = '<c:varyColors val="1"/>'
        if options["hole"]:
            return f'<c:doughnutChart>{start}{series}<c:firstSliceAng val="0"/><c:holeSize val="50"/></c:doughnutChart>'
        return f'<c:pieChart>{start}{series}<c:firstSliceAng val="0"/></c:pieChart>'
    x_title, y_title, grid = chart.titles["x"], chart.titles["y"], bool(options["gridlines"])
    y_axis = _value_axis(500000002, 500000001, "l", y_title, grid=grid)
    if kind == "scatter":
        x_axis = _value_axis(500000001, 500000002, "b", x_title, grid=grid, code=chart.date_code or "General")
        style = '<c:scatterStyle val="lineMarker"/><c:varyColors val="0"/>'
        return f"<c:scatterChart>{style}{series}{_AXES}</c:scatterChart>{x_axis}{y_axis}"
    if kind == "bar":
        head = '<c:barChart><c:barDir val="col"/><c:grouping val="clustered"/><c:varyColors val="0"/>'
        drawn = f'{head}{series}<c:gapWidth val="100"/>{_AXES}</c:barChart>'
    elif kind == "line":
        head = '<c:lineChart><c:grouping val="standard"/><c:varyColors val="0"/>'
        drawn = f'{head}{series}<c:marker val="1"/>{_AXES}</c:lineChart>'
    else:
        grouping = "stacked" if options["stacked"] else "standard"
        drawn = f'<c:areaChart><c:grouping val="{grouping}"/><c:varyColors val="0"/>{series}{_AXES}</c:areaChart>'
    by_time = kind != "bar" and chart.bound.places is not None
    x_axis = _category_axis(x_title, chart.date_code, by_time=by_time)
    return drawn + x_axis + y_axis


def chart_xml(model: WorkbookModel, spec: ChartSpec) -> bytes | None:
    """The ``chart1.xml`` of ``spec``, or ``None`` when the chart reads nothing (a named source that is gone)."""
    chart = drawn_chart(model, spec)
    if chart is None or chart.kind not in OWN_CHARTS:
        return None
    named_at_ends = chart.kind == "line" and chart.options["end_names"]
    legend = (
        '<c:legend><c:legendPos val="r"/><c:overlay val="0"/></c:legend>' if spec.legend and not named_at_ends else ""
    )
    body = (
        f'{_DECLARATION}<c:chartSpace {_ROOT}><c:roundedCorners val="0"/><c:chart>'
        f"{_title(spec.title) if spec.title else ''}"
        f'<c:autoTitleDeleted val="{0 if spec.title else 1}"/>'
        f"<c:plotArea><c:layout/>{_plot(chart, model.sheets[chart.sheet].name)}</c:plotArea>"
        f'{legend}<c:plotVisOnly val="1"/><c:dispBlanksAs val="gap"/></c:chart></c:chartSpace>'
    )
    return body.encode()


# ------------------------------------------------------------------------------------------------ reading
def _title_text(element: etree._Element | None) -> str:
    if element is None:
        return ""
    paragraphs = ("".join(t.text or "" for t in p.iter(_q("a", "t"))) for p in element.iter(_q("a", "p")))
    return "\n".join(paragraphs).strip()


def _reference(element: etree._Element | None, kind: str) -> str | None:
    """The cells a ``c:tx``, ``c:cat`` or ``c:val`` names (``kind`` is the reference it must be, ``None`` for any
    of the two kinds of a category), or ``None`` for one that holds literal data or a reference of another kind."""
    if element is None:
        return None
    for tag in (kind,) if kind else ("strRef", "numRef"):
        found = element.find(f"c:{tag}/c:f", NS)
        if found is not None and found.text:
            return found.text
    return None


#: The chart of each kind the model draws, with the axes it has beside it.
_DRAWN = {
    "barChart": ("bar", ({"catAx", "valAx"},)),
    "lineChart": ("line", ({"catAx", "valAx"}, {"dateAx", "valAx"})),
    "areaChart": ("area", ({"catAx", "valAx"}, {"dateAx", "valAx"})),
    "scatterChart": ("scatter", ({"valAx"},)),
    "pieChart": ("pie", (set(),)),
    "doughnutChart": ("pie", (set(),)),
}
#: The kinds a chart part of xlsx (``c:chart``) holds; a histogram and a box are Excel's newer charts, a heatmap a
#: picture (D1941).
OWN_CHARTS = ("bar", "line", "area", "scatter", "pie")
#: What makes a chart of a kind another one than the model draws: more than its own (Q6).
_MORE = ("upDownBars", "dropLines", "hiLowLines", "serLines")


def _val(element: etree._Element | None, tag: str) -> str | None:
    found = None if element is None else element.find(f"c:{tag}", NS)
    return None if found is None else found.get("val")


def _kind_of(chart: etree._Element) -> tuple[str, etree._Element] | None:  # noqa: PLR0911 (each way a chart is not the model's)
    """The kind and the chart element of a chart that is nothing but one of the model's kinds drawn the way the model
    draws it, with one pair of axes: a bar chart upright side by side, a line chart that is not stacked or smoothed, an
    area chart stacked or not (not to 100 percent), a scatter chart of points and straight lines."""
    plot = chart.find("c:plotArea", NS)
    if plot is None:
        return None
    drawn = [child for child in plot if isinstance(child.tag, str) and etree.QName(child).localname.endswith("Chart")]
    axes = [etree.QName(child).localname for child in plot if etree.QName(child).localname.endswith("Ax")]
    if len(drawn) != 1 or etree.QName(drawn[0]).localname not in _DRAWN:
        return None
    element = drawn[0]
    kind, pairs = _DRAWN[etree.QName(element).localname]
    if len(axes) != (0 if kind == "pie" else 2) or set(axes) not in pairs:
        return None
    if any(element.find(f"c:{more}", NS) is not None for more in _MORE):
        return None
    grouping = _val(element, "grouping")
    smooth = any(found.get("val") not in ("0", "false") for found in element.iter(_q("c", "smooth")))
    if kind == "bar" and (_val(element, "barDir") != "col" or grouping not in (None, "clustered")):
        return None
    if kind == "line" and (grouping not in (None, "standard") or smooth):
        return None
    if kind == "area" and grouping not in (None, "standard", "stacked"):
        return None
    if kind == "scatter" and (_val(element, "scatterStyle") not in (None, "lineMarker", "marker", "line") or smooth):
        return None
    return kind, element


def _options_of(kind: str, element: etree._Element, series: Sequence[etree._Element]) -> dict[str, OptionValue]:
    """The options of a kind (beside the gridlines) as a file says them."""
    if kind == "line":
        markers = all(_val(one.find("c:marker", NS), "symbol") not in (None, "none") for one in series)
        labelled = all(_end_named(one) for one in series)
        return {"markers": markers, "end_names": end_names_back(labelled, len(series))}
    if kind == "area":
        return {"stacked": _val(element, "grouping") == "stacked"}
    if kind == "scatter":
        return {"lines": not any(one.find("c:spPr/a:ln/a:noFill", NS) is not None for one in series)}
    if kind == "pie":
        return {"hole": etree.QName(element).localname == "doughnutChart"}
    return {}


def _end_named(one: etree._Element) -> bool:
    """Whether a series of a line has its name written beside one of its values, as the model writes it at the last."""
    return any(_val(label, "showSerName") == "1" for label in one.iterfind("c:dLbls/c:dLbl", NS))


def read_chart(content: bytes, sheet_ids: Mapping[str, SheetId]) -> ReadChart | None:  # noqa: PLR0911, PLR0912 (each way a chart is not the model's)
    """The chart of a chart part (``xl/charts/chart1.xml``) as the model holds it, or ``None`` when it is not a chart of
    one of the model's kinds drawn the way the model draws one over cells of one sheet of this file. ``sheet_ids`` maps
    the names of the sheets, folded, to them. The size is the anchor's, not the chart's."""
    try:
        root = etree.fromstring(content, etree.XMLParser(resolve_entities=False, no_network=True))
    except etree.XMLSyntaxError:
        return None
    chart = root.find("c:chart", NS)
    found_kind = None if chart is None else _kind_of(chart)
    if chart is None or found_kind is None:
        return None
    kind, element = found_kind
    along, values_tag = ("c:xVal", "c:yVal") if kind == "scatter" else ("c:cat", "c:val")
    sheets: set[SheetId] = set()
    categories: Area | None = None
    asked_for_categories = False
    series: list[tuple[Area, Area | None]] = []
    listed = list(element.iterfind("c:ser", NS))
    for one in listed:
        values = read_address(_reference(one.find(values_tag, NS), "numRef"), sheet_ids)
        if values is None:
            return None
        sheets.add(values[0])
        name = None
        if one.find("c:tx", NS) is not None:
            found = read_address(_reference(one.find("c:tx", NS), "strRef"), sheet_ids)
            if found is None or found[1][0] != found[1][1]:
                return None
            sheets.add(found[0])
            name = found[1]
        if one.find(along, NS) is not None:
            found = read_address(_reference(one.find(along, NS), ""), sheet_ids)
            if found is None or (asked_for_categories and found[1] != categories):
                return None
            sheets.add(found[0])
            categories, asked_for_categories = found[1], True
        elif asked_for_categories:
            return None
        series.append((values[1], name))
    if len(sheets) != 1 or not series or (kind == "scatter" and categories is None):
        return None
    shaped_as_rows = series[0][0][0][0] == series[0][0][1][0] and series[0][0][0][1] != series[0][0][1][1]
    drawn = None
    for rows in (shaped_as_rows, not shaped_as_rows):
        drawn = plan_from(next(iter(sheets)), categories, series, rows)
        if drawn is not None:
            break
    if drawn is None:
        return None
    first, last, header_row, _ = drawn
    plot = chart.find("c:plotArea", NS)
    assert plot is not None  # (it has a kind)
    value_axes = plot.findall("c:valAx", NS)
    if not value_axes:  # (a pie: no axes)
        spec = spec_of(
            first,
            last,
            rows=rows,
            header_row=header_row,
            title=_title_text(chart.find("c:title", NS)),
            x_title="",
            y_title="",
            legend=chart.find("c:legend", NS) is not None,
            gridlines=False,
            kind=kind,
            options=_options_of(kind, element, listed),
        )
        return None if spec is None else ReadChart(spec, 0, 0, "")
    value_axis = next((axis for axis in value_axes if _val(axis, "axPos") in ("l", "r")), value_axes[-1])
    category_axis = next(
        (
            axis
            for axis in plot
            if isinstance(axis.tag, str) and axis is not value_axis and etree.QName(axis).localname.endswith("Ax")
        ),
        None,
    )
    named_at_ends = kind == "line" and all(_end_named(one) for one in listed)
    spec = spec_of(
        first,
        last,
        rows=rows,
        header_row=header_row,
        title=_title_text(chart.find("c:title", NS)),
        x_title=_title_text(None if category_axis is None else category_axis.find("c:title", NS)),
        y_title=_title_text(value_axis.find("c:title", NS)),
        legend=named_at_ends or chart.find("c:legend", NS) is not None,
        gridlines=value_axis.find("c:majorGridlines", NS) is not None,
        kind=kind,
        options=_options_of(kind, element, listed),
    )
    return None if spec is None else ReadChart(spec, 0, 0, "")


# ------------------------------------------------------------------------------------------------ anchors
def pixels(emu: str | None) -> int:
    """A length in EMU as pixels."""
    try:
        return round(int(emu or 0) / EMU_PER_PIXEL)
    except ValueError:
        return 0


def emu(pixels: float) -> int:
    """A length in pixels as EMU."""
    return round(pixels * EMU_PER_PIXEL)


def pinned_at(pin: Pin, width: float, height: float) -> str:
    """The ``xdr:from`` and ``xdr:ext`` of a ``oneCellAnchor``: its corner ``pin``, ``width`` by ``height`` pixels.
    Every drawing of a sheet is placed this way, a chart and a picture alike (D1477)."""
    return (
        f"<xdr:from><xdr:col>{pin.col}</xdr:col><xdr:colOff>{emu(pin.dx)}</xdr:colOff><xdr:row>{pin.row}</xdr:row>"
        f'<xdr:rowOff>{emu(pin.dy)}</xdr:rowOff></xdr:from><xdr:ext cx="{emu(width)}" cy="{emu(height)}"/>'
    )


def anchor_element(rid: str, number: int, name: str, placed: Placed) -> etree._Element:
    """The ``oneCellAnchor`` of a chart where ``placed`` says, its chart the part ``rid`` points at, called by its
    name (or else ``name``)."""
    xml = (
        f'<xdr:oneCellAnchor xmlns:xdr="{NS["xdr"]}" xmlns:a="{NS["a"]}" xmlns:r="{NS["r"]}" xmlns:c="{NS["c"]}">'
        f"{pinned_at(placed.pin, placed.width, placed.height)}"
        f'<xdr:graphicFrame macro=""><xdr:nvGraphicFramePr><xdr:cNvPr/><xdr:cNvGraphicFramePr/>'
        '</xdr:nvGraphicFramePr><xdr:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/></xdr:xfrm>'
        f'<a:graphic><a:graphicData uri="{NS["c"]}"><c:chart r:id="{rid}"/></a:graphicData></a:graphic>'
        "</xdr:graphicFrame><xdr:clientData/></xdr:oneCellAnchor>"
    )
    anchor = etree.fromstring(xml)
    properties = anchor.find("xdr:graphicFrame/xdr:nvGraphicFramePr/xdr:cNvPr", NS)
    assert properties is not None
    properties.set("id", str(number))
    properties.set("name", xml_safe(placed.obj.body.name or name))
    if placed.obj.body.description:
        properties.set("descr", xml_safe(placed.obj.body.description))
    return anchor


def new_drawing() -> etree._Element:
    """A drawing with nothing in it."""
    return etree.fromstring(f'<xdr:wsDr xmlns:xdr="{NS["xdr"]}" xmlns:a="{NS["a"]}"/>')


@dataclass(kw_only=True)
class FileChart(SharedFileChart):
    """One chart of a sheet's drawing: the part of the drawing, its anchor and the frame in it, and its own part."""

    drawing: str
    anchor: etree._Element
    frame: etree._Element
    part: str


def _cell_of(element: etree._Element | None) -> tuple[int, int, int, int] | None:
    """``(row, col, row offset, column offset)`` of a ``from`` or ``to``, the offsets in pixels."""
    if element is None:
        return None
    try:
        row, col = (int(element.findtext(_q("xdr", tag)) or "") for tag in ("row", "col"))
    except ValueError:
        return None
    return row, col, pixels(element.findtext(_q("xdr", "rowOff"))), pixels(element.findtext(_q("xdr", "colOff")))


def _span(sizes: Mapping[int, float], default: float, first: int, last: int) -> float:
    return sum(sizes.get(place, default) for place in range(first, last))


@dataclass
class Geometry:
    """The sizes the cells of a sheet have in the file, in pixels: what a two-cell anchor reaches over. Not the model's
    (the model has its own default size of a cell); the file's, as Excel and LibreOffice lay it out."""

    widths: dict[int, float]
    heights: dict[int, float]
    width: float = 64.0  # Excel's default column (8.43 characters)
    height: float = 20.0  # and its default row (15 points)


def geometry_of(data: bytes) -> Geometry:
    """The widths and heights of the columns and rows of a worksheet's XML, and its defaults."""
    out = Geometry({}, {})
    main = f"{{{NS['x']}}}"
    for _, element in etree.iterparse(
        BytesIO(data), events=("end",), tag=(main + "sheetFormatPr", main + "col", main + "row"), resolve_entities=False
    ):
        name = etree.QName(element).localname
        try:
            if name == "sheetFormatPr":
                out.width = (
                    float(element.get("defaultColWidth")) * PIXELS_PER_CHARACTER
                    if element.get("defaultColWidth")
                    else 64.0
                )
                out.height = float(element.get("defaultRowHeight") or 15) / POINTS_PER_PIXEL
            elif name == "col":
                size = (
                    0.0
                    if element.get("hidden") in ("1", "true")
                    else float(element.get("width", "0")) * PIXELS_PER_CHARACTER
                )
                first, last = int(element.get("min", "1")), min(int(element.get("max", "1")), MAX_COLS)
                out.widths.update(dict.fromkeys(range(first - 1, last), size))
            elif element.get("ht") or element.get("hidden") in ("1", "true"):
                hidden = element.get("hidden") in ("1", "true")
                out.heights[int(element.get("r", "0")) - 1] = (
                    0.0 if hidden else float(element.get("ht", "0")) / POINTS_PER_PIXEL
                )
        except (TypeError, ValueError):
            pass
        element.clear()
    return out


def _size_of(anchor: etree._Element, geometry: Callable[[], Geometry]) -> tuple[int, int] | None:
    """The size in pixels an anchor gives its frame (``geometry`` has the sizes of the cells of the sheet, for a
    ``twoCellAnchor`` to work out what it reaches over); ``None`` when it is neither anchor."""
    kind = etree.QName(anchor).localname
    start = _cell_of(anchor.find("xdr:from", NS))
    if start is None:
        return None
    if kind == "oneCellAnchor":
        extent = anchor.find("xdr:ext", NS)
        if extent is None:
            return None
        return pixels(extent.get("cx")), pixels(extent.get("cy"))
    end = _cell_of(anchor.find("xdr:to", NS))
    if end is None:
        return None
    extent = anchor.find("xdr:graphicFrame/xdr:xfrm/a:ext", NS)
    if extent is not None and pixels(extent.get("cx")) > 0 and pixels(extent.get("cy")) > 0:
        # LibreOffice states the size it laid the frame out at; Excel leaves it zero and the cells say it
        return pixels(extent.get("cx")), pixels(extent.get("cy"))
    layout = geometry()
    width = _span(layout.widths, layout.width, start[1], end[1]) - start[3] + end[3]
    height = _span(layout.heights, layout.height, start[0], end[0]) - start[2] + end[2]
    return round(width), round(height)


@dataclass(frozen=True)
class DrawnAnchor:
    """An anchor of the drawing of a sheet: the sheet, the drawing's part and the anchor, the cell its corner is in
    and how far into it (pixels), how big it is (``None``: an anchor that does not say) and the sizes of the cells of
    the sheet, read when they are asked for."""

    sheet: WorksheetPart
    drawing: str
    anchor: etree._Element
    row: int
    col: int
    down: int
    across: int
    size: tuple[int, int] | None
    geometry: Callable[[], Geometry]
    #: Its place among the anchors of the file (in a drawing, the later is in front).
    order: int
    #: The parts the drawing reaches, by the id of the relationship.
    targets: Mapping[str, str]

    def corner(self) -> tuple[float, float]:
        """Where its corner is, in pixels from the corner of the sheet."""
        layout = self.geometry()
        x = _span(layout.widths, layout.width, 0, self.col) + self.across
        return x, _span(layout.heights, layout.height, 0, self.row) + self.down


def names_of(properties: etree._Element | None) -> tuple[str, str]:
    """What a drawing's ``cNvPr`` says: its name, and what it says to someone who cannot see it (its description,
    else its title)."""
    if properties is None:
        return "", ""
    said = properties.get("descr") or properties.get("title") or ""
    return (properties.get("name") or "").strip(), said.strip()


def drawn_anchors(package: Package, roots: dict[str, etree._Element]) -> Iterator[DrawnAnchor]:
    """Every anchor of the drawings of the sheets of a file, sheet by sheet, in the order of the file. A
    ``twoCellAnchor`` is as big as the cells it reaches, by the widths and heights the file gives them. The drawings
    are parsed into ``roots`` (by their part) unless they are there already."""
    order = 0
    for sheet in package.sheets:
        geometry = cache(lambda sheet=sheet: geometry_of(package.parts[sheet.part]))
        for part in related(package.parts, sheet.part, "drawing"):
            if part not in package.parts:
                continue
            root = roots.get(part)
            if root is None:
                root = roots[part] = parse_xml(package.parts[part])
            targets = {rid: target for rid, _, target in relationships(package.parts, part)}
            for anchor in root:
                if not isinstance(anchor.tag, str) or etree.QName(anchor).localname not in _ANCHORS:
                    continue
                start = _cell_of(anchor.find("xdr:from", NS))
                if start is None:
                    continue
                row, col, down, across = start
                order += 1
                size = _size_of(anchor, geometry)
                yield DrawnAnchor(sheet, part, anchor, row, col, down, across, size, geometry, order, targets)


def file_charts(
    package: Package, drawings: Mapping[str, etree._Element] | None = None
) -> tuple[list[FileChart], dict[str, etree._Element]]:
    """Every chart of the sheets of a file, with the ones the model holds numbered in the order of the file: the
    ``n``-th is the object ``o{n}`` showing the definition ``c{n}``. The drawings are returned, parsed, for a patch to
    change; ``drawings`` can hand over ones that were parsed already."""
    sheet_ids = {sheet.name.casefold(): sheet.sheet_id for sheet in package.sheets}
    roots: dict[str, etree._Element] = dict(drawings or {})
    found: list[FileChart] = []
    held = 0
    counted: Counter[SheetId] = Counter()
    from .xlsx_chartex import CX, MC, read_chartex  # noqa: PLC0415 (it builds on this module)

    for drawn in drawn_anchors(package, roots):
        frame = drawn.anchor.find("xdr:graphicFrame", NS)
        if frame is None:  # (one of Excel's newer charts, beside what a program that cannot draw it shows, D1941)
            frame = drawn.anchor.find("mc:AlternateContent/mc:Choice/xdr:graphicFrame", {**NS, "mc": MC})
        reference = None if frame is None else frame.find(".//c:chart", NS)
        newer = None if frame is None or reference is not None else frame.find(f".//{{{CX}}}chart")
        reference = reference if reference is not None else newer
        target = None if reference is None else drawn.targets.get(reference.get(_q("r", "id"), ""))
        if frame is None or target is None:
            continue
        sheet = drawn.sheet.sheet_id
        name, description = names_of(frame.find("xdr:nvGraphicFramePr/xdr:cNvPr", NS))
        chart = FileChart(
            sheet=sheet,
            row=drawn.row,
            col=drawn.col,
            corner=drawn.corner,
            order=drawn.order,
            name=name,
            drawing=drawn.drawing,
            anchor=drawn.anchor,
            frame=frame,
            part=target,
            turn=turning_angle(frame.find("xdr:xfrm", NS)),
        )
        data = package.parts.get(target)
        reader = read_chart if newer is None else read_chartex
        read = None if data is None else reader(data, sheet_ids)
        if (
            read is not None
            and drawn.size is not None
            and min(drawn.size) >= MIN_OBJECT_SIZE
            and len(description) <= MAX_ALT_CHARS
            and counted[sheet] < MAX_OBJECTS_PER_SHEET
        ):
            held += 1
            counted[sheet] += 1
            chart.held, (chart.width, chart.height), chart.description = read, drawn.size, description
            chart.object_id, chart.spec_id = f"o{held}", f"c{held}"
        found.append(chart)
    return found, roots
