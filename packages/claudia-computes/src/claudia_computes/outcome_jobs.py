"""The what-if outcomes of one component, computed off the document (E3.15 S6, #616, D1967).

When a component's work is too large to compute with the edit (``Outcomes.defer_above``), the calculator defers it
(``Outcomes.deferred``) and :func:`outcome_job` makes a job of the component alone: its formulas, the functions they
call, and a frozen copy of everything they read from outside the component (as a heavy formula's job does, D1884;
only the cells read that hold something, never the workbook). A job is plain data and pickles, for a worker process.
:func:`compute_outcomes` builds a workbook of exactly that there and runs the same ``Outcomes`` on it, so its summaries
are the ones the document would have computed itself: the same combinations (by the document's seed), the same
random numbers (by its seed and draw), the same projection.

:func:`outcome_inputs` makes the :class:`OutcomeInputs` of a component as the document holds it now; they equal a
job's ``inputs`` exactly when its formulas and everything they read are as they were when the job was made, so an
answer lands only while it is still the answer (D1883, D1961).

Where the copy cannot be the document, as for a heavy formula (``heavy``): ``INDIRECT`` and ``OFFSET`` are not
followed by outcomes anyway (D295); ``PIVOT`` sees no pivot in the copy; heavy calls run where the job runs instead of
deferring.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from .formula.compiler import Binding, Compiler
from .functions.base import Bound
from .functions.registry import FunctionRegistry
from .heavy import FrozenSheet, _freeze, _functions, _rects
from .names import NamedRange, Names, Rect
from .refs import SheetId

if TYPE_CHECKING:
    from .calc import Calculator, Key
    from .outcomes import Component, OutcomeRow, Outcomes, Summary, Swing


@dataclass(frozen=True, slots=True)
class OutcomeInputs:
    """Everything the outcomes of one component depend on, frozen: its inputs and cells, the text of each of its
    formulas, every sheet in order with its name and the cells the component reads on it from outside, the names and
    header texts its formulas were compiled with, the cells ``SQL()`` formulas fill that it reads, and the document's
    seed and draw (which combinations a sample runs, and the random numbers).

    Two are equal when the component would come out the same from either (D1883)."""

    inputs: tuple[Key, ...]
    cells: tuple[Key, ...]
    formulas: tuple[tuple[Key, str], ...]
    sheets: tuple[tuple[SheetId, str, FrozenSheet], ...]
    names: tuple[NamedRange, ...]
    headers: tuple[tuple[Rect, tuple[str, ...]], ...]
    spills: tuple[tuple[Key, Rect], ...]
    random: tuple[int, int]


@dataclass(frozen=True, slots=True)
class OutcomeJob:
    """A job for a worker: the component of ``inputs`` and the functions its formulas call."""

    inputs: OutcomeInputs
    functions: tuple[Bound, ...]


def outcome_inputs(calc: Calculator, component: Component) -> OutcomeInputs:
    """The inputs of ``component`` as the document holds them now (see :class:`OutcomeInputs`)."""
    model = calc.model
    cells = tuple(sorted(component.cells))
    inside = set(cells)
    rects: dict[SheetId, list[Rect]] = {}
    names: dict[NamedRange, None] = {}
    headers: dict[Rect, tuple[str, ...]] = {}
    spills: dict[Key, Rect] = {}
    for key in cells:
        compiled = calc.formulas[key]
        found = tuple(named for text in sorted(compiled.mentions) if (named := model.names.resolve(key[0], text)))
        names.update(dict.fromkeys(found))
        headers.update(compiled.headers)
        anchors = {named.anchor for named in found if named.anchor is not None} | set(compiled.cells)
        for anchor in anchors:
            if anchor in calc.spills:
                spills[anchor] = calc.spills[anchor]
        for rect in _rects(compiled, None) + tuple(spills.values()):
            rects.setdefault(rect[0], []).append(rect)
    sheets = []
    for sheet_id, sheet in model.sheets.items():
        frozen = _freeze(sheet, rects.get(sheet_id, ()))
        for position in [p for p in frozen.grid if (sheet_id, *p) in inside]:
            del frozen.grid[position]  # what the component calculates itself is no input of it
        sheets.append((sheet_id, sheet.name, frozen))
    return OutcomeInputs(
        inputs=component.inputs,
        cells=cells,
        formulas=tuple((key, calc.formulas[key].source) for key in cells),
        sheets=tuple(sheets),
        names=tuple(names),
        headers=tuple(sorted(headers.items())),
        spills=tuple(sorted(spills.items())),
        random=(model.random_seed, model.random_draw),
    )


def outcome_job(calc: Calculator, component: Component) -> OutcomeJob:
    """The job that computes the outcomes of ``component`` off the document."""
    functions: dict[str, Bound] = {}
    for key in component.cells:
        for bound in _functions(calc.registry, calc.formulas[key].formula):
            functions.setdefault(bound.name, bound)
    return OutcomeJob(outcome_inputs(calc, component), tuple(functions[name] for name in sorted(functions)))


def compute_outcomes(job: OutcomeJob) -> dict[Key, Summary]:
    """The summaries of the job's component, by cell, from the job alone: a plain function, for a worker process."""
    outcomes, component = _rebuilt(job)
    return {} if component is None else outcomes.compute(component)


