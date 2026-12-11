"""Names, tables and queries (E6.5).

A *name* (E6.5, D600) is a named range, a table (a name whose first row is a header) or the result of a ``SQL()``
cell, as ``{name, scope, kind, header, grows, purpose, column_purposes, sheet, region, a1, anchor, columns, rows}``:
``scope`` is a sheet id or ``null`` (the whole workbook), ``kind`` is ``"range"`` or ``"result"``, ``region`` is
``{sheet, row0, col0, row1, col1}`` (header row included; ``null`` for a result that has none), ``columns`` is
``[{name, type, purpose}]`` with the names as a query sees them. A cell that shows a part of a query result comes with
``"spill": true`` and ``"from": [row, col]`` (the formula that fills it): it is not stored and cannot be typed into
(``set_cells`` refuses it with ``command_error``)."""

from __future__ import annotations

import time

from claudia_computes import (
    DefineName,
    NamedRange,
    RemoveName,
    RenameName,
    SetCells,
    SheetId,
    WorkbookModel,
    parse_input,
)
from claudia_computes.model import (
    MAX_COLS,
    MAX_ROWS,
)
from claudia_computes.names import PURPOSES, key_of  # noqa: F401
from claudia_computes.refs import CellRef, RangeRef
from claudia_computes.values import FormulaError
from claudia_core import (
    Batch,
    Command,
    DescribeThing,
    clean_name,
    name_problem,
)

from ...i18n import message_of, msg
from ...protocol import Effect, MethodTable, RequestError
from ...wire import current_revision, done
from .workbook import fresh_range_id, index_in, workbook_of

# ------------------------------------------------------------------------------------ names, tables, queries (E6.5)
MAX_PREVIEW_ROWS = 50


def _scope_of(workbook: WorkbookModel, value, what: str) -> SheetId | None:
    if value is None:
        return None
    if not isinstance(value, str) or value not in workbook.sheets:
        raise RequestError("bad_request", msg("{what}: scope must be a sheet id or null", what=what))
    return SheetId(value)


def _cell_range(workbook: WorkbookModel, data, what: str) -> RangeRef:
    if not isinstance(data, dict) or set(data) != {"sheet", "row0", "col0", "row1", "col1"}:
        raise RequestError("bad_request", msg("{what}: range is {{sheet, row0, col0, row1, col1}}", what=what))
    sheet = data["sheet"]
    if sheet not in workbook.sheets:
        raise RequestError(
            "bad_request", msg("{what}: this document does not know the sheet {sheet!r}", what=what, sheet=sheet)
        )
    r0, c0 = index_in(data["row0"], MAX_ROWS, "row0"), index_in(data["col0"], MAX_COLS, "col0")
    r1, c1 = index_in(data["row1"], MAX_ROWS, "row1"), index_in(data["col1"], MAX_COLS, "col1")
    if r1 < r0 or c1 < c0:
        raise RequestError("bad_request", msg("{what}: the range must not end before it starts", what=what))
    return RangeRef(CellRef(r0, c0, SheetId(sheet)), CellRef(r1, c1, SheetId(sheet)))


def _anchor_of(workbook: WorkbookModel, data, what: str) -> tuple[SheetId, int, int]:
    if not isinstance(data, dict) or set(data) != {"sheet", "row", "col"} or data["sheet"] not in workbook.sheets:
        raise RequestError(
            "bad_request", msg("{what}: anchor is {{sheet, row, col}} on a sheet of this document", what=what)
        )
    return SheetId(data["sheet"]), index_in(data["row"], MAX_ROWS, "row"), index_in(data["col"], MAX_COLS, "col")


def _name_from(workbook: WorkbookModel, definition: dict, what: str) -> NamedRange:
    """A :class:`NamedRange` from what a client sends; ``bad_request`` for anything that is not one."""
    allowed = {"name", "scope", "range", "anchor", "header", "grows", "purpose", "column_purposes"}
    if not isinstance(definition, dict) or not set(definition) <= allowed or "name" not in definition:
        raise RequestError(
            "bad_request", msg("{what}: the definition is an object with {allowed}", what=what, allowed=sorted(allowed))
        )
    anchor, given = definition.get("anchor"), definition.get("range")
    if (given is None) == (anchor is None):
        raise RequestError(
            "bad_request", msg("{what}: give a range or an anchor (the cell of a SQL() formula), not both", what=what)
        )
    try:
        return NamedRange(
            str(definition["name"]),
            _scope_of(workbook, definition.get("scope"), what),
            None if given is None else _cell_range(workbook, given, what),
            bool(definition.get("header", anchor is not None)),
            bool(definition.get("grows", False)),
            definition.get("purpose", "data" if anchor is None else "result"),
            tuple((int(offset), purpose) for offset, purpose in definition.get("column_purposes", ())),
            None if anchor is None else _anchor_of(workbook, anchor, what),
            fresh_range_id(workbook),
        )
    except (ValueError, TypeError) as problem:
        raise RequestError("bad_request", msg("{what}: {problem}", what=what, problem=message_of(problem))) from None


