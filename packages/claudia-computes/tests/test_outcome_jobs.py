"""What-if outcomes computed off the document (E3.15 S6, #616, D1967).

A component whose work is small is still computed with the edit. A larger one is *deferred*: the edit keeps the
component's last summaries, and ``Outcomes.job`` makes a job of the component alone -- its formulas and a frozen copy
of what they read from outside it -- that :func:`compute_outcomes` computes in a worker from the job alone. The answer
lands (``Outcomes.land``) only while ``Outcomes.job_inputs`` is still what the job was made from."""

from __future__ import annotations

import pickle

from conftest import S1
from names_helpers import define
from test_alternatives_outcomes import pricing, view
from test_workbook_formulas import at, fill, type_in

from claudia_computes import AddSheet, SetCells, parse_input
from claudia_computes.outcome_jobs import compute_outcome_table, compute_outcomes


def key(address):
    return (S1, *at(address))


def outcomes(doc):
    return doc.model.calc.outcomes


def defer_everything(doc):
    outcomes(doc).defer_above = 0  # every component goes to the worker


def summaries_of(doc, *addresses):
    return {address: view(doc, address).get("out") for address in addresses}


def test_a_job_computes_the_same_summaries_as_the_document_from_the_component_alone(doc):
    pricing(doc)
    define(doc, "Fixed", "B5")
    type_in(doc, "B11", "=Fixed+B3+RAND()*0")  # a name and a random number, inside the component
    type_in(doc, "B12", "=B9+B11")
    expected = dict(outcomes(doc).summaries)
    [component] = outcomes(doc).components()
    job = outcomes(doc).job(component.inputs)
    job = pickle.loads(pickle.dumps(job))  # what a worker gets
    assert compute_outcomes(job) == {k: v for k, v in expected.items() if k in component.outputs}


def test_a_deferred_component_keeps_its_last_summaries_until_its_answer_lands(doc):
    pricing(doc)
    before = summaries_of(doc, "B7", "B9")
    defer_everything(doc)
    type_in(doc, "B2", "30")  # the price: revenue and profit change for every alternative
    assert summaries_of(doc, "B7", "B9") == before
    [inputs] = outcomes(doc).deferred
    job = outcomes(doc).job(inputs)
    changed = outcomes(doc).land(inputs, job.inputs, compute_outcomes(job))
    assert at("B7") in changed[S1] and at("B9") in changed[S1]
    assert view(doc, "B7")["out"]["median"] == 30 * 1000
    assert outcomes(doc).deferred == {}


def test_an_answer_whose_component_changed_meanwhile_does_not_land(doc):
    pricing(doc)
    defer_everything(doc)
    type_in(doc, "B2", "30")
    [inputs] = outcomes(doc).deferred
    job = outcomes(doc).job(inputs)
    type_in(doc, "B5", "9000")  # read by the component from outside it: its frozen copy is no longer the document
    assert outcomes(doc).job_inputs(inputs) != job.inputs
    assert outcomes(doc).land(inputs, job.inputs, compute_outcomes(job)) == {}


def test_an_edit_elsewhere_leaves_a_waiting_job_good(doc):
    pricing(doc)
    defer_everything(doc)
    type_in(doc, "B2", "30")
    [inputs] = outcomes(doc).deferred
    job = outcomes(doc).job(inputs)
    type_in(doc, "F20", "a note far away")
    assert outcomes(doc).job_inputs(inputs) == job.inputs


def test_a_small_component_is_computed_with_the_edit(doc):
    pricing(doc)  # 9 combinations x 6 cells: far below the bound
    type_in(doc, "B2", "30")
    assert outcomes(doc).deferred == {}
    assert view(doc, "B7")["out"]["median"] == 30 * 1000


