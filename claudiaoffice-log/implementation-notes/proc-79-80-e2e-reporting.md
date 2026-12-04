# PROC-79 and PROC-80: what the end-to-end runs skip, and @core in Firefox

Branch `proc-79-80-e2e-reporting`, decisions D2019 and D2020. Found by the report of 2026-12-04 on which spec scenarios
run in CI (`main` at `f4b7162`: in Chromium 442 of 826 bound scenarios pass, 188 are skipped for want of step code;
Firefox ran 233).

## What changed

- `scripts/run_e2e.py`: `skip_reasons(lines)` reads pytest's `-rs` summary (`SKIPPED [n] place: reason`) and adds up the
  tests per reason; `Runner._show_skips` prints them after every pytest run that passed. The specs run builds its
  command with `pytest_command`, so it asks for the summary too. The summary's note says "see the reasons above".
- `tests/e2e/specs/conftest.py`: in Firefox, a scenario is kept when it is tagged `@core` or `@firefox`.
- `test_administrators.py`, `test_claude_provider.py`: their fixtures no longer skip in Firefox ("these scenarios are not
  tagged @firefox"); the selection is the conftest's alone.
- `.github/workflows/ci.yml`, job `e2e-firefox`: poppler-utils, and 60 minutes.
- Docs: `specs/README.md` (tags; the list of skips), `specs/running.md`, `notes/spec-first-e2e.md`, and
  `notes/e2e-rework-plan.md` (O6 and WP3 point to D2020).

## Tests

- `tests/test_run_e2e.py::test_a_green_run_shows_what_it_skipped_and_why` (red first: nothing shown).
- `tests/test_specs_in_firefox.py::test_every_core_scenario_runs_in_firefox_and_firefox_adds_extended_ones` (red
  first: the `@core` example was not collected). It collects the real suite in a subprocess, about 10 s; its three
  examples are named scenarios, so renaming one of them means changing the test.
- `tests/test_specs_in_firefox.py::test_no_step_file_skips_a_scenario_because_of_the_browser`: the rule of D2020 that
  only `conftest.py` decides the browser's scenarios.
- `tests/test_run_e2e.py::test_a_skip_is_counted_whatever_place_pytest_names` (no line; a Windows drive letter,
  which the first version of the pattern missed on CI's Windows job).

Seams: the runner's screen output (as the existing `test_run_e2e.py` tests), and what pytest collects in Firefox.

## Bugs found

PROC-79 (size 3) and PROC-80 (size 2) are the two this branch fixes. While fixing, the first pattern for pytest's skip
lines missed a Windows path (`C:\…`), so CI's Windows job counted no skips; fixed here, part of PROC-79. The branch's
CI ran every `@core` scenario in Firefox: all passed (334 passed, 23 xfailed, in 37.5 minutes), so none was logged.

## Assumptions

- One line per reason is the useful grain: the reasons of "not automated yet" name the step, so a step that blocks many
  scenarios shows once with its count.
- `@firefox` on `@core` scenarios stays; removing it would only churn the feature files.

## What could not be run here

- Firefox: Playwright's download hosts are blocked in this workspace. The branch's CI is the first run of the `@core`
  scenarios in Firefox; failures it shows are fixed on this branch or logged.
- The web app was not built here for a local "use it before delivery" run of the browser specs; the change is to the
  runner and the selection, which the tests above and the branch's CI check.
