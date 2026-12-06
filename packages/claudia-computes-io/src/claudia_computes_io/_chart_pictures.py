"""Charts that go into a file as pictures (E6.33 #607, D1942).

A kind a format has no chart for (a heatmap; a box in ods) is written as the picture the window drew of it: the chart
as the screen draws it, in light mode, a PNG at twice its size. The server draws no chart; the window sends the
pictures with the export (``export_office``'s ``chart_pictures``, by the object's id). A chart nobody drew is left out
and said (``chart``, ``unseen``). The picture is placed where the chart is, called by the chart's name and saying what
its description says.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from claudia_computes.chart_kinds import CATALOGUE

from ._charts import WrittenChart
from ._pictures import WrittenPicture

#: The bytes every PNG starts with: what the server takes as a picture of a chart.
PNG_HEAD = b"\x89PNG\r\n\x1a\n"


def drawn_as_pictures(
    charts: Sequence[WrittenChart], format_: str, pictures: Mapping[str, bytes] | None
) -> list[WrittenPicture]:
    """The pictures of the charts of ``charts`` that ``format_`` holds as pictures, of those the window drew."""
    found = []
    for chart in charts:
        if CATALOGUE[chart.spec.subplot.kind].files[format_] != "picture":
            continue
        data = (pictures or {}).get(chart.placed.obj.id)
        if data is not None and data.startswith(PNG_HEAD):
            found.append(WrittenPicture(chart.placed, f"chart:{chart.placed.obj.id}", "png", data))
    return found


def fallback_of(chart: WrittenChart, pictures: Mapping[str, bytes] | None) -> bytes | None:
    """The picture a program that cannot draw one of Excel's newer charts shows in its place (D1941), if the window drew
    one."""
    data = (pictures or {}).get(chart.placed.obj.id)
    return data if data is not None and data.startswith(PNG_HEAD) else None
