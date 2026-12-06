"""Excel's newer charts in xlsx (E6.33 #607, D1941): a histogram and a box chart.

Excel 2016 added them in a chart part of their own (``xl/charts/chartEx1.xml``, the ``cx`` names), which older programs
and LibreOffice cannot draw. The drawing holds such a chart as *alternate content*: the chart for a program that knows
it, a fallback for one that does not, the picture of the chart the window drew (D1942) or else Excel's own sentence.

A histogram is written with the bin width claudia drew with, also an automatic one, so that Excel draws the same bins
(Q11); bins hold their lower edge (``intervalClosed="l"``). A box is written with Excel's inclusive quartiles (D1944).
Reading back gives the same kind with the same columns; a width that is what claudia works out for those values comes
back as automatic.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from html import escape

from lxml import etree

from claudia_computes import CellRef, ChartError, ChartSource, ChartSpec, RangeRef, SheetId, Subplot, WorkbookModel
from claudia_computes.chart_kinds import CATALOGUE, SPLIT, OptionValue
from claudia_computes.chart_kinds.histogram import bins, nice_width

from ._placed import Placed
from .chart_plan import ReadChart
from .xlsx_charts import NS, address, pinned_at, read_address

CX = "http://schemas.microsoft.com/office/drawing/2014/chartex"
#: The name a program that draws histograms and box charts says it knows (``Requires="cx1"``).
CX1 = "http://schemas.microsoft.com/office/drawing/2015/9/8/chartex"
MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"
CHARTEX_TYPE = "application/vnd.ms-office.chartex+xml"
CHARTEX_REL = "http://schemas.microsoft.com/office/2014/relationships/chartEx"
#: The kinds that are Excel's newer charts in xlsx.
KINDS = ("histogram", "box")
_LAYOUTS = {"histogram": "clusteredColumn", "box": "boxWhisker"}
#: What a program that cannot draw the chart shows in its place when no picture of it was sent.
#: Exception to coding-standards §11 (no literal user-visible strings): an export carries no language, so this is
#: Excel's own English wording, as Excel writes it. It goes when an export knows the language of the person who asked
#: for it; until then the window's picture usually stands in its place and the sentence is not seen.
NOT_AVAILABLE = (
    "This chart isn't available in your version of Excel. Editing this shape or saving this workbook into a different "
    "file format will permanently break the chart."
)
_NSX = {**NS, "cx": CX, "mc": MC}


def _colour(colour: str) -> str:
    return f'<a:srgbClr val="{colour.lstrip("#").upper()}"/>'


def _level(values: Sequence[str]) -> str:
    points = "".join(f'<cx:pt idx="{index}">{escape(value)}</cx:pt>' for index, value in enumerate(values))
    return f'<cx:lvl ptCount="{len(values)}">{points}</cx:lvl>'


def _title(text: str) -> str:
    return f"<cx:title><cx:tx><cx:txData><cx:v>{escape(text)}</cx:v></cx:txData></cx:tx></cx:title>" if text else ""


def chartex_xml(model: WorkbookModel, spec: ChartSpec) -> bytes | None:
    """The ``chartEx1.xml`` of a histogram or a box chart, or ``None`` for another kind, or one that reads nothing or is
    split (a file has no such chart, ``cells``)."""
    subplot = spec.subplot
    if subplot.kind not in KINDS or SPLIT in subplot.channels:
        return None
    drawing = model.chart_drawing(spec.id)
    columns, bound = drawing.columns, drawing.bound
    if columns is None or bound.blocked or not bound.series:
        return None
    sheet = model.sheets[columns.sheet].name
    groups = bound.channels.get("group", ())
    width = bins(bound, drawing.options).width if subplot.kind == "histogram" else None
    data, series = "", ""
    for number, (one, look) in enumerate(zip(bound.series, bound.looks, strict=True)):
        dims = ""
        if groups:
            group = groups[0]
            texts = [group.text_at(index) or "" for index in range(len(group.values))]
            where = address(sheet, columns.cells_of(group))
            dims += f'<cx:strDim type="cat"><cx:f>{where}</cx:f>{_level(texts)}</cx:strDim>'
        numbers = ["" if value is None else repr(value) for value in one.values]
        cells = address(sheet, columns.cells_of(one.column))
        dims += f'<cx:numDim type="val"><cx:f>{cells}</cx:f>{_level(numbers)}</cx:numDim>'
        data += f'<cx:data id="{number}">{dims}</cx:data>'
        header = columns.header_of(one.column)
        name = ""
        if header is not None:
            said = f"<cx:f>{address(sheet, (header, header))}</cx:f><cx:v>{escape(one.name)}</cx:v>"
            name = f"<cx:tx><cx:txData>{said}</cx:txData></cx:tx>"
        if subplot.kind == "histogram":
            layout = f'<cx:binning intervalClosed="l"><cx:binSize val="{width!r}"/></cx:binning>'
        else:
            layout = (
                '<cx:visibility meanLine="0" meanMarker="0" nonoutliers="0" outliers="1"/>'
                '<cx:statistics quartileMethod="inclusive"/>'
            )
        fill = f"<cx:spPr><a:solidFill>{_colour(look.colour)}</a:solidFill></cx:spPr>"
        series += (
            f'<cx:series layoutId="{_LAYOUTS[subplot.kind]}" uniqueId="{{00000000-0000-4000-8000-{number:012d}}}">'
            f'{name}{fill}<cx:dataId val="{number}"/><cx:layoutPr>{layout}</cx:layoutPr></cx:series>'
        )
    titles = {
        axis: bound.axis_titles.get(axis, "") if typed is None else typed for axis, typed in subplot.axis_titles.items()
    }
    grid = "<cx:majorGridlines/>" if drawing.options.get("gridlines") else ""
    gap = ' gapWidth="0"' if subplot.kind == "histogram" else ""
    axes = (
        f'<cx:axis id="0"><cx:catScaling{gap}/>{_title(titles.get("x", ""))}<cx:tickLabels/></cx:axis>'
        f'<cx:axis id="1"><cx:valScaling/>{_title(titles.get("y", ""))}{grid}<cx:tickLabels/></cx:axis>'
    )
    legend = '<cx:legend pos="r" align="ctr" overlay="0"/>' if spec.legend else ""
    body = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<cx:chartSpace xmlns:a="{NS["a"]}" xmlns:r="{NS["r"]}" xmlns:cx="{CX}">'
        f"<cx:chartData>{data}</cx:chartData><cx:chart>{_title(spec.title)}"
        f"<cx:plotArea><cx:plotAreaRegion>{series}</cx:plotAreaRegion>{axes}</cx:plotArea>{legend}"
        "</cx:chart></cx:chartSpace>"
    )
    return body.encode()


def chartex_anchor(rid: str, number: int, name: str, placed: Placed, picture_rid: str | None) -> etree._Element:
    """The anchor of one of Excel's newer charts: the chart for a program that draws it, and for one that cannot the
    picture ``picture_rid`` points at, or Excel's sentence when there is none (D1941)."""
    named = escape(placed.obj.body.name or name, quote=True)
    said = escape(placed.obj.body.description, quote=True)
    described = f' descr="{said}"' if said else ""
    frame = (
        f'<xdr:graphicFrame macro=""><xdr:nvGraphicFramePr><xdr:cNvPr id="{number}" name="{named}"{described}/>'
        '<xdr:cNvGraphicFramePr/></xdr:nvGraphicFramePr><xdr:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/></xdr:xfrm>'
        f'<a:graphic><a:graphicData uri="{CX}"><cx:chart xmlns:cx="{CX}" r:id="{rid}"/></a:graphicData></a:graphic>'
        "</xdr:graphicFrame>"
    )
    box = (
        '<xdr:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></xdr:spPr>'
    )
    if picture_rid is not None:
        fallback = (
            f'<xdr:pic><xdr:nvPicPr><xdr:cNvPr id="{number}" name="{named}"{described}/><xdr:cNvPicPr/></xdr:nvPicPr>'
            f'<xdr:blipFill><a:blip r:embed="{picture_rid}"/><a:stretch><a:fillRect/></a:stretch></xdr:blipFill>'
            f"{box}</xdr:pic>"
        )
    else:
        fallback = (
            f'<xdr:sp macro="" textlink=""><xdr:nvSpPr><xdr:cNvPr id="{number}" name="{named}"/><xdr:cNvSpPr/>'
            f"</xdr:nvSpPr>{box}<xdr:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:t>{escape(NOT_AVAILABLE)}</a:t>"
            "</a:r></a:p></xdr:txBody></xdr:sp>"
        )
    xml = (
        f'<xdr:oneCellAnchor xmlns:xdr="{NS["xdr"]}" xmlns:a="{NS["a"]}" xmlns:r="{NS["r"]}" xmlns:mc="{MC}">'
        f"{pinned_at(placed.pin, placed.width, placed.height)}"
        f'<mc:AlternateContent><mc:Choice xmlns:cx1="{CX1}" Requires="cx1">{frame}</mc:Choice>'
        f"<mc:Fallback>{fallback}</mc:Fallback></mc:AlternateContent><xdr:clientData/></xdr:oneCellAnchor>"
    )
    return etree.fromstring(xml)


