"""The conformance suite of the catalogue of chart kinds (E6.33, D1866): every entry is tested here by being in the
catalogue, without code of its own. What a file makes of a kind is ``test_chart_kinds_in_files.py`` (computes-io); that
Plotly accepts the figures and that they print is tested in a browser (``tests/e2e/specs/test_charts.py``)."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from conftest import chart_spec, reopen
from names_helpers import fill

from claudia_computes import CHART_KINDS
from claudia_computes.chart_kinds import CATALOGUE, Bound
from claudia_computes.charts import sample_figure
from claudia_computes.testing import a_chart, chart_definition
from claudia_core import DefineAsset

KINDS = pytest.mark.parametrize("kind", CATALOGUE.values(), ids=list(CATALOGUE))
GERMAN = Path(__file__).resolve().parents[3] / "po" / "de.po"


def words_of(kind) -> list[str]:
    parts = (*kind.channels, *kind.options, *kind.axes)
    return [kind.purpose, kind.name, *(part.name for part in parts)]


#: A header row and column, numbers, and below them a text, an error, a truth value and an empty row.
CELLS = {
    "A1": "Region", "B1": "Amount", "C1": "Cost",
    "A2": "North", "B2": "100", "C2": "60",
    "A3": "South", "B3": "200", "C3": "120",
    "B4": "n/a", "B5": "=1/0", "B6": "TRUE",
}  # fmt: skip


def test_the_catalogue_is_the_kinds_a_chart_may_have():
    assert tuple(CATALOGUE) == CHART_KINDS
    assert all(key == kind.id for key, kind in CATALOGUE.items())


@KINDS
def test_an_entry_is_complete(kind):
    assert re.fullmatch(r"[a-z][a-z0-9_]*", kind.id)
    assert all(words_of(kind)) and kind.module
    assert any(channel.required for channel in kind.channels)
    for parts in (kind.channels, kind.options, kind.axes):
        assert len({part.id for part in parts}) == len(parts)
    assert set(kind.files) == {"xlsx", "ods"}


@KINDS
def test_an_entry_is_translated(kind):
    catalogue = GERMAN.read_text(encoding="utf-8")
    missing = [w for w in words_of(kind) if not re.search(rf'^msgid "{re.escape(w)}"\nmsgstr "[^"]', catalogue, re.M)]
    assert not missing
    described = kind.described(str.upper)
    assert described["name"] == kind.name.upper() and described["purpose"] == kind.purpose.upper()


@KINDS
def test_the_sample_and_an_empty_source_have_a_figure(kind):
    sample = sample_figure(kind.id)
    assert sample["data"] and json.loads(json.dumps(sample)) == sample
    empty = kind.draw(Bound(), kind.defaults(), {axis.id: "" for axis in kind.axes})
    assert empty.data == []


@KINDS
@pytest.mark.parametrize("last", [(5, 2), (0, 2), (5, 0), (0, 0), (9, 5)], ids=str)
@pytest.mark.parametrize("series_in", ["columns", "rows"])
def test_the_preview_is_the_figure_of_the_chart_whatever_the_cells_hold(doc, kind, last, series_in):
    fill(doc, CELLS)
    range_ = chart_spec(last=last).subplot.source.range
    draft = chart_definition(kind.id, range=range_.to_dict(), series_in=series_in, title="T")
    preview = doc.model.draft_drawing(draft).figure
    doc.execute(DefineAsset("chart", {**draft, "id": "c1", "format": 3}), author="ana")
    assert preview == doc.model.chart_figure("c1")
    assert json.loads(json.dumps(preview, allow_nan=False)) == preview


@KINDS
def test_a_definition_survives_saving_undo_and_reload(doc, kind):
    spec = a_chart("c1", kind.id, range=chart_spec().subplot.source.range, title="T", series_in="rows", legend=False)
    doc.execute(DefineAsset("chart", spec.to_data()), author="ana")
    assert reopen(doc).model.charts["c1"] == spec
    doc.undo("ana")
    assert "c1" not in doc.model.charts
    doc.redo("ana")
    assert doc.model.charts["c1"] == spec
