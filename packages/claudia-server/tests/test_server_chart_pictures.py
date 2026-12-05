"""Pictures of charts the window drew, sent with an export (E6.33 #607, D1942): a kind a format has no chart for goes
in as the picture; one nobody drew is left out and said; the fallback of Excel's newer charts is the picture. The
scenarios of ``chart-kinds-pie-histogram-box-heatmap.feature`` that need no page."""

import base64
import io
import struct
import zipfile
import zlib

import pytest
from test_server_computes import call, typed

from claudia_computes import AddSheet, WorkbookModel
from claudia_computes.testing import chart_definition
from claudia_core import Document, MemoryStore
from claudia_server.protocol import RequestError


def _ref(row: int, col: int) -> dict:
    return {"row": row, "col": col, "sheet": "s1", "row_abs": False, "col_abs": False}


def png(width: int = 2, height: int = 2) -> bytes:
    """A small, valid PNG of white pixels."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    rows = b"".join(b"\x00" + b"\xff\xff\xff" * width for _ in range(height))
    head = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")


PICTURE = base64.b64encode(png()).decode("ascii")


@pytest.fixture
def book():
    doc = Document(WorkbookModel(), store=MemoryStore())
    doc.execute(AddSheet("s1", "Sheet1"), author="ann")
    rows = [("Day", "Morning", "Noon"), ("Mon", "3", "8"), ("Tue", "4", "6"), ("Wed", "2", "9")]
    typed(doc, "s1", [(r, c, text) for r, line in enumerate(rows) for c, text in enumerate(line)])
    return doc


def chart(doc, kind: str) -> str:
    """A chart of ``kind`` of Sheet1!A1:C4 on the sheet; its object's id."""
    definition = chart_definition(kind, range={"first": _ref(0, 0), "last": _ref(3, 2)}, series_in="columns")
    place = {"sheet": "s1", "row": 6, "col": 1, "w": 480, "h": 300}
    return call(doc, "insert_chart", {"definition": definition, "show_as": "sheet", "name": kind, "place": place})[
        "object"
    ]


def export(doc, fmt: str, pictures: dict | None = None) -> tuple[dict[str, bytes], list[dict]]:
    params = {"format": fmt} | ({"chart_pictures": pictures} if pictures is not None else {})
    answer = call(doc, "export_office", params)
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(answer["data"]))) as file:
        parts = {name: file.read(name) for name in file.namelist()}
    return parts, [loss for loss in answer["losses"] if loss["kind"] == "chart"]


@pytest.mark.parametrize("fmt", ["xlsx", "ods"])
def test_a_heatmap_goes_in_as_the_picture_the_window_drew(book, fmt):
    heatmap = chart(book, "heatmap")
    parts, losses = export(book, fmt, {heatmap: PICTURE})
    assert png() in parts.values()
    assert [loss["detail"] for loss in losses] == ["picture"]


@pytest.mark.parametrize("fmt", ["xlsx", "ods"])
def test_an_export_with_no_window_has_no_picture_and_says_so(book, fmt):
    chart(book, "heatmap")
    parts, losses = export(book, fmt)
    assert png() not in parts.values()
    assert [loss["detail"] for loss in losses] == ["unseen"]


def test_a_box_chart_is_a_picture_in_ods_and_excels_own_in_xlsx(book):
    box = chart(book, "box")
    ods, _ = export(book, "ods", {box: PICTURE})
    assert png() in ods.values()
    xlsx, losses = export(book, "xlsx", {box: PICTURE})
    assert any(name.startswith("xl/charts/chartEx") for name in xlsx)
    assert [loss["detail"] for loss in losses] == ["newer"]  # (LibreOffice draws it as lines: D1941)


def test_libreoffice_is_shown_the_picture_in_place_of_excels_histogram(book):
    histogram = chart(book, "histogram")
    parts, _ = export(book, "xlsx", {histogram: PICTURE})
    drawing = next(data for name, data in parts.items() if name.startswith("xl/drawings/drawing"))
    assert b"mc:Fallback><xdr:pic" in drawing and png() in parts.values()
    plain, _ = export(book, "xlsx")
    drawn = next(data for name, data in plain.items() if name.startswith("xl/drawings/drawing"))
    assert b"isn't available in your version of Excel" in drawn


@pytest.mark.parametrize(
    ("pictures", "said"),
    [({"nothing": PICTURE}, "no chart"), ({"__chart__": base64.b64encode(b"GIF89a").decode()}, "PNG")],
    ids=["not a chart", "not a PNG"],
)
def test_a_picture_that_is_not_one_of_a_chart_is_refused(book, pictures, said):
    heatmap = chart(book, "heatmap")
    pictures = {heatmap if key == "__chart__" else key: value for key, value in pictures.items()}
    with pytest.raises(RequestError, match=said):
        call(book, "export_office", {"format": "ods", "chart_pictures": pictures})
