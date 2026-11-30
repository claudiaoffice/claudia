# E11.5: every public name and method is documented (creates first)

Branch `e11-5-api-documentation`. No decision id was needed: no behaviour or API changed.

## What was wrong

The Sphinx build fails on a broken reference, not on a name nobody wrote a line about. `docs/api/claudia_creates.rst`
lists its names one by one and had left out `SetSlideNotes`, `SetSlideTime`, `SlideNotesChanged`, `SlideTimeChanged`,
`FIRST_SLIDE`, `MAX_NOTES_LENGTH`, `MAX_SLIDE_SECONDS`, `BUILTIN_DIRECTORY`, `BOX`, `FORMAT` and four re-exported words
of a text box. The presentations section of `docs/server.md` named 13 methods; presentations answer 21 that not every app
answers.

## What changed

* `tests/test_api_documented.py` (written first, failing): every name in a package's `__all__` is on the package's page
  (or the package's `automodule` has `:members:`), for all 18 packages in `scripts/api_surface.py`. A first version listed
  8 packages with gaps (127 names); they are written now, under "Further names" on each page (computes: in
  `apps.rst`), generated from the docstrings and `#:` comments, grouped by defining module. Every method of presentations that
  not all three apps answer is named in `docs/server.md`, and those that are presentations' own are named in its
  presentations section. The method lists come from the generated protocol files (E11.7), not from the code.
* `docs/api/claudia_creates.rst`: a section "The plan of a talk", the constants, `builtin_styles`, the re-exported
  words of a text box and the shape constants.
* Two docstrings were reworded so the build stays clean (no API change): a `:meth:` and a `:mod:` role that pointed at
  something no page documents.
* `docs/server.md`: speaker notes and times, printing, the agenda, and lists/numbering/references in text boxes.

## Assumptions

* A name counts as documented when its word is on its package's page; this finds a missing name, not a wrong
  description.
* `claudia_creates.search` is not public (owner, 2026-11-30): it stays out of `__all__`.
* Names that have no docstring or `#:` comment appear with their value only; `ERROR_CODES` and `EVENTS` got a hand-written
  description because a `dict`'s own docstring breaks the build.

## Not run

The E2E journeys, the web client and desktop clients: nothing in them changed. Run: the Python tests named in the patch
notes, ruff, mypy, vulture on the new test, and `sphinx-build -W` on `docs`.
