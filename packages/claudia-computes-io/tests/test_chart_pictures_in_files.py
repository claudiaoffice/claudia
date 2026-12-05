"""Charts that go into a file as the window's picture come back as pictures (E6.33 #607, D1941, D1942): a heatmap in
xlsx and ods, a box chart in ods. A histogram in ods holds its own numbers and comes back as no chart."""

from __future__ import annotations

import struct
import zlib

import pytest
from claudia_computes_io import ods_to_workbook, workbook_to_ods, workbook_to_xlsx, xlsx_to_workbook
from kind_cases import a_workbook

FORMATS = {"xlsx": (workbook_to_xlsx, xlsx_to_workbook), "ods": (workbook_to_ods, ods_to_workbook)}


def png(width: int = 96, height: int = 60) -> bytes:
    """A white PNG as the window draws a chart of 480 by 300: the same proportions."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    head = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    pixels = zlib.compress(b"".join(b"\x00" + b"\xff\xff\xff" * width for _ in range(height)))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", pixels) + chunk(b"IEND", b"")


@pytest.mark.parametrize(
    ("kind", "name", "format_"),
    [("heatmap", "a_table", "xlsx"), ("heatmap", "a_table", "ods"), ("box", "by_group", "ods")],
)
def test_a_chart_that_went_as_a_picture_comes_back_as_a_picture(kind, name, format_):
    write, read = FORMATS[format_]
    model = a_workbook(kind, name)
    back = read(write(model, chart_pictures={"o1": png()}))
    assert not back.charts
    (picture,) = [obj for obj in back.objects.values() if obj.body.kind == "image"]
    assert (picture.body.w, picture.body.h) == (model.objects["o1"].body.w, model.objects["o1"].body.h)


def test_a_histogram_from_ods_comes_back_as_no_chart():
    back = ods_to_workbook(workbook_to_ods(a_workbook("histogram", "automatic_bins")))
    assert not back.charts and not back.objects
