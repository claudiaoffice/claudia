"""A formula whose heavy call deferred, computed whole off the document (D1884).

When a heavy call defers (D1314) the calculator keeps its formula in ``Calculator.pending_heavy``.
:func:`heavy_job` makes it a :class:`HeavyFormula`: the formula, the functions it calls, and a frozen copy of
everything it reads -- the cells and ranges its text and its names stand for, where a formula that reads where it likes
looked, the header texts of the tables it names and the results of the ``SQL()`` cells it uses. Only the cells read that
hold something are copied, never the workbook, so ``A:A`` with two cells filled costs two cells. A job is plain data and
pickles, for a worker process. :func:`compute_heavy` evaluates the whole formula there from the copy alone, running its
heavy calls where it is instead of deferring them; the answer lands through ``ApplyCalculated``.

:func:`heavy_inputs` makes the :class:`HeavyInputs` of a formula as the document holds it now. They equal a job's
``inputs`` exactly when the formula's text and everything it reads are as they were when the job was made: an answer
lands only while it is still the answer (D1883), and the calculator keeps a landed answer for as long as that holds.

Where the copy cannot be the document:

* ``INDIRECT`` and ``OFFSET`` evaluated *after* the heavy call: evaluating stopped where the call deferred, so where
  they look was not known when the job was made. The worker notices a read outside the copy and gives ``#REF!``
  rather than a wrong number. Inside the heavy call's arguments, or before it, they are fine.
* ``TODAY`` and ``NOW`` read the worker's clock. A landed answer is kept while the inputs are the same, so they move
  on when something the formula reads does (they never tick on a timer anyway).
* ``PIVOT``, ``FORMULATEXT`` and ``ISFORMULA`` see no pivots and no formulas in the copy.
* ``RAND`` and its relatives are no limit: the seed and the draw number travel with the job and the worker draws the
  same numbers the document would.
* The functions travel with the job by pickle, as references to their classes: the class of each must be importable
  in the worker (any function installed with the server is). A function the worker has not got gives ``#NAME?``, as
  on the document.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from .formula.compiler import Binding, Compiler, evaluate_formula
from .formula.nodes import Call, walk
from .formula.scope import Scope
from .functions.base import Bound
from .functions.range import FrozenGrid
from .functions.registry import FunctionRegistry
from .names import NamedRange, Names, Rect
from .refs import Position, SheetId
from .spill import Matrix, Table
from .values import REF, ErrorValue, Value

if TYPE_CHECKING:
    from .calc import Calculator, Compiled, Key
    from .formula import Formula
    from .model import Sheet

UNSEEN = "reads cells only known once its heavy call has answered: look them up inside the call's arguments"


@dataclass(eq=False, slots=True)
class FrozenSheet:
    """The cells of one sheet a formula reads, and how far the sheet reaches as far as those cells go: a sheet as the
    evaluator reads it (``formula.scope.Sheet``), made of plain data. It never changes, so its versions never do.

    Equal to another when it holds the same values, each of the same type (``1``, ``1.0`` and ``TRUE`` are equal in
    Python, not to a formula)."""

    grid: dict[Position, Value] = field(default_factory=dict)
    rows_used: int = 0
    cols_used: int = 0

    def column_version(self, col: int) -> int:  # noqa: ARG002 (the protocol's signature: no column ever changes)
        """Always 0: nothing in a frozen sheet changes."""
        return 0

    def version(self) -> int:
        """Always 0: nothing in a frozen sheet changes."""
        return 0

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, FrozenSheet):
            return NotImplemented
        if (self.rows_used, self.cols_used) != (other.rows_used, other.cols_used) or self.grid != other.grid:
            return False
        theirs = other.grid
        return all(value.__class__ is theirs[position].__class__ for position, value in self.grid.items())

    # It holds a dict: compared, never hashed.
    __hash__ = None  # type: ignore[assignment]


@dataclass(frozen=True, slots=True)
class HeavyInputs:
    """Everything a formula's value depends on, frozen: its cell (``key``) and text, every sheet in order (with the
    cells it reads on it), the sheets' names, the rectangles it reads, the names and header texts it was compiled with,
    the results of the ``SQL()`` cells it uses, and the seed and draw number when it draws random numbers.

    Two are equal when the formula would give the same value from either: compare them to tell whether an answer
    computed from one is still the answer (D1883)."""

    key: Key
    source: str
    sheets: tuple[tuple[SheetId, FrozenSheet], ...]
    sheet_ids: tuple[tuple[str, SheetId], ...]  # (a sheet's name, casefolded; its id): what INDIRECT looks up
    rects: tuple[Rect, ...]
    names: tuple[NamedRange, ...]
    headers: tuple[tuple[Rect, tuple[str, ...]], ...]
    spills: tuple[tuple[Key, Rect], ...]
    random: tuple[int, int] | None  # (seed, draw)
    choice: int | None  # which alternative the cell gives, while what-if outcomes are run (D294)


@dataclass(frozen=True, slots=True)
class HeavyFormula:
    """A job for a worker: the formula at ``inputs.key``, the functions it calls, and what it reads (``inputs``).

    Made by :func:`heavy_job` on the document's side, computed by :func:`compute_heavy` in a worker."""

    inputs: HeavyInputs
    formula: Formula
    functions: tuple[Bound, ...]