# ------------------------------------------------------------------------------------------------ reading
@dataclass(frozen=True)
class _Series:
    values: tuple[SheetId, tuple[tuple[int, int], tuple[int, int]]]
    numbers: tuple[float, ...]
    group: tuple[SheetId, tuple[tuple[int, int], tuple[int, int]]] | None
    header: tuple[SheetId, tuple[tuple[int, int], tuple[int, int]]] | None
    width: float | None


def _text(element: etree._Element | None) -> str:
    return "" if element is None else "".join(str(text) for text in element.itertext())


def read_chartex(content: bytes, sheet_ids: Mapping[str, SheetId]) -> ReadChart | None:
    """A histogram or a box chart of Excel's as the model holds it, or ``None`` when it is another of Excel's newer
    charts, or one the model does not draw that way (its columns on several sheets, or not one column each)."""
    try:
        root = etree.fromstring(content, etree.XMLParser(resolve_entities=False, no_network=True))
    except etree.XMLSyntaxError:
        return None
    chart = root.find("cx:chart", _NSX)
    listed = [] if chart is None else chart.findall("cx:plotArea/cx:plotAreaRegion/cx:series", _NSX)
    kinds = {next((k for k, layout in _LAYOUTS.items() if layout == one.get("layoutId")), None) for one in listed}
    if chart is None or not listed or len(kinds) != 1 or None in kinds:
        return None
    kind = str(next(iter(kinds)))
    data = {one.get("id"): one for one in root.iterfind("cx:chartData/cx:data", _NSX)}
    found: list[_Series] = []
    for one in listed:
        if kind == "histogram" and one.find("cx:layoutPr/cx:binning", _NSX) is None:
            return None  # (a Pareto chart: a histogram with its line)
        pointer = one.find("cx:dataId", _NSX)
        dimension = None if pointer is None else data.get(pointer.get("val"))
        values = None if dimension is None else read_address(_text(dimension.find("cx:numDim/cx:f", _NSX)), sheet_ids)
        if values is None or values[1][0][1] != values[1][1][1]:
            return None
        group = None
        if dimension is not None and dimension.find("cx:strDim/cx:f", _NSX) is not None:
            group = read_address(_text(dimension.find("cx:strDim/cx:f", _NSX)), sheet_ids)
            if group is None:
                return None
        header = read_address(_text(one.find("cx:tx/cx:txData/cx:f", _NSX)), sheet_ids)
        size = one.find("cx:layoutPr/cx:binning/cx:binSize", _NSX)
        numbers = []
        for point in [] if dimension is None else dimension.iterfind("cx:numDim/cx:lvl/cx:pt", _NSX):
            try:
                numbers.append(float(point.text or ""))
            except ValueError:
                continue
        width = None if size is None else float(size.get("val", "0") or 0) or None
        found.append(_Series(values, tuple(numbers), group, header, width))
    return _spec(kind, found, chart)


