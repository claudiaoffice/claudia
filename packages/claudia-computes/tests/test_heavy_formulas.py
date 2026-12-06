"""A formula whose heavy call defers is computed whole, off the document (D1884): ``Calculator.heavy_job`` freezes
every cell and range the formula reads, :func:`~claudia_computes.heavy.compute_heavy` evaluates the whole formula from
that copy alone (in a worker process, so the job must pickle), and the answer lands through ``ApplyCalculated``.
``Calculator.heavy_inputs`` is what the server compares to decide whether an answer may still land (D1883).

Every case is checked against the same formula calculated inline, in a workbook whose function of the same name is not
heavy: computed off the document, a formula must give exactly what it would have given on it.
"""

from __future__ import annotations

import pickle

import pytest
from conftest import S1
from names_helpers import define

from claudia_computes import AddSheet, ApplyCalculated, SetCells, WorkbookModel, parse_input
from claudia_computes.functions.base import Example, UserFunction
from claudia_computes.functions.builtin import builtin_registry
from claudia_computes.functions.range import Range
from claudia_computes.heavy import compute_heavy
from claudia_computes.refs import parse_cell_ref
from claudia_computes.spill import Matrix
from claudia_computes.values import ErrorValue
from claudia_core import Document, MemoryStore
from claudia_core.testing import FakeClock


class SUM_HEAVY(UserFunction):
    """Heavy whatever its arguments: every call defers."""

    description = "Adds up the numbers of a range (heavy)"
    examples = (Example("=SUM_HEAVY(A1:A1)", 0),)
    heavy = True

    def call(self, values: Range) -> float:
        return float(sum(values.numbers()))


class DOUBLE_HEAVY(UserFunction):
    """Heavy, and gives several cells: each number of a column, doubled."""

    description = "Each number of a column, doubled (heavy)"
    examples = (Example("=DOUBLE_HEAVY(A1:A1)", 0),)
    heavy = True

    def call(self, values: Range) -> Matrix:
        return Matrix(tuple((2 * (value or 0),) for value in values.vector()))


class SUM_LIGHT(SUM_HEAVY):
    name = "SUM_HEAVY"
    heavy = False


class DOUBLE_LIGHT(DOUBLE_HEAVY):
    name = "DOUBLE_HEAVY"
    heavy = False


def workbook(*functions: type[UserFunction]) -> Document:
    registry = builtin_registry()
    for function in functions:
        registry.register(function)
    clock = FakeClock()
    doc = Document(WorkbookModel(registry), store=MemoryStore(), clock=clock.time, lock_clock=clock.lock_time)
    doc.execute(AddSheet(S1, "Sheet1"), author="ana")
    return doc


@pytest.fixture
def doc():
    return workbook(SUM_HEAVY, DOUBLE_HEAVY)


@pytest.fixture
def inline():
    """The same workbook calculated on the document: its functions of the same names are not heavy."""
    return workbook(SUM_LIGHT, DOUBLE_LIGHT)


def at(address):
    ref = parse_cell_ref(address)
    return ref.row, ref.col


def key_of(address):
    return (S1, *at(address))


def fill(doc, cells: dict):
    items = tuple((*at(address), parse_input(str(text))) for address, text in cells.items())
    doc.execute(SetCells(S1, items), author="ana")


def shown(doc, address):
    return doc.model.value(S1, *at(address))


def both(doc, inline, cells: dict) -> None:
    fill(doc, cells)
    fill(inline, cells)


def off_the_document(doc, address):
    """What the worker gives for the formula at ``address``: its job, through pickle as a process pool sends it."""
    job = doc.model.calc.heavy_job(key_of(address))
    return compute_heavy(pickle.loads(pickle.dumps(job)))


def land(doc, address, value) -> None:
    doc.execute(ApplyCalculated(S1, *at(address), value), author="ai")


NUMBERS = {f"A{r + 1}": r + 1 for r in range(5)} | {"B1": 10, "B2": 20, "B3": 30}


@pytest.mark.parametrize(
    "formula",
    [
        "=SUM_HEAVY(A1:A5)",
        "=SUM_HEAVY(A1:A5)+1",
        "=SUM_HEAVY(A1:A5)*SUM_HEAVY(B1:B3)",
        "=IF(SUM_HEAVY(A1:A5)>10, B2, B3)",
        '=SUM_HEAVY(INDIRECT("A1:A" & B1/2))',
        "=SUM_HEAVY(OFFSET(A1, 1, 0, 3, 1))",
        "=SUM_HEAVY(A1:A5)+RAND()",
    ],
)
def test_the_whole_formula_is_computed_off_the_document_as_it_would_be_on_it(doc, inline, formula):
    both(doc, inline, NUMBERS | {"D1": formula})
    assert key_of("D1") in doc.model.calc.pending_heavy

    assert off_the_document(doc, "D1") == shown(inline, "D1")


@pytest.mark.must_not_break("E3.15")
def test_a_heavy_call_inside_a_larger_formula_lands_the_value_of_the_whole_formula(doc, inline):
    """The key risk of computing a deferred formula off the document: the cell shows the heavy call's own answer, or
    nothing, instead of the value of the formula around it (D1884)."""
    both(doc, inline, NUMBERS | {"D1": "=SUM_HEAVY(A1:A5)+1", "E1": "=D1*2"})

    land(doc, "D1", off_the_document(doc, "D1"))

    assert shown(doc, "D1") == shown(inline, "D1") == 16
    assert shown(doc, "E1") == shown(inline, "E1") == 32
    assert not doc.model.calc.pending_heavy


