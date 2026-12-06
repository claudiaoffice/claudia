"""User-defined functions: how a function written in Python becomes a function in formulas.

A function is a subclass of ``UserFunction``::

    class SQUARE(UserFunction):
        description = "A number times itself"
        examples = (Example("=SQUARE(4)", 16),)

        def call(self, x: float) -> float:
            return x * x

and a cell can then say ``=SQUARE(A1)``. The contract:

``name``         what formulas call it; the class name unless ``name = "..."`` is set. Upper case in the end, letters,
                 digits, underscore and dot, starting with a letter. The names of the core's own functions (``IF``,
                 ``XLOOKUP`` ...) cannot be taken.
``call(*args)``  does the work. The signature says how many arguments a formula may pass: ``call(self, a, b=1)`` takes
                 one or two, ``call(self, *xs)`` any number. Annotations say what each argument should be and the
                 formula's value is converted for you:

                   float       a number; an empty cell is 0.0; text is ``#VALUE!``
                   int         a number cut at the decimal point; an empty cell is 0
                   bool        TRUE or FALSE; a number is TRUE unless it is 0
                   str         any value as text; an empty cell is ""
                   Range       the cells of ``A1:C5`` (a single value arrives as a range of one cell)
                   X | None    like X, but an empty cell arrives as None
                   (none)      the value as it is: int, float, bool, str, None or a Range

                 A function that takes a ``Range`` reads only the cells that hold something (``range.numbers()``,
                 ``range.present()``), so ``SUM(A:A)`` costs what the column holds, not a million rows.
return           an int, float, bool, text, a ``Range`` or a ``Matrix`` (several cells that spill). Anything else
                 (``None`` too) is ``#VALUE!``.
errors           ``raise FunctionError("#NUM!", "why")`` for an Excel-style code with a reason; ``ZeroDivisionError`` is
                 ``#DIV/0!``, ``ValueError`` and ``OverflowError`` are ``#NUM!``, ``TypeError`` is ``#VALUE!``, any
                 other exception is ``#ERROR!`` (the traceback goes to the log).
``description``  one line: what it does. Required, as the tooltip is made from it (``get_tooltip``).
``examples``     at least one ``Example``: formulas with the result they give. They are the help topic's worked example
                 (``get_help``) and they are run as tests when the function is loaded, so help cannot go stale.
``heavy``        ``True`` if ``call`` can be slow enough to matter (E3.5, D37, D1314): everything on this server runs
                 on the one thread every document shares, so a slow call must not run there. Default ``False``.
``heavy_above``  with ``heavy = True``: defer only once a ``Range`` argument holds more than this many present cells
                 (not the nominal rectangle: ``A1:A1000000`` with two cells filled counts as two). ``None`` (the
                 default): defer every call, regardless of its arguments -- for a function whose cost is not driven
                 by range size (a fixed-size simulation, say). The author is in the best position to judge this, the
                 same way they already judge each argument's type.

A heavy call is never run here: :meth:`Bound.__call__` raises :class:`Deferred` with the call to make instead of
making it, so a whole formula can be hinted off the event loop to run elsewhere (D1314) and the result reconciled
when it comes back, the way D37 specified without building: on a copy of the inputs, discarded if they changed
before an answer came back.

The function must be **pure**: the same arguments, the same result, nothing else read. Results are recalculated from
the document alone, by the server, whenever an input changes. This matters doubly for a heavy function: it may be
called again, on the same arguments, after already starting once (the first call's result discarded as stale), and
it may run in a different process than the one that decided to call it.

Functions are trusted code: they run inside the server with all its privileges and are installed by whoever runs
the server, never taken from a document or from a network connection.
"""

from __future__ import annotations

import copy
import inspect
import logging
import math
import numbers
import types
import typing
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field

from ..spill import Matrix
from ..values import NUM, SYNTAX, VALUE, ErrorValue, FormulaError, Value, fits_int, format_value
from .range import Range

log = logging.getLogger("claudia_computes.functions")


class FunctionError(FormulaError):
    """Raise this from ``call`` to make the cell show an error code and say why."""

    def __init__(self, code: str = VALUE, message: str = ""):
        super().__init__(code, message)


@dataclass(frozen=True)
class Example:
    """A formula with the result it gives. ``cells`` are the cells it reads, by address (``{"A1": 1, "A2": 2}``)."""

    formula: str
    result: Value
    cells: Mapping[str, Value] = field(default_factory=dict)
    note: str = ""


class UserFunction:
    """The base of every function a user writes. See the module documentation."""

    name: str | None = None
    description: str = ""
    examples: tuple[Example, ...] = ()
    heavy: bool = False
    heavy_above: int | None = None

    def call(self, *args):
        raise NotImplementedError(f"{type(self).__name__} must define call()")


