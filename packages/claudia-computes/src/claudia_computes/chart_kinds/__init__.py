"""The catalogue of chart kinds (E6.33, D1860): one module per kind, joined here in the order a person sees them.

A chart kind says everything anybody needs to know about it: what it is for and called, its channels, its options, the
axes it has, how it is coloured, what a file makes of it, sample data and how it is drawn.
The client builds its panel from :meth:`ChartKind.described` and has no code for a single kind; ``claudia-computes-io``
reads from :attr:`ChartKind.files` which format draws a kind itself.

base      ChartKind and what an entry is made of
columns   Columns: what the reader makes of a source
binder    bind: which column plays which role
bar       the bar chart
"""

from __future__ import annotations

from .bar import BAR
from .base import SPLIT_CHANNEL, AxisDef, ChannelDef, ChartKind, OptionDef, Traces
from .binder import SPLIT, Bound, Problem, bind
from .columns import Column, Columns, Pointer

#: Every chart kind, by its id, in the order the panel shows them.
CATALOGUE: dict[str, ChartKind] = {kind.id: kind for kind in (BAR,)}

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
    "Pointer",
    "Problem",
    "Traces",
    "bind",
]
