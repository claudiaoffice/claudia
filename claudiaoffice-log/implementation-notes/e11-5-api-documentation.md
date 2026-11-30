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
  (or the package's `automodule` has `:members:`), for the 10 packages that pass today; the other 8 are in `KNOWN_GAPS`
  and a package that is complete but still listed fails, so the list only shrinks. Every method of presentations that
  not all three apps answer is named in `docs/server.md`, and those that are presentations' own are named in its
  presentations section. The method lists come from the generated protocol files (E11.7), not from the code.
* `docs/api/claudia_creates.rst`: a section "The plan of a talk", the constants, `builtin_styles`, the re-exported
  words of a text box and the shape constants.
* `docs/server.md`: speaker notes and times, printing, the agenda, and lists/numbering/references in text boxes.

## Assumptions

* A name counts as documented when its word is on its package's page; this finds a missing name, not a wrong
  description.
* `claudia_creates.search` is left out of `__all__`; making it public is the owner's decision.

## Not run

The E2E journeys, the web client and desktop clients: nothing in them changed. Run: the Python tests named in the patch
notes, ruff, mypy, vulture on the new test, and `sphinx-build -W` on `docs`.
