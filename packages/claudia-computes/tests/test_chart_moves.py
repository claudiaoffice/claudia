"""What a chart reads after a structural edit (D1874), by the cases that ``web/tests/chart-moves.test.ts`` has too: the
chart panel moves a chart that is open in it as the document is moved."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from claudia_computes import CellRef, DeleteCols, DeleteRows, InsertCols, InsertRows, RangeRef, SheetId
from claudia_computes.charts import moved, moved_in
from claudia_computes.names import id_of
from claudia_computes.testing import a_chart

CASES = json.loads((Path(__file__).parent / "chart_move_cases.json").read_text(encoding="utf-8"))["cases"]
EDITS = {
    ("row", True): InsertRows,
    ("row", False): DeleteRows,
    ("col", True): InsertCols,
    ("col", False): DeleteCols,
}


def cells(corners: list[int]) -> RangeRef:
    sheet = SheetId("s1")
    return RangeRef(CellRef(corners[0], corners[1], sheet), CellRef(corners[2], corners[3], sheet))


@pytest.mark.parametrize("case", CASES, ids=[case["name"] for case in CASES])
def test_what_a_chart_reads_follows(case):
    area = cells(case["cells"])
    where = {"source": "Sales"} if case.get("named") else {"range": area}
    channels = {key: tuple(pointers) for key, pointers in case.get("channels", {}).items()}
    spec = a_chart("c1", series_in="rows" if case.get("rows") else "columns", channels=channels, **where)
    axis, insert, at, count = case["edit"]
    edit = EDITS[axis, insert](SheetId(case.get("sheet", "s1")), at, count)
    if case.get("named"):
        after = moved_in(spec, id_of(None, "Sales"), edit, area, area.adjusted(edit, SheetId("s1")))
        assert moved(spec, edit) == spec
    else:
        after = moved(spec, edit)
        assert after.subplot.source.range == (None if case["after"] is None else cells(case["after"]))
    expected = case.get("channels_after", case.get("channels", {}))
    assert {key: list(pointers) for key, pointers in after.subplot.channels.items()} == expected