def compute_outcome_table(
    job: OutcomeJob, key: Key, combine: str
) -> tuple[tuple[OutcomeRow, ...], tuple[Swing, ...], bool] | None:
    """The outcomes of the one cell ``key`` of the job's component (``Outcomes.table``: its rows, the sensitivity and
    whether they were sampled), from the job alone; ``None`` for a cell that has none. What the document's own
    ``Outcomes.table_of`` makes a table of: the inputs' labels may be the text beside an input, which no formula reads
    and the job does not carry."""
    outcomes, _ = _rebuilt(job)
    table = outcomes.table(key, combine)
    return None if table is None else (table.rows, table.sensitivity, table.sampled)


def _rebuilt(job: OutcomeJob) -> tuple[Outcomes, Component | None]:
    """A workbook of exactly the job's component and what it reads, calculated; its outcomes, and the component."""
    from .calc import Compiled  # noqa: PLC0415 - the model imports the calculator, which imports the outcomes
    from .formula.syntax import parse_formula  # noqa: PLC0415
    from .model import Sheet, WorkbookModel  # noqa: PLC0415
    from .outcomes import build_components  # noqa: PLC0415

    inputs = job.inputs
    model = WorkbookModel.empty()
    model.sheets.clear()
    for sheet_id, name, frozen in inputs.sheets:
        sheet = Sheet(sheet_id, name)
        sheet.grid = dict(frozen.grid)
        model.sheets[sheet_id] = sheet
    model.names = Names()
    for named in inputs.names:
        model.names.put(named)
    model.random_seed, model.random_draw = inputs.random
    calc = model.calc
    calc.registry = FunctionRegistry.of(bound.inline() for bound in job.functions)  # heavy calls run here
    calc.compiler = Compiler(calc.registry)
    calc.spills = dict(inputs.spills)
    headers = dict(inputs.headers)
    for key, source in inputs.formulas:
        home, row, col = key
        formula = parse_formula(source, model.sheet_id_of)
        if formula.ast is None:
            compiled = Compiled(formula, None, home)
        else:
            binding = Binding(home, row, model.names, lambda region: headers.get(region, ()))
            compiled = Compiled(formula, calc.compiler.compile_bound(formula.ast, binding), home, binding)
        model.sheets[home].cells[(row, col)] = {"t": "formula", "v": source}
        calc.define(key, compiled, forced=False)
    for sheet_id, _, frozen in inputs.sheets:
        sheet = model.sheets[sheet_id]
        sheet.refit()
        sheet.rows_used = max(sheet.rows_used, frozen.rows_used)
        sheet.cols_used = max(sheet.cols_used, frozen.cols_used)
    calc._calculate(set(calc.formulas))  # noqa: SLF001 - the first alternatives, as the document shows them
    return calc.outcomes, next((c for c in build_components(calc) if c.inputs == inputs.inputs), None)
