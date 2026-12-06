"""Line, area and scatter charts draw and export as recorded (E6.33 slice B, D1866, D1921): the figure, the xlsx and
the ods of the charts of ``kind_cases``, and what comes back of the files. A chart that a file cannot hold (split by a
column) records that there is none.

A recording is replaced on purpose only, with ``CLAUDIA_RECORD_KINDS=1``, in a commit that says why. What LibreOffice
draws of them is for a person to look at: ``scripts/chart_kinds_pictures.py``."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from claudia_computes_io import ods_to_workbook, workbook_to_ods, workbook_to_xlsx, xlsx_to_workbook
from kind_cases import CASES, COLOUR_CASES, a_workbook, said_by

from claudia_computes.chart_kinds import CATALOGUE
from claudia_opc_io import read_parts

RECORDINGS = Path(__file__).parent / "recordings"
ALL = [(kind, name) for kind, cases in CASES.items() for name in cases]
#: The cases of the colours of series (slice C), recorded in ``recordings/colours`` as ``<kind>-<case>``.
COLOURED = [(kind, name) for kind, cases in COLOUR_CASES.items() for name in cases]


def _recording(kind: str, name: str) -> Path:
    if name in CASES.get(kind, {}):
        return RECORDINGS / kind / f"{name}.json"
    return RECORDINGS / "colours" / f"{kind}-{name}.json"


def _back(model) -> list[dict]:
    return [said_by(spec) for spec in model.charts.values()]


def as_it_is(kind: str, name: str) -> dict:
    model = a_workbook(kind, name)
    xlsx, ods = workbook_to_xlsx(model), workbook_to_ods(model)
    xlsx_parts, ods_parts = read_parts(xlsx), read_parts(ods)
    chart = next((n for n in sorted(ods_parts) if n.startswith("Object ") and n.endswith("content.xml")), None)
    return {
        "figure": model.chart_figure("c1"),
        "xlsx": next(  # (a chart of the standard's, or one of Excel's newer charts: D1941)
            (
                xlsx_parts[part].decode()
                for part in ("xl/charts/chart1.xml", "xl/charts/chartEx1.xml")
                if part in xlsx_parts
            ),
            None,
        ),
        "xlsx_back": _back(xlsx_to_workbook(xlsx)),
        "ods": None if chart is None else ods_parts[chart].decode(),
        "ods_back": _back(ods_to_workbook(ods)),
    }


@pytest.mark.parametrize(("kind", "name"), ALL + COLOURED, ids=[f"{kind}-{name}" for kind, name in ALL + COLOURED])
def test_a_chart_draws_and_exports_exactly_as_recorded(kind, name):
    path = _recording(kind, name)
    now = json.loads(json.dumps(as_it_is(kind, name)))
    if os.environ.get("CLAUDIA_RECORD_KINDS"):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(now, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    assert now == json.loads(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("kind", CASES)
def test_every_recording_has_its_case(kind):
    assert {path.stem for path in (RECORDINGS / kind).glob("*.json")} == set(CASES[kind])


def test_every_colour_recording_has_its_case():
    assert {path.stem for path in (RECORDINGS / "colours").glob("*.json")} == {f"{k}-{n}" for k, n in COLOURED}


@pytest.mark.parametrize(("kind", "name"), ALL + COLOURED, ids=[f"{kind}-{name}" for kind, name in ALL + COLOURED])
def test_what_a_file_holds_comes_back_as_it_went(kind, name):
    recorded = as_it_is(kind, name)
    if recorded["xlsx"] is None and recorded["ods"] is None:
        assert recorded["xlsx_back"] == recorded["ods_back"] == []
        return
    went = said_by(a_workbook(kind, name).charts["c1"])
    if (kind, name) == ("scatter", "texts_left_out"):  # (what a file names is the cells drawn: Amount and Costs)
        went["cells"] = [10, 8, 13, 9]
    if kind == "scatter" and (kind, name) in COLOURED:  # (likewise: the months are no X, the first numbers are)
        went["cells"][1] += 1
    for format_ in ("xlsx", "ods"):
        back = recorded[f"{format_}_back"]
        if CATALOGUE[kind].files[format_] != "native":  # (a bar chart of the bins, a picture: not the chart, D1941)
            assert back == [], format_
            continue
        if kind == "histogram" and format_ == "xlsx":  # (Excel's histogram counts: the export says so, shown-as)
            assert back == [{**went, "options": {**went["options"], "show_as": "count"}}]
            continue
        assert back == [went], format_