class Deferred(Exception):
    """Raised by :meth:`Bound.__call__` instead of running a heavy call: ``bound`` and ``call_args`` are exactly
    what would have been passed to ``bound.invoke`` -- the already-converted arguments, ready to run elsewhere.

    Named ``call_args``, not ``args``: :class:`Exception` already owns ``args`` (a ``tuple``, set by ``super()``
    above), and shadowing it with this ``list`` is a type mismatch, not just a style choice.

    Not a :class:`FormulaError`: a deferral is not a formula mistake, and must reach the caller (``calc.py``)
    undisturbed by anything that only expects to catch formula errors."""

    def __init__(self, bound: Bound, call_args: list):
        super().__init__(f"{bound.name} deferred: heavy, and over its threshold")
        self.bound = bound
        self.call_args = call_args


@dataclass(frozen=True, slots=True)
class _Param:
    name: str
    kind: str  # float int bool str range any
    nullable: bool = False
    variadic: bool = False
    has_default: bool = False


_KINDS = {bool: "bool", float: "float", int: "int", str: "str", Range: "range"}


def _kind_of(annotation: object) -> tuple[str, bool]:
    nullable = False
    if typing.get_origin(annotation) in (typing.Union, types.UnionType):
        members = [a for a in typing.get_args(annotation) if a is not type(None)]
        nullable = len(members) != len(typing.get_args(annotation))
        if len(members) != 1:
            raise ValueError(f"unsupported annotation {annotation!r}")
        annotation = members[0]
    if annotation is inspect.Parameter.empty or annotation is typing.Any or annotation is object:
        return "any", nullable
    if annotation in _KINDS:
        return _KINDS[annotation], nullable
    raise ValueError(f"unsupported annotation {annotation!r} (use float, int, bool, str, Range or X | None)")


def _params_of(call: typing.Callable) -> list[_Param]:
    try:
        hints = typing.get_type_hints(call)
    except Exception as exc:  # names in string annotations that cannot be resolved
        raise ValueError(f"cannot read the annotations of call(): {exc}") from None
    out: list[_Param] = []
    for p in inspect.signature(call).parameters.values():
        if p.kind is p.VAR_KEYWORD:
            continue
        if p.kind is p.KEYWORD_ONLY:
            if p.default is p.empty:
                raise ValueError(
                    f"call() has the keyword-only argument {p.name!r} without default: "
                    "formulas pass arguments by position"
                )
            continue
        kind, nullable = _kind_of(hints.get(p.name, inspect.Parameter.empty))
        out.append(_Param(p.name, kind, nullable, p.kind is p.VAR_POSITIONAL, p.default is not p.empty))
    for index, param in enumerate(out):
        if param.variadic and index != len(out) - 1:
            raise ValueError("call(): *args must come last")
    return out


def _convert(param: _Param, value: Value | Range):
    """One argument of the formula -> what ``call`` should get (``FormulaError`` when it cannot be)."""
    if value.__class__ is Matrix:  # (the result of SORT, SEQUENCE ...: its values are cells to the function)
        value = value.as_range()
    if param.kind == "any":
        return value
    if param.kind == "range":
        return value if isinstance(value, Range) else Range.of_value(value)
    if isinstance(value, Range):
        if len(value) != 1:
            raise FormulaError(VALUE, f"{param.name}: a range was given where one value is needed")
        value = value.at(0, 0)  # (a range of one cell is that cell)
        if isinstance(value, ErrorValue):
            raise value.raised()
    if value is None:
        if param.nullable:
            return None
        return {"float": 0.0, "int": 0, "bool": False, "str": ""}[param.kind]
    if param.kind in ("float", "int"):
        return _as_number(param, value)
    if param.kind == "bool":
        return _as_bool(param, value)
    return format_value(value)  # "str"


def _as_number(param: _Param, value: Value):
    if not isinstance(value, (int, float)):  # (TRUE and FALSE are the numbers 1 and 0 here, as in arithmetic)
        raise FormulaError(VALUE, f"{param.name} must be a number")
    if param.kind == "float":
        return float(value)
    try:
        return int(value)
    except (OverflowError, ValueError):
        raise FormulaError(NUM) from None


def _as_bool(param: _Param, value: Value) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    raise FormulaError(VALUE, f"{param.name} must be TRUE or FALSE")


def _result(value: object) -> Value | Range | Matrix:
    """What ``call`` returned -> a cell value (``FunctionError`` if it is not one)."""
    if isinstance(value, bool | str | Range | Matrix):
        return value
    if isinstance(value, numbers.Integral):
        whole = int(value)
        return whole if fits_int(whole) else float(whole)
    if isinstance(value, numbers.Real):
        number = float(value)
        if not math.isfinite(number):
            raise FunctionError(NUM, "returned a number that is not finite")
        return number
    if isinstance(value, ErrorValue):
        raise value.raised()
    what = "None (is there a return?)" if value is None else type(value).__name__
    raise FunctionError(VALUE, f"returned {what}, which is not a number, text or range")


Translate = Callable[[str], str]
GIVES = "{formula}  gives  {result}"  # the two wordings of a worked example, for translators too
GIVES_WITH = "{formula}  gives  {result}  (with {given})"


