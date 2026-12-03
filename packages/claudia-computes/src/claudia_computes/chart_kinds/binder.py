"""The binder (E6.33, D1870): which column of a source plays which role in a chart. Pure, with one way in, :func:`bind`;
what a channel takes and what a missing value does are the kind's declarations."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from .columns import Column, Columns, Pointer

if TYPE_CHECKING:
    from .base import ChannelDef, ChartKind

#: What a definition says of its channels: for each the columns it points to; a channel that is not in it is automatic.
type Channels = Mapping[str, tuple[Pointer | None, ...]]


@dataclass(frozen=True)
class BoundSeries:
    """One series: its name, the column it is of, and its values as the channel's rule for missing ones leaves them."""

    name: str
    column: Column
    values: tuple[float | None, ...]


@dataclass(frozen=True)
class Bound:
    """A kind's channels filled. ``series`` are over ``categories``."""

    channels: Mapping[str, tuple[Column, ...]] = field(default_factory=dict)
    categories: tuple[str, ...] = ()
    series: tuple[BoundSeries, ...] = ()
    left_out: tuple[Column, ...] = ()
    #: Whether the categories are words as they stand, dates among them, which nobody may read as numbers again.
    dated: bool = False


def bind(kind: ChartKind, columns: Columns, channels: Channels) -> Bound:
    """The channels of ``kind`` filled from ``columns``: as ``channels`` says, else automatically."""
    filled = {channel.id: _chosen(channel, columns, channels) for channel in kind.channels}
    for channel in kind.channels:
        if channel.id not in channels:
            filled[channel.id] = _automatic(channel, columns, _used(filled))
    used = _used(filled)
    leading = next((filled[c.id] for c in kind.channels if c.leads), ())
    return Bound(
        channels=filled,
        categories=tuple(_category(leading, index) for index in range(len(columns))),
        series=tuple(_series(kind, filled)),
        left_out=tuple(column for column in columns.columns if column not in used),
        dated=bool(leading) and leading[0].type == "date",
    )


def _used(filled: Mapping[str, tuple[Column, ...]]) -> set[Column]:
    return {column for columns in filled.values() for column in columns}


def _chosen(channel: ChannelDef, columns: Columns, channels: Channels) -> tuple[Column, ...]:
    """The columns a channel points to, in the order of the source, whichever way they were chosen."""
    found = {columns.at(pointer) for pointer in channels.get(channel.id, ())}
    return tuple(column for column in columns.columns if column in found)


def _automatic(channel: ChannelDef, columns: Columns, used: set[Column]) -> tuple[Column, ...]:
    """The first column gives the categories whatever it holds (D207); a channel of many columns takes the others."""
    if channel.leads:
        return columns.columns[:1] if columns.leads else ()
    return tuple(column for column in columns.columns if column not in used) if channel.many else ()


def _category(leading: tuple[Column, ...], index: int) -> str:
    return (leading[0].text_at(index) if leading else None) or str(index + 1)


def _series(kind: ChartKind, filled: Mapping[str, tuple[Column, ...]]) -> Iterable[BoundSeries]:
    drawn = [(channel, column) for channel in kind.channels if channel.many for column in filled[channel.id]]
    for number, (channel, column) in enumerate(drawn, start=1):
        values = tuple(_missing(channel, column.number_at(i)) for i in range(len(column.values)))
        yield BoundSeries(column.header or f"Series {number}", column, values)


def _missing(channel: ChannelDef, value: float | None) -> float | None:
    return 0.0 if value is None and channel.missing == "zero" else value