def _name_data(workbook: WorkbookModel, named: NamedRange) -> dict:
    """One name as a client is sent it (see the module documentation)."""
    region = workbook.region_of(named)
    has_header = named.header or named.is_result
    shown = None
    if region is not None:
        sheet_id, r0, c0, r1, c1 = region
        shown = {"sheet": sheet_id, "row0": r0, "col0": c0, "row1": r1, "col1": c1}
        a1 = RangeRef(CellRef(r0, c0, sheet_id), CellRef(r1, c1, sheet_id)).to_a1(workbook.sheet_name_of)
    return {
        "id": named.id,
        "name": named.name,
        "scope": named.scope,
        "kind": "result" if named.is_result else "range",
        "header": has_header,
        "grows": named.grows,
        "purpose": named.purpose,
        "column_purposes": [[offset, purpose] for offset, purpose in named.column_purposes],
        "sheet": named.sheet,
        "sheet_name": workbook.sheet(named.sheet).name,
        "region": shown,
        "a1": None if region is None else a1,
        "anchor": None
        if named.anchor is None
        else {"sheet": named.anchor[0], "row": named.anchor[1], "col": named.anchor[2]},
        "columns": [
            {"name": text, "type": kind, "purpose": named.purpose_of(offset)}
            for offset, (text, kind) in enumerate(workbook.columns_of(named))
        ],
        "rows": 0 if region is None else region[3] - region[1] + (0 if has_header else 1),
    }


def add_range_name_methods(table: MethodTable) -> None:
    """Register the methods of named ranges, tables and queries on computes' method table."""

    @table.method("number_formats", effect=Effect.VIEW)
    def _number_formats(ctx):
        """The workbook's named number formats (D378), as `[{id, name, code, to_name}]`: a cell shows its number through
        the format its words' style names (a style's `number_format`, inherited from its parent where it sets none).
        `code` is Excel's format code; the client renders it in the reader's locale."""
        return workbook_of(ctx).number_formats.to_data()

    @table.method("names", effect=Effect.VIEW)
    def _names(ctx):
        """Every name of the workbook (named ranges, tables and query results), workbook-wide ones first, as `{revision,
        names: [{id, name, scope, kind, header, grows, purpose, column_purposes, sheet, sheet_name, region, a1, anchor,
        columns, rows}]}`. `columns` are the columns as a query names them, with their type (`int`, `real`, `text` or
        `mixed`) and purpose; `rows` the data rows. Ask again after a `names` push event."""
        workbook = workbook_of(ctx)
        return {
            "revision": current_revision(ctx),
            "names": [_name_data(workbook, named) for named in workbook.names.sorted()],
        }

    @table.method("define_name", "definition:dict base:revision?", write=True, effect=Effect.COMMAND)
    def _define_name(ctx, *, definition, base):
        """Give cells a name, or point an existing name (same scope, any case) somewhere else. `definition` is `{name,
        scope?, range, header?, grows?, purpose?, column_purposes?}` with `range` as `{sheet, row0, col0, row1, col1}`
        (header row included), or `anchor` as `{sheet, row, col}` in place of `range` for the result of a `SQL()` cell.
        `purpose` is `input`, `data`, `calc` or `result`; `column_purposes` is `[[offset, purpose]]`. A name is a word
        that is not a cell address. One change in the history."""
        named = _name_from(workbook_of(ctx), definition, "define_name")
        return done(ctx, DefineName(named), base)

    @table.method(
        "name_and_describe_range",
        "range:dict name:str description:text base:revision?",
        write=True,
        effect=Effect.COMMAND,
    )
    def _name_and_describe_range(ctx, *, range, name, description, base):  # noqa: A002 - the wire name
        """The Name & describe… dialog for cells that have no name yet (D1317): give the cells `range` (`{sheet, row0,
        col0, row1, col1}`) the name `name` and the description `description`, as one step in the history, so one Undo
        takes both back. A range is not a thing until it has a name, so the name is required (`bad_request` without
        text, `command_error` when somebody else has it, as for `define_name`). Returns `{revision, id, name}`: the id
        is the one to give `name_and_describe` from then on."""
        problem = name_problem(name)
        if problem is not None:
            raise RequestError("bad_request", message_of(problem))
        named = _name_from(workbook_of(ctx), {"name": clean_name(name), "range": range}, "name_and_describe_range")
        steps: list[Command] = [DefineName(named)]
        if description:
            steps.append(DescribeThing(named.id, description))
        command = steps[0] if len(steps) == 1 else Batch(tuple(steps), name="Name and describe")
        applied = ctx.document.execute(command, author=ctx.user, base=base)
        return {"revision": applied.revision.to_data(), "id": named.id, "name": named.name}

    @table.method("rename_name", "old:str new:str scope:str? base:revision?", write=True, effect=Effect.COMMAND)
    def _rename_name(ctx, *, old, new, scope, base):
        """Call a name something else; the formulas that use it are rewritten. `scope` is the sheet id the name is
        scoped to, or null for a workbook-wide one."""
        scope_id = _scope_of(workbook_of(ctx), scope, "rename_name")
        return done(ctx, RenameName(scope_id, old, new), base)

    @table.method("remove_name", "name:str scope:str? base:revision?", write=True, effect=Effect.COMMAND)
    def _remove_name(ctx, *, name, scope, base):
        """Take a name away. The cells stay; formulas that used the name show `#NAME?`."""
        scope_id = _scope_of(workbook_of(ctx), scope, "remove_name")
        return done(ctx, RemoveName(scope_id, name), base)


