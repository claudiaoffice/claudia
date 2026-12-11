"""Pivot tables (E6.30).

A *pivot table* (E6.30, D620, D626) is a definition kept by name, shown by a ``PIVOT("name")`` formula in the cell
where it starts, as ``{name, definition, labels, anchor, region, a1, placed, error, header_rows, header_roles,
total_row, total_column}``: ``definition`` is :meth:`claudia_computes.PivotDefinition.to_data`, ``labels`` the words
it was made with, ``anchor`` the cell it starts in and ``region`` the cells it fills now (``{sheet, row0, col0, row1,
col1}``, ``null`` when it fills none); ``placed`` is false when its cell was overwritten. Its cells are ordinary
spilled cells; ``header_roles`` tells a client what each cell of the header rows is for (``corner``, ``field``,
``header``) and the rest follows from ``total_row`` and ``total_column``: the first column is ``label`` (``total`` on
the total row), the others ``value`` (``total`` on the total row and in the total column)."""

from __future__ import annotations

from claudia_computes import (
    PivotDefinition,
    PivotError,
    PivotLabels,
    SheetId,
    WorkbookModel,
    create_pivot,
    delete_pivot,
    pivot_to_sql,
    update_pivot,
)
from claudia_computes.model import (
    MAX_COLS,
    MAX_ROWS,
)
from claudia_computes.names import PURPOSES, key_of  # noqa: F401
from claudia_computes.refs import CellRef, RangeRef
from claudia_computes.values import ErrorValue

from ...i18n import message_of, msg
from ...protocol import Effect, MethodTable, RequestError
from ...wire import current_revision, done
from .cells import MAX_SHEET_NAME, fresh_sheet_id
from .workbook import index_in, workbook_of


# ---------------------------------------------------------------------------------------------- pivot tables
def _pivot_data(workbook: WorkbookModel, entry) -> dict:
    """One pivot as a client is sent it (see the module documentation)."""
    named = workbook.names.get(key_of(None, entry.name))
    anchor = None if named is None or named.anchor is None else named.anchor
    region = None if named is None else workbook.region_of(named)
    result = workbook.pivots.result(entry.name)
    error = None
    if anchor is not None:
        shown = workbook.value(*anchor)
        if isinstance(shown, ErrorValue):
            error = {"code": shown.code, "detail": shown.detail}
    a1 = None
    if region is not None:
        sheet_id, r0, c0, r1, c1 = region
        a1 = RangeRef(CellRef(r0, c0, sheet_id), CellRef(r1, c1, sheet_id)).to_a1(workbook.sheet_name_of)
    placed = False
    if anchor is not None and anchor[0] in workbook.sheets:
        content = workbook.sheet(anchor[0]).cells.get((anchor[1], anchor[2]))
        placed = content is not None and content.get("t") == "formula" and "PIVOT(" in str(content.get("v", "")).upper()
    return {
        "name": entry.name,
        "definition": entry.definition.to_data(),
        "labels": entry.labels.to_data(),
        "anchor": None if anchor is None else {"sheet": anchor[0], "row": anchor[1], "col": anchor[2]},
        "region": None
        if region is None or result is None
        else {"sheet": region[0], "row0": region[1], "col0": region[2], "row1": region[3], "col1": region[4]},
        "a1": a1 if result is not None else None,
        "placed": placed,
        "error": error,
        "header_rows": 0 if result is None else result.header_rows,
        "header_roles": []
        if result is None
        else [[role.value for role in row] for row in result.roles[: result.header_rows]],
        "total_row": False if result is None else result.total_row,
        "total_column": False if result is None else result.total_column,
    }


def _pivot_definition(data, what: str) -> PivotDefinition:
    try:
        return PivotDefinition.from_data(data)
    except PivotError as problem:
        raise RequestError("bad_request", msg("{what}: {problem}", what=what, problem=message_of(problem))) from None


def _pivot_labels(data, what: str) -> PivotLabels | None:
    if data is None:
        return None
    try:
        return PivotLabels.from_data(data)
    except PivotError as problem:
        raise RequestError("bad_request", msg("{what}: {problem}", what=what, problem=message_of(problem))) from None


def _refused(problem: ValueError):
    return RequestError("command_error", msg("{problem}", problem=message_of(problem)))


