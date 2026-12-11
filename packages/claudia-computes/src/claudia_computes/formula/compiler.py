"""From a tree to something fast to run.

``Compiler.compile`` turns each node into a Python closure once, when the formula is entered; evaluating is then
just calling closures. A chain such as ``a+b+c+...`` becomes one loop, not a closure nested as deep as the chain is
long. Numbers and text are constants (and arithmetic on constants is done at once). The operators are in
``operators``; ``IF``, the lookup functions and the other functions that need to see their arguments unevaluated or as
references are *forms* (``forms``); every other function comes from the registry of user functions.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING, Any

from ..functions.base import Deferred
from ..functions.range import Range
from ..functions.registry import FunctionRegistry
from ..names import Anchor, NamedRange, Names, Rect, select
from ..refs import SheetId
from ..spill import Matrix
from ..values import NAME, REF, SYNTAX, ErrorValue, FormulaError, Value
from . import operators
from .nodes import (
    Area,
    BadRef,
    Binary,
    Bool,
    Call,
    ErrorLit,
    Missing,
    Name,
    Node,
    Num,
    Paren,
    Percent,
    Ref,
    Str,
    TableRef,
    Unary,
)
from .scope import Scope

if TYPE_CHECKING:
    from .syntax import Formula

log = logging.getLogger("claudia_computes.calc")

Evaluator = Callable[[Scope], Any]


class Absent:
    """The value of an argument that was left out (``IF(A1,,2)``)."""

    def __repr__(self) -> str:
        return "MISSING"


MISSING = Absent()


def evaluate_formula(evaluate: Evaluator | None, formula: Formula, scope: Scope) -> Value:
    """What the whole ``formula`` gives where ``scope`` stands, ``evaluate`` being it compiled (``None``: it could not
    be): a value, or a ``Matrix`` of several cells; never a ``Range`` (a range is the one value it stands for here).
    A formula that ends in an error gives the error value; only a heavy call's :class:`Deferred` goes through."""
    if evaluate is None:
        return formula.error or ErrorValue(SYNTAX, "this is not a formula")
    try:
        value = evaluate(scope)
        if value.__class__ is Range:
            value = operators.single(value)
        elif value.__class__ is Matrix and value.height * value.width == 1:
            value = value.value_at(0, 0)  # (one cell is a value, not a result that fills cells)
    except Deferred:  # a heavy call, past its threshold: let it through, not an error (see calc.Round._calculate)
        raise
    except FormulaError as problem:
        return problem.value()
    except RecursionError:
        return ErrorValue(SYNTAX, "this formula is nested too deeply")
    except Exception:  # a bug in a function must not stop the document from being edited
        log.exception("calculating %s failed", formula.source)
        return ErrorValue(SYNTAX, "this formula failed: see the server's log")
    return 0 if value is None else value


def constant(value: object) -> Evaluator:
    def evaluate(_: Scope) -> object:
        return value

    evaluate.constant = (value,)  # type: ignore[attr-defined]
    return evaluate


def constant_of(evaluator: Evaluator) -> tuple[object] | None:
    """``(value,)`` when the evaluator always gives the same value, else ``None``."""
    return getattr(evaluator, "constant", None)


def failing(code: str, detail: str = "") -> Evaluator:
    """An evaluator that always ends in an error (a name that does not exist, a reference that broke)."""

    def evaluate(_: Scope) -> object:
        raise FormulaError(code, detail)

    return evaluate


class Binding:
    """What one formula is compiled for, and what compiling it finds out about the names in it.

    ``home`` is the sheet the formula is on and ``row`` the row of its cell when that is known (``Sales[@Units]``
    means the row of the formula). ``headers`` gives the text of the header cell of each column of a table.
    Compiling fills ``rects`` (the cells the names stood for, which the formula must be calculated after and again
    when they change), ``anchors`` (the ``SQL()`` cells whose results it reads) and ``mentions`` (every name text
    it uses, found or not: the formula is compiled again when what one of them means changes). ``header_texts`` keeps
    the header texts compiling asked for, by table: compiled with them again, elsewhere, the formula means the same
    (a formula computed off the document, D1884)."""

    def __init__(
        self,
        home: SheetId,
        row: int | None,
        names: Names,
        headers: Callable[[Rect], Sequence[str]],
    ):
        self.home = home
        self.row = row
        self.names = names
        self._headers = headers
        self.rects: list[Rect] = []
        self.anchors: list[Anchor] = []
        self.mentions: set[str] = set()
        self.header_texts: dict[Rect, tuple[str, ...]] = {}

    def headers(self, region: Rect) -> tuple[str, ...]:
        """The text of the header cell of each column of the table ``region``."""
        texts = self.header_texts[region] = tuple(self._headers(region))
        return texts