def test_a_named_range_and_a_table_column_are_read_as_on_the_document(doc, inline):
    sales = {"A1": "Region", "B1": "Units", "A2": "North", "B2": 10, "A3": "South", "B3": 4}
    for workbook_ in (doc, inline):
        fill(workbook_, sales | {"F1": 3, "F2": 4})
        define(workbook_, "Sales", "A1:B3", header=True)
        define(workbook_, "Extra", "F1:F2")
        fill(workbook_, {"D1": "=SUM_HEAVY(Sales[Units]) + SUM_HEAVY(Extra)"})

    assert off_the_document(doc, "D1") == shown(inline, "D1") == 21


def test_a_result_that_fills_cells_spills_when_it_lands(doc, inline):
    both(doc, inline, NUMBERS | {"D1": "=DOUBLE_HEAVY(A1:A3)", "E3": "=D3+1"})

    value = off_the_document(doc, "D1")
    assert value == Matrix(((2,), (4,), (6,)))
    land(doc, "D1", value)

    assert [shown(doc, f"D{r}") for r in (1, 2, 3)] == [shown(inline, f"D{r}") for r in (1, 2, 3)] == [2, 4, 6]
    assert shown(doc, "E3") == 7


def test_applying_a_result_that_fills_cells_round_trips_through_the_log():
    original = ApplyCalculated(S1, 0, 3, Matrix(((2, "x"), (None, ErrorValue("#NUM!", "too big")))))
    assert ApplyCalculated.from_data(original.to_data(), WorkbookModel.registry) == original


def test_a_sparse_huge_range_freezes_only_the_cells_that_hold_something(doc, inline):
    both(doc, inline, {"A1": 1, "A1000000": 2, "B5": 7, "D1": "=SUM_HEAVY(A:A)+B5"})

    job = doc.model.calc.heavy_job(key_of("D1"))

    assert len(pickle.dumps(job)) < 20_000
    assert compute_heavy(job) == shown(inline, "D1") == 10


def test_a_landed_answer_stays_while_what_the_formula_reads_is_unchanged(doc):
    """A formula that reads where it likes is calculated again on every change: its landed answer must be kept, not
    sent off again, or every answer would cause the next job."""
    fill(doc, NUMBERS | {"D1": '=SUM_HEAVY(INDIRECT("A1:A5"))+1'})
    land(doc, "D1", off_the_document(doc, "D1"))
    assert shown(doc, "D1") == 16

    fill(doc, {"H9": 1})

    assert shown(doc, "D1") == 16
    assert not doc.model.calc.pending_heavy

    fill(doc, {"A1": 100})

    assert key_of("D1") in doc.model.calc.pending_heavy


def test_reading_where_it_likes_after_the_heavy_call_is_an_error_not_a_wrong_number(doc):
    """What ``INDIRECT`` reads after the heavy call deferred is not known when the job is made: the worker cannot see
    those cells, and says so rather than counting them as empty."""
    fill(doc, NUMBERS | {"D1": '=SUM_HEAVY(A1:A5)+INDIRECT("B1")'})

    value = off_the_document(doc, "D1")

    assert isinstance(value, ErrorValue) and value.code == "#REF!"


def test_a_function_the_worker_cannot_find_is_an_error(doc):
    """The job carries the functions the formula calls; one the worker has never heard of is ``#NAME?``, as on the
    document."""
    fill(doc, NUMBERS | {"D1": "=SUM_HEAVY(A1:A5)+1"})
    job = doc.model.calc.heavy_job(key_of("D1"))
    stripped = type(job)(job.inputs, job.formula, ())

    value = compute_heavy(stripped)

    assert isinstance(value, ErrorValue) and value.code == "#NAME?"


class TestTheInputsOfAJob:
    def test_are_equal_when_nothing_the_formula_reads_changed(self, doc):
        fill(doc, NUMBERS | {"D1": "=SUM_HEAVY(A1:A5)+B2"})
        job = doc.model.calc.heavy_job(key_of("D1"))

        fill(doc, {"C3": 5, "H40": "far away", "B1": 99})

        assert doc.model.calc.heavy_inputs(key_of("D1")) == job.inputs

    def test_differ_after_a_cell_of_a_range_it_reads_changed(self, doc):
        fill(doc, NUMBERS | {"D1": "=SUM_HEAVY(A1:A5)+B2"})
        job = doc.model.calc.heavy_job(key_of("D1"))

        fill(doc, {"A3": 999})

        assert doc.model.calc.heavy_inputs(key_of("D1")) != job.inputs

    def test_differ_after_a_single_cell_it_reads_changed(self, doc):
        fill(doc, NUMBERS | {"D1": "=SUM_HEAVY(A1:A5)+B2"})
        job = doc.model.calc.heavy_job(key_of("D1"))

        fill(doc, {"B2": 21})

        assert doc.model.calc.heavy_inputs(key_of("D1")) != job.inputs

    def test_differ_when_the_formula_is_another(self, doc):
        fill(doc, NUMBERS | {"D1": "=SUM_HEAVY(A1:A5)+B2"})
        job = doc.model.calc.heavy_job(key_of("D1"))

        fill(doc, {"D1": "=SUM_HEAVY(A1:A5)+B3"})

        assert doc.model.calc.heavy_inputs(key_of("D1")) != job.inputs

    def test_differ_after_a_resample_when_the_formula_draws_random_numbers(self, doc):
        fill(doc, NUMBERS | {"D1": "=SUM_HEAVY(A1:A5)+RAND()"})
        job = doc.model.calc.heavy_job(key_of("D1"))

        doc.model.random_draw += 1

        assert doc.model.calc.heavy_inputs(key_of("D1")) != job.inputs