def _spec(kind: str, found: Sequence[_Series], chart: etree._Element) -> ReadChart | None:
    """The definition of what a histogram or a box chart names: the columns from the first to the last it reads, its
    rows from a header above them (if every series names one there) to their last."""
    areas = [one.values for one in found] + [one.group for one in found if one.group is not None]
    sheets = {sheet for sheet, _ in areas}
    rows = {(area[0][0], area[1][0]) for _, area in areas}
    if len(sheets) != 1 or len(rows) != 1:
        return None
    (sheet,) = sheets
    ((top, bottom),) = rows
    headed = (
        all(one.header is not None and one.header[1][0] == (top - 1, one.values[1][0][1]) for one in found) and top > 0
    )
    first_col = min(area[0][1] for _, area in areas)
    last_col = max(area[1][1] for _, area in areas)
    source = ChartSource(
        RangeRef(CellRef(top - headed, first_col, sheet), CellRef(bottom, last_col, sheet)), header_row=headed
    )
    group = found[0].group
    places = tuple(one.values[1][0][1] - first_col for one in found)
    channels: dict[str, tuple[int, ...]] = {}
    if group is not None or places != tuple(range(last_col - first_col + 1)):  # (every column in order: automatic)
        channels["value"] = places
    if group is not None:
        channels["group"] = (group[1][0][1] - first_col,)
    options: dict[str, OptionValue] = {}
    if kind == "histogram":
        width = found[0].width
        numbers = [value for one in found for value in one.numbers]
        automatic = width is not None and numbers and width == nice_width(max(numbers) - min(numbers), len(numbers))
        options["bin_width"] = None if automatic else width
    axes = chart.findall("cx:plotArea/cx:axis", _NSX)
    titles = {
        axis.id: _text(found_axis.find("cx:title", _NSX))
        for axis, found_axis in zip(CATALOGUE[kind].axes, axes, strict=False)
    }
    value_axis = axes[1] if len(axes) > 1 else None
    options["gridlines"] = value_axis is not None and value_axis.find("cx:majorGridlines", _NSX) is not None
    try:
        subplot = Subplot(source, kind, options, titles, channels)
        spec = ChartSpec(
            "c0", (subplot,), _text(chart.find("cx:title", _NSX)), chart.find("cx:legend", _NSX) is not None
        )
        ChartSpec.from_data(spec.to_data())
    except ChartError:
        return None
    return ReadChart(spec, 0, 0, "")
