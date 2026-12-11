"""A chart reading a named table or SQL() result instead of a frozen range (E6.5, D609)."""

from __future__ import annotations

import pytest
from conftest import S1, chart_spec, reopen
from names_helpers import SALES, define, fill
from test_sql import QUERY, result_name

from claudia_computes import ChartError, ChartSource, ChartSpec, RemoveName, RenameName
from claudia_computes.refs import SheetId
from claudia_computes.testing import a_chart
from claudia_core import DefineAsset, UpdateAsset


def sourced(spec_id="c1", source="Sales", scope=None, **changes) -> ChartSpec:
    return a_chart(spec_id, source=source, source_scope=scope, **changes)


def draw(doc, spec: ChartSpec) -> dict:
    doc.execute(DefineAsset("chart", spec.to_data()), author="ana")
    return doc.model.chart_figure(spec.id)


@pytest.fixture
def sales(doc):
    fill(doc, SALES)
    define(doc, "Sales", "A1:D4", header=True, grows=True)
    return doc


def test_a_chart_reads_either_a_range_or_a_source_or_its_cells_are_gone():
    spec = sourced()
    assert ChartSpec.from_data(spec.to_data()) == spec
    assert "range" not in spec.subplot.source.to_data()
    gone = {"gone": True, "series_in": "columns", "header_row": True}
    assert ChartSource.from_data(gone).gone and ChartSource.from_data(gone).to_data() == gone
    cells = chart_spec().subplot.source.to_data()
    for wrong in ({**spec.subplot.source.to_data(), "range": cells["range"]}, {**cells, "gone": True}, {}):
        with pytest.raises(ChartError, match="either a range or a named source"):
            ChartSource.from_data(wrong)
    with pytest.raises(ChartError, match="gone"):
        ChartSource.from_data({**gone, "gone": False})
    with pytest.raises(ChartError, match="source"):
        ChartSource.from_data({**spec.subplot.source.to_data(), "named": "  "})


def test_a_chart_draws_the_columns_of_a_named_table(sales):
    figure = draw(sales, sourced())
    assert [trace["name"] for trace in figure["data"]] == ["Units", "Unit price", "Amount"]
    assert figure["data"][0]["x"] == ["North", "South", "East"]
    assert figure["data"][2]["y"] == [25.0, 40.0, 30.0]


def test_a_chart_follows_its_table_as_it_grows(sales):
    draw(sales, sourced())
    fill(sales, {"A5": "West", "B5": 1, "C5": 1, "D5": "=B5*C5"})
    figure = sales.model.chart_figure("c1")
    assert figure["data"][0]["x"] == ["North", "South", "East", "West"]


def test_a_chart_reads_the_result_of_a_query_and_follows_it(sales):
    fill(sales, {"F1": QUERY})
    result_name(sales, "ByRegion", "F1")
    figure = draw(sales, sourced(source="ByRegion"))
    assert [trace["name"] for trace in figure["data"]] == ["Revenue"]
    assert figure["data"][0]["x"] == ["South", "East", "North"]
    fill(sales, {"B2": 100})  # North now earns the most
    assert sales.model.chart_figure("c1")["data"][0]["x"][0] == "North"


def test_a_name_without_cells_draws_an_empty_chart_instead_of_failing(sales):
    draw(sales, sourced())
    sales.execute(RemoveName(None, "Sales"), author="ana")
    drawing = sales.model.chart_drawing("c1")
    assert drawing.figure["data"] == [] and "is gone" in drawing.problems[0].said()


def test_a_chart_keeps_its_table_through_a_new_name(sales):
    """It reads the name by its id (D1873); it read it by its text before (D609)."""
    before = draw(sales, sourced())
    sales.execute(RenameName(None, "Sales", "Deals"), author="ana")
    assert sales.model.chart_figure("c1") == before


def test_a_sheet_scoped_source_is_found_by_its_scope(sales):
    define(sales, "Local", "A1:B4", header=True, scope=SheetId(S1))
    figure = draw(sales, sourced(source="Local", scope=SheetId(S1)))
    assert [trace["name"] for trace in figure["data"]] == ["Units"]


def test_a_named_range_without_a_header_row_reads_its_first_row_as_data(sales):
    define(sales, "Raw", "A2:B4", header=False)
    figure = draw(sales, sourced(source="Raw"))
    assert figure["data"][0]["x"] == ["North", "South", "East"]


def test_a_source_survives_the_log_and_may_replace_a_range(sales):
    draw(sales, sourced())
    sales.execute(UpdateAsset("chart", "c1", sourced().to_data()), author="ana")
    again = reopen(sales)
    assert again.model.chart_figure("c1") == sales.model.chart_figure("c1")
    assert sales.model.charts_reading(SheetId(S1)) == []  # a name, not a sheet, is what it reads
