"""The catalogue of chart kinds (E6.33, D1860): one module per kind, joined here in the order a person sees them.

A chart kind says everything anybody needs to know about it: what it is for and called, its channels, its options, the
axes it has, how it is coloured, what a file makes of it, sample data and how it is drawn.
The client builds its panel from :meth:`ChartKind.described` and has no code for a single kind; ``claudia-computes-io``
reads from :attr:`ChartKind.files` which format draws a kind itself.

base      ChartKind and what an entry is made of
columns   Columns: what the reader makes of a source
binder    bind: which column plays which role
along     what line, area and scatter share
bar       the bar chart
line      the line chart
area      the area chart
scatter   the scatter chart
pie       the pie chart
histogram the histogram
box       the box chart
heatmap   the heatmap
"""

from __future__ import annotations

from .area import AREA
from .bar import BAR
from .base import SPLIT_CHANNEL, AxisDef, ChannelDef, ChartKind, OptionDef, OptionValue, Traces
from .binder import SPLIT, Bound, Problem, bind
from .box import BOX
from .columns import Column, Columns, Pointer
from .heatmap import HEATMAP
from .histogram import HISTOGRAM
from .line import LINE
from .pie import PIE
from .scatter import SCATTER

#: Every chart kind, by its id, in the order the panel shows them.
CATALOGUE: dict[str, ChartKind] = {kind.id: kind for kind in (BAR, LINE, AREA, SCATTER, PIE, HISTOGRAM, BOX, HEATMAP)}

__all__ = [
    "CATALOGUE",
    "SPLIT",
    "SPLIT_CHANNEL",
    "AxisDef",
    "Bound",
    "ChannelDef",
    "ChartKind",
    "Column",
    "Columns",
    "OptionDef",
    "OptionValue",
    "Pointer",
    "Problem",
    "Traces",
    "bind",
]
