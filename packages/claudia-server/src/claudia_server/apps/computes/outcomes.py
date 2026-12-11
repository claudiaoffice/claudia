"""The outcomes of a cell that holds random numbers (``outcome_table``): worked out by the worker pool."""

from __future__ import annotations

from concurrent.futures.process import BrokenProcessPool

from claudia_computes import (
    SheetId,
)
from claudia_computes.model import (
    MAX_COLS,
    MAX_ROWS,
)
from claudia_computes.names import PURPOSES, key_of  # noqa: F401

from ...i18n import message_of, msg
from ...protocol import Effect, Later, MethodTable, RequestError
from ...wire import current_revision
from .workbook import index_in, workbook_of


async def _ready(answer: dict) -> dict:
    return answer


async def _outcome_table_later(executor, outcomes, job, key, combine, revision) -> dict:  # noqa: ANN001, PLR0913
    from claudia_computes.outcome_jobs import compute_outcome_table  # noqa: PLC0415

    from ...office_export import POOL_BUSY  # noqa: PLC0415
    from ...workers import PoolBusy  # noqa: PLC0415

    try:
        found = await executor.snapshot("outcomes", compute_outcome_table, job, key, combine)
    except PoolBusy as exc:
        raise RequestError("busy", POOL_BUSY) from exc
    except (KeyError, ValueError) as exc:  # a pairing of inputs with different numbers of alternatives
        raise RequestError("command_error", message_of(exc)) from None
    except (BrokenProcessPool, TimeoutError) as exc:
        raise RequestError("internal", msg("The outcomes could not be computed. Try again.")) from exc
    table = None if found is None else outcomes.table_of(key, *found)
    return {"revision": revision, "table": None if table is None else table.to_data()}


def add_outcome_methods(table: MethodTable) -> None:
    """Register the methods of ``outcome_table`` on computes' method table."""

    @table.method("outcome_table", 'sheet:str row:int col:int combine:str="all"', late=True, effect=Effect.VIEW)
    def _outcome_table(ctx, *, sheet, row, col, combine):
        """Every outcome of a cell that depends on alternatives (`{a, b, c}` in input cells), as `{revision, table}`:
        the alternatives that make each outcome (`inputs`, `rows` with their `choice`), the `sensitivity` of the
        outcome to each input, and whether the outcomes were `sampled` (very many combinations). `combine` is `"all"`
        (every combination) or `"pair"` (the first alternatives together, the second ones, ...; command_error when the
        inputs have different numbers of alternatives). `table` is null for a cell that depends on none. Computed in the
        document's worker from the cell's component alone, as it is when asked for (#616, D1967): `busy` when the server
        runs as many heavy jobs as it may."""
        row, col = index_in(row, MAX_ROWS, "row"), index_in(col, MAX_COLS, "col")
        if combine not in ("all", "pair"):
            raise RequestError("bad_request", msg('outcome_table: combine must be "all" or "pair"'))
        workbook = workbook_of(ctx)
        workbook.sheet(SheetId(sheet))  # an unknown sheet is a command_error at once
        revision = current_revision(ctx)
        key = (SheetId(sheet), row, col)
        outcomes = workbook.calc.outcomes
        found = outcomes.component_of(key)
        if ctx.executor is None or found is None:  # nothing to compute, or no worker (a context built by hand)
            try:
                table = workbook.outcome_table(SheetId(sheet), row, col, combine=combine)
            except (KeyError, ValueError) as exc:
                raise RequestError("command_error", message_of(exc)) from None
            return Later(_ready({"revision": revision, "table": None if table is None else table.to_data()}))
        job = outcomes.job(found.inputs)
        return Later(_outcome_table_later(ctx.executor, outcomes, job, key, combine, revision))