def heavy_job(calc: Calculator, key: Key) -> HeavyFormula:
    """The job that computes the formula at ``key`` (``KeyError`` if there is none) off the document: what it reads,
    frozen now, and the functions it calls as ``calc`` has them."""
    compiled = calc.formulas[key]
    return HeavyFormula(heavy_inputs(calc, key), compiled.formula, _functions(calc.registry, compiled.formula))


def heavy_inputs(calc: Calculator, key: Key, reads: Iterable[Rect] | None = None) -> HeavyInputs:
    """The inputs of the formula at ``key`` as the document holds them now (``KeyError`` if there is none).

    ``reads`` are where a formula that reads where it likes looked this time, while it is being calculated; by
    default, where it looked the last time. A formula that does not read where it likes has no such reads (what its
    result found in its way is no input of its value)."""
    compiled = calc.formulas[key]
    home = key[0]
    model = calc.model
    names = tuple(named for text in sorted(compiled.mentions) if (named := model.names.resolve(home, text)))
    anchors = {named.anchor for named in names if named.anchor is not None} | set(compiled.cells)
    spills = tuple(sorted((anchor, calc.spills[anchor]) for anchor in anchors if anchor in calc.spills))
    rects = _rects(compiled, reads) + tuple(rect for _, rect in spills)
    sheets = model.sheets
    by_sheet: dict[SheetId, list[Rect]] = {}
    for rect in rects:
        by_sheet.setdefault(rect[0], []).append(rect)
    return HeavyInputs(
        key=key,
        source=compiled.source,
        sheets=tuple((sheet_id, _freeze(sheet, by_sheet.get(sheet_id, ()))) for sheet_id, sheet in sheets.items()),
        sheet_ids=tuple(sorted((sheet.name.casefold(), sheet_id) for sheet_id, sheet in sheets.items())),
        rects=rects,
        names=names,
        headers=tuple(sorted(compiled.headers.items())),
        spills=spills,
        random=(model.random_seed, model.random_draw) if compiled.random else None,
        choice=calc.choice.get(key),
    )