def _same(text: str) -> str:
    return text


def example_lines(examples: Iterable[Example], translate: Translate = _same) -> list[str]:
    """The worked examples of a function as lines of help text: the formula, what it gives and the cells it reads,
    and the example's own note, with the words said by ``translate`` (the identity gives the English text)."""
    lines = []
    for example in examples:
        given = ", ".join(f"{address} = {format_value(value)}" for address, value in example.cells.items())
        template = GIVES_WITH if given else GIVES
        lines.append(
            translate(template).format(formula=example.formula, result=format_value(example.result), given=given)
        )
        if example.note:
            lines.append(f"  {translate(example.note)}")
    return lines


class Bound:
    """A ``UserFunction`` as the evaluator calls it: ``bound(arguments)`` with the formula's evaluated arguments."""

    def __init__(self, instance: UserFunction, name: str):
        self.instance = instance
        self.name = name
        self.params = _params_of(instance.call)
        self.min_args = sum(1 for p in self.params if not p.has_default and not p.variadic)
        self.max_args = None if any(p.variadic for p in self.params) else len(self.params)
        self.description = (instance.description or "").strip()
        self.examples = tuple(instance.examples)
        self.heavy = bool(instance.heavy)
        self.heavy_above = instance.heavy_above

    @property
    def signature(self) -> str:
        """``NAME(a, b?, *rest)``: optional arguments are marked with a question mark."""
        parts = [("*" if p.variadic else "") + p.name + ("?" if p.has_default else "") for p in self.params]
        return f"{self.name}({', '.join(parts)})"

    def get_tooltip(self, translate: Translate = _same) -> str:
        """One line for a tooltip: the signature and what the function does. ``translate`` says the description in
        another language (the package carries no catalog: whoever has one passes it in)."""
        custom = getattr(self.instance, "get_tooltip", None)
        return custom() if callable(custom) else f"{self.signature}: {translate(self.description)}"

    def get_help(self, translate: Translate = _same) -> str:
        """The help topic as plain text: what it does and the worked examples, in the language ``translate`` says."""
        custom = getattr(self.instance, "get_help", None)
        if callable(custom):
            return custom()
        return "\n".join([self.get_tooltip(translate), "", *example_lines(self.examples, translate)])

    def __call__(self, args: list):
        """Convert ``args`` and run the call -- or, if it is heavy and over its threshold, raise :class:`Deferred`
        with the call to make instead (``calc.py`` catches it; nothing here knows about pools or the event loop)."""
        converted = self.convert_args(args)
        if self.heavy and self.is_heavy_for(converted):
            raise Deferred(self, converted)
        return self.invoke(converted)

    def inline(self) -> Bound:
        """This function, never deferring: where a heavy formula is computed off the document, its heavy calls are run
        there and then (D1884)."""
        twin = copy.copy(self)
        twin.heavy = False
        return twin

    def convert_args(self, args: list) -> list:
        """The formula's evaluated arguments, converted to what ``call`` declares -- everything ``invoke`` needs,
        computed before deciding whether this call is heavy."""
        if len(args) < self.min_args or (self.max_args is not None and len(args) > self.max_args):
            raise FormulaError(VALUE, f"{self.name} takes {self._arity()} arguments, not {len(args)}")
        params = self.params
        last = len(params) - 1
        return [_convert(params[min(i, last)], arg) for i, arg in enumerate(args)]

    def is_heavy_for(self, converted: list) -> bool:
        """Whether *this* call (already-converted arguments) should defer, given ``heavy`` and ``heavy_above``.

        ``heavy_above`` counts the present cells of every ``Range`` argument combined -- a sparse million-row range
        with two cells filled costs what two cells cost, not what a million rows would. A call with no ``Range``
        argument at all is heavy whenever ``heavy`` is set and ``heavy_above`` is ``None`` (its cost cannot be read
        off its arguments, so the author's blanket declaration is all there is to go on)."""
        if self.heavy_above is None:
            return True
        size = sum(sum(1 for _ in arg.present()) for arg in converted if isinstance(arg, Range))
        return size > self.heavy_above

    def invoke(self, converted: list) -> Value | Range | Matrix:
        """Actually run the call on already-converted arguments -- the part that may be slow, and that a heavy
        call's worker runs instead of running it here."""
        try:
            return _result(self.instance.call(*converted))
        except FormulaError:
            raise
        except ZeroDivisionError:
            raise FormulaError("#DIV/0!") from None
        except (ValueError, OverflowError):
            raise FormulaError(NUM) from None
        except TypeError:
            raise FormulaError(VALUE) from None
        except Exception:
            log.exception("function %s failed", self.name)
            raise FormulaError(SYNTAX, f"{self.name} failed: see the server's log") from None

    def _arity(self) -> str:
        if self.max_args is None:
            return f"at least {self.min_args}"
        return str(self.min_args) if self.min_args == self.max_args else f"{self.min_args} to {self.max_args}"
