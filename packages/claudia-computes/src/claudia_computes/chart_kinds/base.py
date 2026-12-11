"""What an entry of the catalogue of chart kinds is made of (E6.33, D1860)."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Literal

from .binder import SPLIT, SPLIT_NAME, Bound, Problem
from .columns import Columns, ColumnType

#: What a file makes of a kind: a chart of that format, a bar chart of its counted bins (a histogram in ods, D1941),
#: or a picture of it (D1942).
FileForm = Literal["native", "bins", "picture"]
#: How the values of a leading channel lie along its axis: one step for each row (a bar), by time when they are dates
#: and else one step each (a line, an area), or by their values (a scatter chart).
Along = Literal["steps", "time", "value"]
#: What an option holds: yes or no, a number (``None``: the kind works it out), or the id of one of its choices.
type OptionValue = bool | float | str | None


@dataclass(frozen=True)
class ChannelDef:
    """A role columns of the source play in a chart. ``accepts`` are the types of column it takes; ``leads`` says the
    first column plays it unless another is chosen, whatever it holds (D207), or the first of a type it accepts when it
    takes no texts; ``missing`` what an empty, text or error cell does: it is drawn as 0, or left out; ``along`` how the
    values of a leading channel lie along their axis; ``same_as`` the channel of other kinds whose columns it takes over
    when a person changes the kind."""

    id: str
    name: str
    required: bool = True
    many: bool = False
    accepts: frozenset[ColumnType] = frozenset(("number", "date", "category"))
    leads: bool = False
    missing: Literal["zero", "gap"] = "zero"
    along: Along = "steps"
    same_as: str = ""
    #: How many columns it takes at most, of a channel of ``many``: the first of them automatically, and a chart of more
    #: chosen says :attr:`too_many` (a pie, D1940). ``0``: as many as there are.
    most: int = 0
    #: What the panel says when more than :attr:`most` columns are chosen, with ``{columns}`` their headers.
    too_many: str = ""


#: The channel every kind has beside its own (D1871): it is not filled unless somebody chooses a column for it.
SPLIT_CHANNEL = ChannelDef(SPLIT, SPLIT_NAME, required=False, accepts=frozenset(("category", "date", "number")))


@dataclass(frozen=True)
class OptionDef:
    """Something a person can set for a kind: yes or no, a number, or one of its ``choices`` (an id and the name a
    person reads, D1944). An option with an ``automatic`` rule is stored as ``None`` until a person sets it, and is then
    what the rule says of what is drawn (D1925), as an axis title follows its header (D1875); a number stored as
    ``None`` is one the kind works out itself (a histogram's bin width, D1940)."""

    id: str
    name: str
    default: OptionValue
    automatic: Callable[[Bound], bool] | None = None
    type: Literal["yes", "number", "choice"] = "yes"
    choices: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class AxisDef:
    """An axis that can have a title; ``channel`` is the one its automatic title is read off."""

    id: str
    name: str
    channel: str


@dataclass(frozen=True)
class Traces:
    """What a kind draws: Plotly's traces, and what it says in Plotly's layout beside the title and the legend.
    ``legend`` is whether there is anything for a legend to tell apart."""

    data: list[dict]
    layout: dict
    legend: bool
    #: What to say of how it was drawn, beside what the binder says.
    problems: tuple[Problem, ...] = ()


@dataclass(frozen=True)
class ChartKind:
    """One chart kind. Names are English templates marked with ``N_``; :meth:`described` translates them.

    The binder fills the channels (:func:`~claudia_computes.chart_kinds.binder.bind`); ``draw`` turns what it filled,
    the options and the axis titles into :class:`Traces`. ``colours`` is the job colour does in the kind; ``print_as``
    how it is put on paper; ``module`` the part of Plotly that draws it."""

    id: str
    purpose: str
    name: str
    channels: tuple[ChannelDef, ...]
    options: tuple[OptionDef, ...]
    axes: tuple[AxisDef, ...]
    colours: Literal["categorical", "sequential", "diverging"]
    files: Mapping[str, FileForm]
    print_as: Literal["svg", "raster"]
    module: str
    sample: Columns
    draw: Callable[[Bound, Mapping[str, OptionValue], Mapping[str, str]], Traces]
    #: What the panel says of a series whose name cell gives the colour an earlier one's gave, with the mark the kind
    #: tells it apart by (D1928), where ``{series}`` and ``{first}`` are their names.
    same_colour: str
    #: Whether a chart of the kind may be split (D1871); a pie and a heatmap are one picture each (D1944).
    splits: bool = True
    #: The formats a window draws a picture of the kind for, sent with the export (D1942): where the file holds it as a
    #: picture, and where it is one of Excel's newer charts, whose picture a program that cannot draw it shows (D1941).
    pictures: tuple[str, ...] = ()

    def defaults(self) -> dict[str, OptionValue]:
        """Every option at its default (``None``: automatic)."""
        return {option.id: option.default for option in self.options}

    def effective(self, options: Mapping[str, OptionValue], bound: Bound) -> dict[str, OptionValue]:
        """What each option is for what ``bound`` holds: an automatic one by its rule, a number left to the kind as
        ``None``."""
        found = {**self.defaults(), **options}
        return {option.id: _effective(option, found[option.id], bound) for option in self.options}

    def described(self, translated: Callable[[str], str] = str) -> dict:
        """What a client builds its panel from, with the words run through ``translated``."""
        return {
            "id": self.id,
            "purpose": translated(self.purpose),
            "name": translated(self.name),
            "channels": [
                {
                    "id": c.id,
                    "name": translated(c.name),
                    "required": c.required,
                    "many": c.many,
                    "accepts": sorted(c.accepts),
                    "same_as": c.same_as,
                }
                for c in (*self.channels, *((SPLIT_CHANNEL,) if self.splits else ()))
            ],
            "options": [
                {
                    "id": o.id,
                    "name": translated(o.name),
                    "default": o.default,
                    "type": o.type,
                    "choices": [{"id": id_, "name": translated(name)} for id_, name in o.choices],
                }
                for o in self.options
            ],
            "axes": [{"id": a.id, "name": translated(a.name)} for a in self.axes],
            "pictures": list(self.pictures),
        }


def _effective(option: OptionDef, value: OptionValue, bound: Bound) -> OptionValue:
    if value is None and option.automatic:
        return option.automatic(bound)
    return bool(value) if option.type == "yes" else value