def test_a_component_too_large_for_the_edit_is_deferred(doc):
    fill(doc, {"A1": "{" + ", ".join(str(n) for n in range(1, 31)) + "}"})
    fill(doc, {f"B{row}": f"=A1*{row}" for row in range(1, 401)})  # 30 x 401 cells: above 11,000
    outcomes(doc).defer_above = outcomes(doc).INLINE_WORK
    type_in(doc, "A1", "{" + ", ".join(str(n) for n in range(2, 32)) + "}")
    assert list(outcomes(doc).deferred) == [(key("A1"),)]


def test_a_component_that_took_too_long_with_the_edit_is_deferred_from_then_on(doc):
    pricing(doc)
    outcomes(doc).defer_above = outcomes(doc).INLINE_WORK
    outcomes(doc).slow_after = 0.0  # every computation with an edit counts as too long
    type_in(doc, "B2", "30")
    assert outcomes(doc).deferred == {}  # this one still ran with the edit
    type_in(doc, "B2", "31")
    assert list(outcomes(doc).deferred) == [(key("B3"), key("B4"))]


def test_without_a_bound_everything_is_computed_with_the_edit_as_before(doc):
    fill(doc, {"A1": "{" + ", ".join(str(n) for n in range(1, 31)) + "}"})
    fill(doc, {f"B{row}": f"=A1*{row}" for row in range(1, 401)})
    assert outcomes(doc).defer_above is None
    type_in(doc, "A1", "{" + ", ".join(str(n) for n in range(2, 32)) + "}")
    assert outcomes(doc).deferred == {}
    assert view(doc, "B2")["out"]["min"] == 4


def test_a_sampled_component_runs_the_same_combinations_off_the_document(doc):
    alternatives = "{" + ", ".join(str(n) for n in range(1, 31)) + "}"
    fill(doc, {"A1": alternatives, "A2": alternatives, "A3": alternatives, "B1": "=A1*A2+A3", "B2": "=B1*2"})
    expected = dict(outcomes(doc).summaries)
    assert expected[key("B1")].sampled  # 27,000 combinations: a sample, chosen by the document's seed
    [component] = outcomes(doc).components()
    assert compute_outcomes(outcomes(doc).job(component.inputs)) == {
        k: v for k, v in expected.items() if k in component.outputs
    }


def test_a_component_that_reads_another_sheet_gets_a_frozen_copy_of_what_it_reads_there(doc):
    doc.execute(AddSheet("s2", "Costs"), author="ana")
    doc.execute(SetCells("s2", [(0, 0, parse_input("120")), (5, 5, parse_input("not read"))]), author="ana")
    fill(doc, {"A1": "{1, 2, 3}", "B1": "=A1*Costs!A1", "B2": "=SUM(Costs!A1:A3)*A1"})
    expected = dict(outcomes(doc).summaries)
    [component] = outcomes(doc).components()
    job = outcomes(doc).job(component.inputs)
    frozen = {sheet_id: grid for sheet_id, _, grid in job.inputs.sheets}
    assert frozen["s2"].grid == {(0, 0): 120}  # only what is read, never the sheet
    assert compute_outcomes(job) == {k: v for k, v in expected.items() if k in component.outputs}


def test_the_table_of_one_cell_comes_out_of_a_job_the_same_as_on_the_document(doc):
    pricing(doc)
    row, col = at("B9")
    expected = doc.model.outcome_table(S1, row, col)
    [component] = outcomes(doc).components()
    job = pickle.loads(pickle.dumps(outcomes(doc).job(component.inputs)))
    rows, sensitivity, sampled = compute_outcome_table(job, key("B9"), "all")
    assert (rows, sensitivity, sampled) == (expected.rows, expected.sensitivity, expected.sampled)
    assert outcomes(doc).table_of(key("B9"), rows, sensitivity, sampled) == expected  # the inputs' labels: here


def test_a_paired_table_too(doc):
    pricing(doc)
    row, col = at("B9")
    expected = doc.model.outcome_table(S1, row, col, combine="pair")
    [component] = outcomes(doc).components()
    found = compute_outcome_table(outcomes(doc).job(component.inputs), key("B9"), "pair")
    assert outcomes(doc).table_of(key("B9"), *found) == expected
