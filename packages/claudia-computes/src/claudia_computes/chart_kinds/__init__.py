"""The catalogue of chart kinds (E6.33, D1860): one module per kind, joined here in the order a person sees them.

A chart kind says everything anybody needs to know about it: what it is for and called, its channels, its options, the
axes it has, how it is coloured, what a file makes of it, sample data, how its cells are read and how they are drawn.
The client builds its panel from :meth:`ChartKind.described` and has no code for a single kind; ``claudia-computes-io``
reads from :attr:`ChartKind.files` which format draws a kind itself.

base      ChartKind and what an entry is made of
data      SeriesData and how a range is read into it
bar       the bar chart
"""

from __future__ import annotations

from .bar import BAR
from .base import AxisDef, ChannelDef, ChartKind, OptionDef, Traces
from .data import ChartSeries, SeriesData

#: Every chart kind, by its id, in the order the panel shows them.
CATALOGUE: dict[str, ChartKind] = {kind.id: kind for kind in (BAR,)}

__all__ = ["CATALOGUE", "AxisDef", "ChannelDef", "ChartKind", "ChartSeries", "OptionDef", "SeriesData", "Traces"]