def compute_heavy(job: HeavyFormula) -> Value | Matrix:
    """The value of the job's whole formula, from its frozen inputs alone, with its heavy calls run here: a value, or a
    ``Matrix`` when it fills several cells -- what ``ApplyCalculated`` lands. A plain function, for a worker process.

    A formula that would read cells the job did not freeze (see the module documentation) gives ``#REF!``."""
    inputs = job.inputs
    home, row, col = inputs.key
    names = Names()
    for named in inputs.names:
        names.put(named)
    headers = dict(inputs.headers)
    binding = Binding(home, row, names, lambda region: headers.get(region, ()))
    functions = FunctionRegistry.of(bound.inline() for bound in job.functions)
    evaluate = None if job.formula.ast is None else Compiler(functions).compile_bound(job.formula.ast, binding)
    scope = _scope(inputs, names)
    value = evaluate_formula(evaluate, job.formula, scope)
    if not all(_inside(rect, inputs.rects) for rect in scope.reads or ()):
        return ErrorValue(REF, UNSEEN)
    if value.__class__ is Table:
        return _as_matrix(value)
    return value


# ------------------------------------------------------------------------------------------------------- the copy
def _rects(compiled: Compiled, reads: Iterable[Rect] | None) -> tuple[Rect, ...]:
    """The rectangles the formula reads: its cells (as rectangles of one cell), its ranges and where it looked."""
    if not (compiled.dynamic or compiled.records):
        looked: tuple[Rect, ...] = ()
    elif reads is None:
        looked = compiled.reads
    else:
        looked = tuple(reads)
    cells = tuple((sheet, row, col, row, col) for sheet, row, col in compiled.cells)
    return tuple(dict.fromkeys(cells + compiled.ranges + looked))


def _freeze(sheet: Sheet, rects: Iterable[Rect]) -> FrozenSheet:
    """The cells of ``sheet`` in ``rects`` that hold something. How far the sheet reaches is cut at the far edges of
    ``rects``: beyond them it makes no difference to what is read, and an edit out there changes nothing."""
    rects = list(rects)
    if not rects:
        return FrozenSheet()
    grid: dict[Position, Value] = {}
    for _, row0, col0, row1, col1 in rects:
        grid.update(FrozenGrid.of(sheet, row0, col0, row1, col1).grid)
    rows_used = min(sheet.rows_used, max(rect[3] for rect in rects) + 1)
    cols_used = min(sheet.cols_used, max(rect[4] for rect in rects) + 1)
    return FrozenSheet(grid, rows_used, cols_used)


def _functions(registry: FunctionRegistry, formula: Formula) -> tuple[Bound, ...]:
    """The functions of ``registry`` the formula calls (the core's own forms need no sending)."""
    if formula.ast is None:
        return ()
    called = dict.fromkeys(node.name for node in walk(formula.ast) if isinstance(node, Call))
    return tuple(bound for name in called if (bound := registry.get(name)) is not None)


# ------------------------------------------------------------------------------------------------- the worker's side
def _scope(inputs: HeavyInputs, names: Names) -> Scope:
    """A scope that reads the frozen copy as the formula's own cell sees the workbook, recording where it reads."""
    ids = dict(inputs.sheet_ids)
    scope = Scope(dict(inputs.sheets), lambda name: ids.get(name.casefold()))
    scope.names = names
    scope.spills = dict(inputs.spills)
    if inputs.random is not None:
        scope.seed, scope.draw = inputs.random
    if inputs.choice is not None:
        scope.choice = {inputs.key: inputs.choice}
    scope.enter(*inputs.key)
    scope.reads = []
    return scope


def _inside(rect: Rect, rects: tuple[Rect, ...]) -> bool:
    """Is ``rect`` within one of ``rects``?"""
    sheet, row0, col0, row1, col1 = rect
    return any(
        here == sheet and r0 <= row0 and c0 <= col0 and row1 <= r1 and col1 <= c1 for here, r0, c0, r1, c1 in rects
    )


def _as_matrix(table: Table) -> Value | Matrix:
    """A table as the cells it fills, its header row first (``ApplyCalculated`` carries a ``Matrix``)."""
    if not table.columns:
        return ErrorValue(REF, "the result has no columns")
    return Matrix((tuple(table.columns), *table.rows))
