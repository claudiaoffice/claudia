"""A bar chart draws and exports exactly as before (E6.33, D1866): the figure, the xlsx and the ods of the charts of
``bar_cases``, and what comes back of the files, against recordings made before the catalogue of chart kinds.

A recording is replaced on purpose only, with ``CLAUDIA_RECORD_BARS=1``, in a commit that says why."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from bar_cases import CASES, a_workbook, said_by
from claudia_computes_io import ods_to_workbook, workbook_to_ods, workbook_to_xlsx, xlsx_to_workbook

from claudia_opc_io import read_parts

RECORDINGS = Path(__file__).parent / "recordings" / "bar"


def _back(model) -> list[dict]:
    return [said_by(spec) for spec in model.charts.values()]


def _as_it_is(case: str) -> dict:
    model = a_workbook(case)
    xlsx, ods = workbook_to_xlsx(model), workbook_to_ods(model)
    ods_parts = read_parts(ods)
    chart = next(name for name in sorted(ods_parts) if name.startswith("Object ") and name.endswith("content.xml"))
    return {
        "figure": model.chart_figure("c1"),
        "xlsx": read_parts(xlsx)["xl/charts/chart1.xml"].decode(),
        "xlsx_back": _back(xlsx_to_workbook(xlsx)),
        "ods": ods_parts[chart].decode(),
        "ods_back": _back(ods_to_workbook(ods)),
    }


@pytest.mark.must_not_break("E6.33")
@pytest.mark.parametrize("case", CASES)
def test_a_bar_chart_draws_and_exports_exactly_as_recorded(case):
    """The key risk of E6.33: charts people already have look different, or leave for a file differently."""
    path = RECORDINGS / f"{case}.json"
    now = json.loads(json.dumps(_as_it_is(case)))
    if os.environ.get("CLAUDIA_RECORD_BARS"):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(now, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    assert now == json.loads(path.read_text(encoding="utf-8"))


def test_every_recording_has_its_case():
    assert {path.stem for path in RECORDINGS.glob("*.json")} == set(CASES)


def test_a_bar_chart_along_dates_says_a_bar_of_each_day_under_the_day_as_the_cells_show_it():
    """Q25 (D1921): dates do not space bars by time in a file either, and are written as the sheet shows them. Without
    ``c:auto val="0"`` LibreOffice makes a time axis of the dates and writes their numbers under it; that it does not
    any more was seen in its pictures (an ods it always drew so). Its xlsx written again says neither, so it is no
    test of this."""
    from lxml import etree

    model = a_workbook("dates_as_categories")
    chart = etree.fromstring(read_parts(workbook_to_xlsx(model))["xl/charts/chart1.xml"])
    axis = chart.find(".//{*}catAx")
    assert chart.find(".//{*}dateAx") is None and axis.find("{*}auto").get("val") == "0"
    assert axis.find("{*}numFmt").get("formatCode") == "dd.mm.yyyy"