def add_pivot_methods(table: MethodTable) -> None:
    """Register the methods of pivot tables on computes' method table."""

    @table.method("pivots", effect=Effect.READ)
    def _pivots(ctx):
        """Every pivot table of the workbook, by name, as `{revision, pivots: [{name, definition, labels, anchor,
        region, a1, placed, error, header_rows, header_roles, total_row, total_column}]}` (see the module
        documentation). `error` is `{code, detail}` when the pivot's cell shows an error (`#SQL!` for a field or a
        source that is not there). Ask again after a `pivots` push event and after a `cells` event on a pivot's sheet:
        its region grows and shrinks with its source."""
        workbook = workbook_of(ctx)
        return {
            "revision": current_revision(ctx),
            "pivots": [_pivot_data(workbook, entry) for entry in workbook.pivots.sorted()],
        }

    @table.method(
        "define_pivot",
        "name:str definition:dict labels:dict? sheet:str? row:int=0 col:int=0 new_sheet:str? base:revision?",
        write=True,
        effect=Effect.COMMAND,
    )
    def _define_pivot(ctx, *, name, definition, labels, sheet, row, col, new_sheet, base):
        """Make a pivot table called `name` (a name of the workbook: a word that is not a cell address) from
        `definition` (`{format: 1, source, rows, columns, values: [{field, aggregation, name}], filters, total_row,
        total_column}`; `source` is the name of a table, range or query result, the fields are its columns). It starts
        in the cell (`row`, `col`) of `sheet`, or of a sheet it makes called `new_sheet` (give one of the two); `labels`
        are the words it writes into its cells (`{total, blank, row_header, sum_of, count_of, average_of, min_of,
        max_of}`, `{field}` standing for the field's name) in the person's language, English where not given. One change
        in the history. Returns `{revision, sheet}`."""
        workbook = workbook_of(ctx)
        if (sheet is None) == (new_sheet is None):
            raise RequestError("bad_request", msg("define_pivot: give the sheet it starts on or new_sheet, not both"))
        row, col = index_in(row, MAX_ROWS, "row"), index_in(col, MAX_COLS, "col")
        parsed, words = _pivot_definition(definition, "define_pivot"), _pivot_labels(labels, "define_pivot")
        if new_sheet is None:
            target = sheet
        else:
            new_sheet = new_sheet.strip()
            if not new_sheet or len(new_sheet) > MAX_SHEET_NAME:
                raise RequestError(
                    "bad_request",
                    msg(
                        "define_pivot: the name of the new sheet must have 1 to {limit} characters",
                        limit=MAX_SHEET_NAME,
                    ),
                )
            target = fresh_sheet_id(workbook)
        try:
            command = create_pivot(workbook, name, (SheetId(target), row, col), parsed, words, new_sheet)
        except ValueError as problem:
            raise _refused(problem) from None
        return done(ctx, command, base, sheet=target)

    @table.method(
        "update_pivot", "name:str definition:dict labels:dict? base:revision?", write=True, effect=Effect.COMMAND
    )
    def _update_pivot(ctx, *, name, definition, labels, base):
        """Change what the pivot table `name` is made from (`definition` as in `define_pivot`); its cells follow.
        `labels` gives new words (`{}` the English ones); without it the words stay. One change in the history."""
        workbook = workbook_of(ctx)
        parsed, words = _pivot_definition(definition, "update_pivot"), _pivot_labels(labels, "update_pivot")
        try:
            command = update_pivot(workbook, name, parsed, words)
        except ValueError as problem:
            raise _refused(problem) from None
        return done(ctx, command, base)

    @table.method("delete_pivot", "name:str base:revision?", write=True, effect=Effect.COMMAND)
    def _delete_pivot(ctx, *, name, base):
        """Delete the pivot table `name`: its cells are empty, its name and definition gone. One change in the
        history."""
        try:
            command = delete_pivot(workbook_of(ctx), name)
        except ValueError as problem:
            raise _refused(problem) from None
        return done(ctx, command, base)


def add_pivot_sql_methods(table: MethodTable) -> None:
    """Register what turns a pivot table into its query on computes' method table: ``pivot_sql`` and
    ``pivot_to_sql``."""

    @table.method("pivot_sql", "name:str", effect=Effect.READ)
    def _pivot_sql(ctx, *, name):
        """The SQL query the pivot table `name` is, as `{sql}`: what it asks of its source, read only. Run as a `SQL()`
        formula it gives the same numbers (one header row). `command_error` for a pivot that gave nothing."""
        workbook = workbook_of(ctx)
        entry = workbook.pivots.get(name)
        if entry is None:
            raise RequestError("command_error", msg("there is no pivot table called {name!r}", name=name))
        result = workbook.pivots.result(entry.name)
        if result is None or not result.sql:
            raise RequestError(
                "command_error", msg("the pivot table {name} gave nothing: there is no SQL to show", name=entry.name)
            )
        return {"sql": result.sql}

    @table.method("pivot_to_sql", "name:str base:revision?", write=True, effect=Effect.COMMAND)
    def _pivot_to_sql(ctx, *, name, base):
        """Turn the pivot table `name` into the `SQL()` query it is: the cell it starts in holds the query, the name is
        the query's result now and the pivot is gone, as one change in the history (undo brings the pivot back). The
        cells are what the query gives: one header row, then the rows."""
        try:
            command = pivot_to_sql(workbook_of(ctx), name)
        except ValueError as problem:
            raise _refused(problem) from None
        return done(ctx, command, base)
