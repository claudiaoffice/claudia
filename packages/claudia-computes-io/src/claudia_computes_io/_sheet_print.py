"""What an xlsx or ods file holds of how each sheet is printed (D1004, CODE-176).

Both formats keep a sheet's orientation, its scale (a percentage, or fit to so many pages across and down), the order
its pages run in, the rows and columns repeated on every page, and whether gridlines and the row and column headings
are printed. Purpose tints (D1007), the sheet's name in the footer (D1006), leaving the floating objects out and
keeping empty pages are claudia's own: a file is written without them, and an export says so when they are not as a
sheet nobody set up has them.

A file that says nothing of a sheet's printing beyond the format's defaults (portrait, 100 %, down then across, no
repeated lines, no gridlines, no headings) comes in as a sheet nobody set up, which prints fit to width (D1002): files
written by LibreOffice say ``scale="100"`` of every sheet, and claudia's default is to never cut a table's columns. So
a sheet set up to print at 100 % and nothing else does not come back as it was, and an export says so too.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import fields, replace

from claudia_computes import SheetPrintSetup
from claudia_computes.printing import DEFAULT_SHEET_PRINT

#: The parts of a setup that both formats hold.
HELD = ("orientation", "scale", "percent", "order", "repeat_rows", "repeat_cols", "gridlines", "headings")
#: What a file says of a sheet it says nothing of: the formats' defaults.
_PLAIN = {name: getattr(DEFAULT_SHEET_PRINT, name) for name in HELD} | {"scale": "percent"}


def held_of(setup: SheetPrintSetup) -> SheetPrintSetup:
    """What a file holds of ``setup``, with the defaults for the rest."""
    return replace(DEFAULT_SHEET_PRINT, **{name: getattr(setup, name) for name in HELD})


def read_setup(said: Mapping[str, object]) -> SheetPrintSetup | None:
    """The setup a file says of a sheet, from the parts of :data:`HELD` it says (the rest are the format's defaults),
    or ``None`` when it says nothing beyond those: the sheet comes in as nobody set it up."""
    found = {**_PLAIN, **said}
    if found == _PLAIN:
        return None
    return held_of(replace(DEFAULT_SHEET_PRINT, **found))


def unheld(setups: Mapping[str, SheetPrintSetup]) -> dict[str, dict[str, object]]:
    """What a file cannot give back of the sheets' setups, by sheet: each part that differs from what an import of the
    file reads (only the sheets that have any)."""
    found = {sheet: _not_back(setup) for sheet, setup in setups.items()}
    return {sheet: parts for sheet, parts in found.items() if parts}


def _not_back(setup: SheetPrintSetup) -> dict[str, object]:
    held = held_of(setup)
    back = read_setup({name: getattr(held, name) for name in HELD}) or DEFAULT_SHEET_PRINT
    return {
        each.name: getattr(setup, each.name)
        for each in fields(setup)
        if getattr(setup, each.name) != getattr(back, each.name)
    }