class Compiler:
    def __init__(self, registry: FunctionRegistry):
        self.registry = registry
        self.binding: Binding | None = None  # set by the calculator while it compiles a formula
        self.top_args: tuple[Node, ...] | None = None  # the arguments of the call that is the whole formula, if one
        self.local_names: set[str] = set()  # the names LET is binding while its arguments are compiled (casefolded)
        self._handlers: dict[type, Callable[[Any], Evaluator]] = {
            Num: self._literal,
            Str: self._literal,
            Bool: self._literal,
            ErrorLit: lambda node: failing(node.code),
            BadRef: lambda node: failing(REF, "a cell this formula used was deleted"),
            Name: self._name,
            TableRef: lambda node: self.reference(node.table, node.items, node.first, node.last, as_range=False),
            Missing: lambda node: constant(MISSING),
            Ref: lambda node: self.cell(node.ref.sheet, node.ref.row, node.ref.col),
            Area: self._area,
            Paren: lambda node: self.compile(node.inner),
            Unary: self._unary,
            Percent: lambda node: self.map(self.compile(node.operand), operators.PERCENT),
            Binary: self.chain,
            Call: lambda node: self.call(node.name, node.args),
        }

    def compile_bound(self, node: Node, binding: Binding) -> Evaluator:
        """An evaluator for the whole formula ``node``, compiled for ``binding`` (which compiling fills in)."""
        self.binding = binding
        self.top_args = node.args if isinstance(node, Call) else None
        try:
            return self.compile(node)
        finally:
            self.binding = None
            self.top_args = None

    # -- the nodes
    def compile(self, node: Node) -> Evaluator:
        """An evaluator that gives the node's value: a number, text, TRUE/FALSE, empty (``None``) or a ``Range``.
        It raises ``FormulaError`` when the node ends in an error."""
        try:
            handler = self._handlers[node.__class__]
        except KeyError:
            raise TypeError(node) from None
        return handler(node)

    @staticmethod
    def _literal(node: Any) -> Evaluator:
        return constant(node.value)

    def _name(self, node: Name) -> Evaluator:
        key = node.text.casefold()
        if key in self.local_names:
            return self.variable(key)
        return self.reference(node.text, (), None, None, as_range=False)

    @staticmethod
    def variable(key: str) -> Evaluator:
        """A name that ``LET`` gave a value: what it holds while the ``LET`` is being evaluated."""

        def evaluate(scope: Scope) -> object:
            return scope.variables[key]

        return evaluate

    def _area(self, node: Area) -> Evaluator:
        ref = node.ref
        return self.area(ref.sheet, ref.first.row, ref.first.col, ref.last.row, ref.last.col)

    def _unary(self, node: Unary) -> Evaluator:
        inner = self.compile(node.operand)
        return inner if node.op == "+" else self.map(inner, operators.NEGATE)

    def compile_range(self, node: Node) -> Evaluator:
        """An evaluator that gives a ``Range`` without reading the cells: for functions that need to know *where*
        (``ROW(A5)``, ``INDEX(A1:C3, 2, 2)``) and must not fail because the cell holds an error."""
        match node:
            case Ref(ref=ref):
                return self.area(ref.sheet, ref.row, ref.col, ref.row, ref.col)
            case Paren(inner=inside):
                return self.compile_range(inside)
            case Name(text=text) if text.casefold() not in self.local_names:
                return self.reference(text, (), None, None, as_range=True)
            case TableRef(table=table, items=items, first=first, last=last):
                return self.reference(table, items, first, last, as_range=True)
        inner = self.compile(node)

        def evaluate(scope: Scope) -> Range:
            value = inner(scope)
            if value.__class__ is Matrix:
                return value.as_range()
            if value.__class__ is not Range:
                return Range.of_value(value)
            return value

        return evaluate

    # -- names and tables
    def reference(
        self, text: str, items: tuple[str, ...], first: str | None, last: str | None, *, as_range: bool
    ) -> Evaluator:
        """What a name, or a part of a table, stands for: the cells it names right now. A name that is not defined
        is ``#NAME?``; a column or part the table does not have is ``#REF!``."""
        binding = self.binding
        if binding is None:
            return failing(NAME, f"there is nothing called {text!r}")
        binding.mentions.add(text.casefold())
        named = binding.names.resolve(binding.home, text)
        if named is None:
            return failing(NAME, f"there is nothing called {text!r}")
        if named.anchor is not None:  # (what a SQL() cell filled: where that is is only known while calculating)
            anchor = named.anchor
            binding.anchors.append(anchor)
            return self.result(anchor, text, items, first, last)
        assert named.range is not None
        region = self.rect_of(named)
        try:
            chosen = select(
                text,
                region,
                header=named.header,
                headers=binding.headers(region) if named.header else (),
                items=items,
                first=first,
                last=last,
                row=binding.row,
            )
        except FormulaError as problem:
            return failing(problem.code, problem.detail)
        binding.rects.append(chosen)
        sheet, row0, col0, row1, col1 = chosen
        where = None if sheet == binding.home else sheet
        if not as_range and (row0, col0) == (row1, col1):
            return self.cell(where, row0, col0)
        return self.area(where, row0, col0, row1, col1)

    @staticmethod
    def rect_of(named: NamedRange) -> Rect:
        area = named.range
        assert area is not None and area.sheet is not None
        return area.sheet, area.first.row, area.first.col, area.last.row, area.last.col

    @staticmethod
    def result(anchor: Anchor, text: str, items: tuple[str, ...], first: str | None, last: str | None) -> Evaluator:
        def evaluate(scope: Scope) -> Range:
            return scope.result_area(anchor, text, items, first, last)

        return evaluate

    # -- references
    @staticmethod
    def cell(sheet: SheetId | None, row: int, col: int) -> Evaluator:
        position = (row, col)
        if sheet is None:

            def home(scope: Scope) -> object:
                value = scope.grid.get(position)
                if value.__class__ is ErrorValue:
                    raise value.raised()
                return value

            return home

        def other(scope: Scope) -> object:
            value = scope.read(sheet, position)
            if value.__class__ is ErrorValue:
                raise value.raised()
            return value

        return other

    @staticmethod
    def area(sheet: SheetId | None, row0: int, col0: int, row1: int, col1: int) -> Evaluator:
        def evaluate(scope: Scope) -> Range:
            return scope.area(sheet, row0, col0, row1, col1)

        return evaluate

    # -- operators
    def map(self, inner: Evaluator, function: Callable[[Any], Any]) -> Evaluator:
        known = constant_of(inner)
        if known is not None:
            try:
                return constant(function(known[0]))
            except FormulaError:
                pass  # (it fails every time, but say so when the cell is evaluated, not when it is typed)

        def evaluate(scope: Scope) -> object:
            return function(inner(scope))

        return evaluate

    def chain(self, node: Binary) -> Evaluator:
        """``a op b op c ...`` as one evaluator: the operands in order, each combined with what came before."""
        spine: list[Binary] = []
        current: Node = node
        while isinstance(current, Binary):  # (a long chain leans to the left: walk it in a loop, not by recursion)
            spine.append(current)
            current = current.left
        first = self.compile(current)
        steps: list[tuple[Callable[[Any, Any], Any], Evaluator]] = [
            (operators.BINARY[binary.op], self.compile(binary.right)) for binary in reversed(spine)
        ]
        if len(steps) == 1:
            function, right = steps[0]
            return self.pair(first, function, right)

        def evaluate(scope: Scope) -> object:
            value = first(scope)
            for function, right in steps:
                value = function(value, right(scope))
            return value

        return evaluate

    @staticmethod
    def pair(left: Evaluator, function: Callable[[Any, Any], Any], right: Evaluator) -> Evaluator:
        known_left, known_right = constant_of(left), constant_of(right)
        if known_left is not None and known_right is not None:
            try:
                return constant(function(known_left[0], known_right[0]))
            except FormulaError:
                pass
        if known_right is not None:
            operand = known_right[0]

            def with_constant(scope: Scope) -> object:
                return function(left(scope), operand)

            return with_constant

        def evaluate(scope: Scope) -> object:
            return function(left(scope), right(scope))

        return evaluate

    # -- functions
    def call(self, name: str, args: tuple[Node, ...]) -> Evaluator:
        from .forms import FORMS  # (forms use the compiler, the compiler knows the table of forms)

        form = FORMS.get(name)
        if form is not None:
            return form(self, args)
        bound = self.registry.get(name)
        if bound is None:
            return failing(NAME, f"there is no function {name}")
        evaluators = [self.compile(arg) for arg in args]

        def evaluate(scope: Scope) -> object:
            return bound([None if (v := e(scope)) is MISSING else v for e in evaluators])

        return evaluate
