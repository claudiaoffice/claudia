"""What a chart of the model is, as the cells a file's chart names (D462, D463).

A bar chart of the model is one range with a header row and column the way
:meth:`~claudia_computes.WorkbookModel.chart_figure` reads it: one series per column (or row) of the range, named by its
header, over categories from its first column (row). Every file format says the same thing in its own words (an ods
chart part, an xlsx ``c:chart``), so what they share is here: :func:`plan_of`, the cells the model reads for a range;
:func:`plan_from`, the other way round (the range, if the cells a chart names are exactly what the model would read of
it); :func:`spec_of`, the definition the model holds of such a chart; and :func:`chart_losses`, what no file keeps of
the charts of a workbook.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import NamedTuple

from claudia_computes import CellRef, ChartError, ChartSource, ChartSpec, RangeRef, SheetId, Subplot, WorkbookModel
from claudia_computes.chart_kinds import CATALOGUE, SPLIT, Bound, OptionValue
from claudia_computes.limits import MAX_COLS, MAX_ROWS


class Series(NamedTuple):
    """One series as the model reads a range: the cells of its values and the cell of its name (``None``: it has
    none). A cell is ``(row, col)``; a run of cells is its first and last."""

    values: tuple[tuple[int, int], tuple[int, int]]
    label: tuple[int, int] | None


class Plan(NamedTuple):
    """What :meth:`~claudia_computes.WorkbookModel.chart_figure` makes of a range, as the cells it reads."""

    categories: tuple[tuple[int, int], tuple[int, int]] | None
    series: tuple[Series, ...]
    first_row_is_header: bool
    first_column_is_header: bool


def plan_of(first: CellRef, last: CellRef, *, series_in: str, header_row: bool) -> Plan:
    """The series and the categories ``chart_figure`` draws of the range ``first``..``last``: the first column (row)
    names the categories as soon as there is more than one column (row to read them in), and the first row (column)
    the series if the definition says it has a header."""
    has_row = header_row and last.row > first.row
    has_col = last.col > first.col
    row0, col0 = first.row + has_row, first.col + has_col
    if series_in == "columns":
        categories = ((row0, first.col), (last.row, first.col)) if has_col else None
        series = tuple(
            Series(((row0, col), (last.row, col)), (first.row, col) if has_row else None)
            for col in range(col0, last.col + 1)
        )
    else:
        categories = ((first.row, col0), (first.row, last.col)) if has_row else None
        series = tuple(
            Series(((row, col0), (row, last.col)), (row, first.col) if has_col else None)
            for row in range(row0, last.row + 1)
        )
    return Plan(categories, series, has_row, has_col)


Area = tuple[tuple[int, int], tuple[int, int]]


class DrawnChart(NamedTuple):
    """A chart as a file is given it: its figure, the sheet and the cells it names, the words of its axis titles, and
    the range the cells are when they are together (``None``: each series names its own cells); its kind, what each of
    its options is (an automatic one by its rule), what the binder filled (the names, categories and values every
    format writes alike, one data path with the figure) and the number format of the dates along X (``None``: they
    are not dates)."""

    figure: dict
    sheet: SheetId
    plan: Plan
    titles: dict[str, str]
    whole: Area | None
    kind: str = "bar"
    options: Mapping[str, OptionValue] = {}
    bound: Bound = Bound()
    date_code: str | None = None


def drawn_chart(model: WorkbookModel, spec: ChartSpec) -> DrawnChart | None:
    """A chart of the model as a file can hold it, or ``None`` when it reads nothing or a file has no such chart
    (:func:`chart_losses`): one that is split, or whose channels were chosen so that its cells do not lie together
    (D1877). The automatic channels may leave a column out between others."""
    drawing = model.chart_drawing(spec.id)
    columns, bound, subplot = drawing.columns, drawing.bound, spec.subplot
    if columns is None or bound.blocked or SPLIT in subplot.channels:
        return None
    leading = [bound.channels[channel.id] for channel in CATALOGUE[subplot.kind].channels if channel.leads]
    categories = next((columns.cells_of(column) for found in leading for column in found), None)
    series = [(columns.cells_of(one.column), _cell(columns.header_of(one.column))) for one in bound.series]
    together = plan_from(columns.sheet, categories, series, columns.rows)
    if together is None and subplot.channels:
        return None
    named = tuple(Series(values, None if label is None else label[0]) for values, label in series)
    has_row, has_col = (categories is not None, columns.header_line is not None)
    if not columns.rows:
        has_row, has_col = has_col, has_row
    whole = None
    if together is not None:
        whole = ((together[0].row, together[0].col), (together[1].row, together[1].col))
    titles = {axis: bound.axis_titles[axis] if typed is None else typed for axis, typed in subplot.axis_titles.items()}
    code = _date_code(model, columns.sheet, categories) if bound.dated and categories is not None else None
    plan = Plan(categories, named, has_row, has_col)
    return DrawnChart(drawing.figure, columns.sheet, plan, titles, whole, subplot.kind, drawing.options, bound, code)


def _date_code(model: WorkbookModel, sheet: SheetId, cells: Area) -> str | None:
    """The number format the dates of a column are shown in, the first one that has one: what a file writes the dates
    along an axis in."""
    (row0, col0), (row1, col1) = cells
    styles = model.sheets[sheet].cell_styles
    for row in range(row0, row1 + 1):
        for col in range(col0, col1 + 1):
            format_id = model.styles.number_format(styles.style_at(row, col, "words")[0])
            if format_id is not None and format_id in model.number_formats:
                return model.number_formats.get(format_id).code
    return None


def _cell(cell: tuple[int, int] | None) -> Area | None:
    return None if cell is None else (cell, cell)


def plan_from(
    sheet: SheetId, categories: Area | None, series: list[tuple[Area, Area | None]], rows: bool
) -> tuple[CellRef, CellRef, bool, Plan] | None:
    """The range the cells a chart names make, the way the model reads it, and what the model would draw of that
    range, when that is exactly the series and the categories the chart names; else ``None``."""
    areas = [area for values, label in series for area in (values, label) if area is not None]
    if categories is not None:
        areas.append(categories)
    first = CellRef(min(a[0][0] for a in areas), min(a[0][1] for a in areas), sheet)
    last = CellRef(max(a[1][0] for a in areas), max(a[1][1] for a in areas), sheet)
    if not (last.row < MAX_ROWS and last.col < MAX_COLS):
        return None
    want = tuple(Series(values, None if label is None else label[0]) for values, label in series)
    for header_row in (True, False):
        plan = plan_of(first, last, series_in="rows" if rows else "columns", header_row=header_row)
        if plan.categories == categories and plan.series == want and header_row == plan.first_row_is_header:
            return first, last, header_row, plan
    return None


def spec_of(  # noqa: PLR0913 (a chart's definition: its cells, its direction and everything it says)
    first: CellRef,
    last: CellRef,
    *,
    rows: bool,
    header_row: bool,
    title: str,
    x_title: str,
    y_title: str,
    legend: bool,
    gridlines: bool,
    kind: str = "bar",
    options: Mapping[str, OptionValue] | None = None,
) -> ChartSpec | None:
    """The definition the model holds of a chart of ``kind`` over ``first``..``last`` with ``options`` beside the
    gridlines, or ``None`` when the titles are more than a title of the model may be (the model checks what a file says
    before it takes it)."""
    entry = CATALOGUE[kind]
    grid = {"gridlines": gridlines} if any(option.id == "gridlines" for option in entry.options) else {}
    titles = {axis: title for axis, title in (("x", x_title), ("y", y_title)) if any(a.id == axis for a in entry.axes)}
    try:
        spec = ChartSpec(
            "c0",
            (
                Subplot(
                    ChartSource(RangeRef(first, last), series_in="rows" if rows else "columns", header_row=header_row),
                    kind,
                    {**grid, **(options or {})},
                    titles,
                ),
            ),
            title,
            legend,
        )
        ChartSpec.from_data(spec.to_data())
    except ChartError:
        return None
    return spec


@dataclass(frozen=True)
class ReadChart:
    """A chart of a file that the model can hold: its definition (``id`` is left for the caller to give), its size
    in pixels and what it says to someone who cannot see it."""

    spec: ChartSpec
    width: int
    height: int
    description: str


def with_id(spec: ChartSpec, spec_id: str) -> ChartSpec:
    """``spec`` called ``spec_id``."""
    return replace(spec, id=spec_id)


def chart_losses(model: WorkbookModel, format_: str, pictures: Mapping[str, bytes] | None = None) -> list[str]:
    """What a file of ``format_`` (``xlsx``, ``ods``) cannot keep of the charts of ``model``, one detail for each:
    ``source`` (a chart that follows a name has the cells the name is now), ``rotation`` (a chart in a file stands
    upright), ``titles`` (axis titles no longer follow the headers), ``empty`` (a chart that reads nothing is not
    written), ``cells`` (nor is one that is split or whose cells do not lie together), ``picture`` (a kind the format
    has no chart of is the picture the window drew of it, D1942, and ``unseen`` when no window drew one, which leaves
    it out; ``pictures`` are those drawn, by the object's id), ``bins`` (a histogram in ods holds its own numbers,
    D1941) and ``shown-as``
    (Excel's histogram counts: one shown as percent or density is written as counts) and ``newer`` (Excel's own
    histogram and box chart, which LibreOffice draws as lines)."""
    lost: list[str] = []
    shown = [obj.body.chart for obj in model.objects.values() if obj.body.chart is not None]
    objects = {obj.body.chart: obj.id for obj in model.objects.values() if obj.body.chart is not None}
    lost.extend("rotation" for obj in model.objects.values() if obj.body.chart is not None and obj.body.rotation)
    for spec_id in shown:
        spec = model.charts.get(spec_id)
        if not isinstance(spec, ChartSpec) or model.chart_drawing(spec_id).bound.categories == ():
            lost.append("empty")
            continue
        kind = spec.subplot.kind
        form = CATALOGUE[kind].files[format_]
        if form == "picture":
            lost.append("picture" if objects[spec_id] in (pictures or {}) else "unseen")
            continue
        if form == "bins" or (format_ == "xlsx" and kind in NEWER_CHARTS):  # (no cells of a range: D1941)
            if SPLIT in spec.subplot.channels:
                lost.append("cells")
                continue
            lost.extend(["bins"] if form == "bins" else [])
            lost.extend(["newer"] if form == "native" else [])  # (LibreOffice draws them as lines: D1941)
            lost.extend(["shown-as"] if kind == "histogram" and spec.subplot.options["show_as"] != "count" else [])
            lost.extend(["source"] if spec.subplot.source.named else [])
            continue
        drawn = drawn_chart(model, spec)
        if drawn is None:
            lost.append("cells")
            continue
        lost.extend(["source"] if spec.subplot.source.named else [])
        automatic = [axis for axis, typed in spec.subplot.axis_titles.items() if typed is None and drawn.titles[axis]]
        lost.extend(["titles"] if automatic else [])
    return lost


#: The kinds that are Excel's newer charts in xlsx, which name their cells column by column (D1941).
NEWER_CHARTS = ("histogram", "box")


def number_text(value: float) -> str:
    return repr(int(value)) if float(value).is_integer() else repr(float(value))


def end_names_back(labelled: bool, series: int) -> bool | None:
    """What a file's labels at the ends of lines say of the option (D1925): automatic where that is what they show (on
    from two series), else on or off."""
    automatic = series > 1
    return None if labelled == automatic else labelled