def add_query_methods(table: MethodTable) -> None:
    """Register the ``SQL()`` queries of a workbook on computes' method table: ``sql_preview`` and
    ``define_sql``."""

    @table.method("sql_preview", "query:str sheet:str limit:int=20", effect=Effect.READ)
    def _sql_preview(ctx, *, query, sheet, limit):
        """Run a query as a `SQL()` cell on `sheet` would, without changing the document: `{ok: true, columns, rows,
        row_count, ms}` with at most `limit` rows, or `{ok: false, error: {code, detail}}` — the same `#SQL!` a cell
        would show. The same limits apply as in a cell (read only, one second, 100000 rows)."""
        workbook = workbook_of(ctx)
        if sheet not in workbook.sheets:
            raise RequestError("command_error", msg("unknown sheet {sheet!r}", sheet=sheet))
        if not isinstance(limit, int) or isinstance(limit, bool) or not 0 <= limit <= MAX_PREVIEW_ROWS:
            raise RequestError(
                "bad_request",
                msg(
                    "sql_preview: limit must be a whole number from 0 to {limit}",
                    limit=MAX_PREVIEW_ROWS,
                ),
            )
        started = time.perf_counter()
        try:
            table = workbook.query(query, SheetId(sheet))
        except FormulaError as problem:
            return {"ok": False, "error": {"code": problem.code, "detail": problem.detail}}
        return {
            "ok": True,
            "columns": list(table.columns),
            "rows": [list(row) for row in table.rows[:limit]],
            "row_count": len(table.rows),
            "ms": round((time.perf_counter() - started) * 1000, 1),
        }

    @table.method(
        "define_sql", "sheet:str row:int col:int query:str name:str? base:revision?", write=True, effect=Effect.COMMAND
    )
    def _define_sql(ctx, *, sheet, row, col, query, name, base):
        """Put a query into the cell (`row`, `col`) of `sheet` as `=SQL("...")` and, with `name`, make its result a
        table of that name (workbook-wide), as one change in the history: what the SQL editor's Apply does. A name this
        cell's result already had is replaced."""
        workbook = workbook_of(ctx)
        if sheet not in workbook.sheets:
            raise RequestError("command_error", msg("unknown sheet {sheet!r}", sheet=sheet))
        row, col = index_in(row, MAX_ROWS, "row"), index_in(col, MAX_COLS, "col")
        if not isinstance(query, str) or not query.strip() or len(query) > ctx.limits.max_text:
            raise RequestError(
                "bad_request",
                msg("define_sql: query must be text of at most {limit} characters", limit=ctx.limits.max_text),
            )
        formula = '=SQL("' + query.replace('"', '""') + '")'
        steps: list = [SetCells(SheetId(sheet), ((row, col, parse_input(formula)),))]
        anchor = (SheetId(sheet), row, col)
        steps.extend(
            RemoveName(old.scope, old.name)
            for old in workbook.names
            if old.anchor == anchor and (name is None or old.name.casefold() != name.casefold())
        )
        if name is not None:
            try:
                steps.append(
                    DefineName(
                        NamedRange(name, None, None, True, False, "result", (), anchor, fresh_range_id(workbook))
                    )
                )
            except ValueError as problem:
                raise RequestError("bad_request", msg("define_sql: {problem}", problem=message_of(problem))) from None
        return done(ctx, steps[0] if len(steps) == 1 else Batch(tuple(steps)), base)
