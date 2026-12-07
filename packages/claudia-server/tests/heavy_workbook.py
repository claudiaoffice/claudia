"""A workbook that knows a heavy function of its own, for the tests of heavy jobs with document processes (E3.15 S5,
#709): in a module of its own so that the forkserver, a document process and its worker all find it by name."""

import time
from pathlib import Path

from claudia_computes import WorkbookModel
from claudia_computes.functions.base import Example, UserFunction
from claudia_computes.functions.builtin import builtin_registry
from claudia_computes.functions.range import Range


class WAIT_HEAVY(UserFunction):  # noqa: N801 - a function's name, as a person types it
    description = "Counts the cells of a range, once the file named by its second argument exists"
    examples = (Example('=WAIT_HEAVY(A1:A1, "")', 1),)
    heavy = True

    def call(self, values: Range, gate: str) -> int:
        deadline = time.monotonic() + 60
        while gate and not Path(gate).exists() and time.monotonic() < deadline:
            time.sleep(0.01)  # a person's slow function, as long as the test wants: the pace of a poll
        return len(list(values.present()))


_functions = builtin_registry()
_functions.register(WAIT_HEAVY)


class HeavyWorkbook(WorkbookModel):
    """A workbook whose functions include ``WAIT_HEAVY``."""

    def __init__(self, functions=None, styles=None, palette=None):  # noqa: ANN001 - as WorkbookModel's
        super().__init__(functions or _functions, styles=styles, palette=palette)
