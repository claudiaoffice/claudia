"""Every story that is done has a test of its key risk, marked "must not break" (coding standards §2, PROC-68).

The mark names the story whose risk the test covers, in the form of the place the test lives:

* Python: ``@pytest.mark.must_not_break("E7.11")`` on the test function;
* Gherkin: the tag ``@must-not-break:E7.11`` on the scenario;
* TypeScript (vitest): ``[must not break: E7.11]`` in the test's title.

A story that was done before the rule stands in ``NOT_MARKED_YET``. The list only shrinks: a story that gets its mark is
taken off it, and a story that is done from now on comes with its mark.

The owner may close a story without such a test on purpose. The story's body then says so, with the reason, in a line
of its own: ``**Must not break:** none — <reason>`` (an em dash, an en dash or a plain hyphen). The body is the story's
description in Taiga too, so the exemption is seen and kept on both sides. A story is exempt or marked, never both, and
an exemption without a reason does not count.
"""

import ast
import re
from pathlib import Path

from test_backlog import STORY_ID, TASKS, front_matter, unquoted

ROOT = Path(__file__).resolve().parent.parent
GHERKIN_TAG = re.compile(r"@must-not-break:(E\d+(?:\.\d+)?)\b")
VITEST_TITLE = re.compile(r"\[must not break: (E\d+(?:\.\d+)?)\]")
EXEMPTION = re.compile(r"^\*\*Must not break:\*\* none\b(.*)$", re.M)
REASON = re.compile(r"\s*[—–-]\s*(\S.*)")

#: Done before the rule of 2026-11-25 (and the eight of PROC-74); the owner says which test covers each one's key risk.
NOT_MARKED_YET = frozenset(
    [
        "E0.3",
        "E0.4",
        "E0.5",
        "E1.1",
        "E1.2",
        "E1.3",
        "E1.4",
        "E1.5",
        "E1.6",
        "E1.7",
        "E1.8",
        "E1.10",
        "E1.11",
        "E1.12",
        "E2.1",
        "E2.5",
        "E2.6",
        "E2.7",
        "E2.10",
        "E3.1",
        "E3.7",
        "E3.8",
        "E3.14",
        "E4.1",
        "E4.2",
        "E4.7",
        "E5.14",
        "E6.13",
        "E6.16",
        "E6.24",
        "E7.2",
        "E7.10",
        "E9.2",
        "E9.4",
        "E9.21",
        "E9.22",
        "E9.23",
        "E9.25",
        "E9.26",
        "E9.30",
        "E9.31",
        "E10.12",
        "E10.15",
        "E10.18",
        "E11.4",
        "E11.8",
        # Done after the rule without a mark (PROC-74): the owner says which test covers each key risk.
        "E0.6",
        "E0.7",
        "E2.2",
        "E3.11",
        "E5.2",
        "E5.15",
        "E6.1",
        "E11.7",
    ]
)


def python_marks(path: Path) -> list[tuple[str, str]]:
    """``(story, test name)`` for every test in ``path`` marked ``must_not_break``."""
    return [
        (str(decorator.args[0].value), node.name)
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        for decorator in node.decorator_list
        if isinstance(decorator, ast.Call)
        and ast.unparse(decorator.func).endswith("mark.must_not_break")
        and decorator.args
        and isinstance(decorator.args[0], ast.Constant)
    ]


def marks() -> list[tuple[str, str]]:
    """Every "must not break" mark of the repository: ``(story, where)``."""
    found = []
    for pattern in ("packages/*/tests/**/*.py", "tests/**/*.py", "clients/*/tests/**/*.py"):
        for path in sorted(ROOT.glob(pattern)):
            found += [(story, f"{path.relative_to(ROOT)}::{name}") for story, name in python_marks(path)]
    for path in sorted((ROOT / "claudiaoffice-log" / "specs").glob("**/*.feature")):
        found += [(story, str(path.relative_to(ROOT))) for story in GHERKIN_TAG.findall(path.read_text("utf-8"))]
    for folder in ("web/tests", "layout/tests", "clients/neutralino/tests"):
        for path in sorted((ROOT / folder).glob("**/*.test.ts")):
            found += [(story, str(path.relative_to(ROOT))) for story in VITEST_TITLE.findall(path.read_text("utf-8"))]
    return found


def story_files() -> dict[str, Path]:
    """The backlog's story files by their E-number."""
    found = {}
    for path in sorted(TASKS.glob("*.md")):
        number = STORY_ID.match(unquoted(front_matter(path).get("title", "")))
        if number:
            found[number.group(0)] = path
    return found


def stories() -> dict[str, str]:
    """The backlog's stories by their E-number, with their status."""
    return {story: unquoted(front_matter(path).get("status", "")) for story, path in story_files().items()}


def exemption(body: str) -> str | None:
    """The reason a story's body gives for closing it without a test that must not break: ``None`` where the body
    claims no exemption, ``""`` where it claims one without a reason."""
    claim = EXEMPTION.search(body)
    if not claim:
        return None
    reason = REASON.fullmatch(claim.group(1).rstrip())
    return reason.group(1) if reason else ""


def exemptions() -> dict[str, str]:
    """The stories whose body claims an exemption, with its reason (``""`` where it has none)."""
    found = {}
    for story, path in story_files().items():
        reason = exemption(path.read_text(encoding="utf-8").split("\n---\n", 1)[1])
        if reason is not None:
            found[story] = reason
    return found


def test_every_mark_names_a_story_of_the_backlog():
    known = stories()
    assert [(story, where) for story, where in marks() if story not in known] == []


def test_every_story_that_is_done_has_a_test_that_must_not_break():
    marked = {story for story, _ in marks()}
    done = {story for story, status in stories().items() if status == "done"}
    exempt = {story for story, reason in exemptions().items() if reason}
    assert sorted(done - marked - NOT_MARKED_YET - exempt) == [], (
        "mark the test of each story's key risk, or exempt the story with its reason (coding standards §2)"
    )


def test_an_exemption_gives_its_reason():
    assert sorted(story for story, reason in exemptions().items() if not reason) == [], (
        "write the reason after the dash: **Must not break:** none — <reason>"
    )


def test_a_story_is_exempt_or_marked_not_both():
    marked = {story for story, _ in marks()}
    assert sorted(set(exemptions()) & marked) == [], (
        "a story with a marked test is not exempt: drop its **Must not break:** none line, or the mark"
    )


def test_the_list_of_stories_not_marked_yet_only_shrinks():
    marked = {story for story, _ in marks()}
    assert sorted(NOT_MARKED_YET & marked) == [], "these have their mark now: take them off NOT_MARKED_YET"


def test_the_exemption_line_is_read():
    assert exemption("Story.\n\n**Must not break:** none — a spike, nothing ships\n") == "a spike, nothing ships"
    assert exemption("**Must not break:** none – closed on purpose") == "closed on purpose"
    assert exemption("**Must not break:** none - typed with a plain hyphen") == "typed with a plain hyphen"
    assert exemption("**Must not break:** none") == ""
    assert exemption("**Must not break:** none — ") == ""
    assert exemption("**Acceptance:** none — of this") is None
    assert exemption("Story without the line.") is None


def test_the_three_forms_are_found(tmp_path):
    test = tmp_path / "test_x.py"
    test.write_text('import pytest\n@pytest.mark.must_not_break("E1.2")\ndef test_a():\n    pass\n', encoding="utf-8")
    assert [story for story, _ in python_marks(test)] == ["E1.2"]
    assert GHERKIN_TAG.findall("  @core @must-not-break:E9.21\n  Scenario: x") == ["E9.21"]
    assert VITEST_TITLE.findall("it('[must not break: E6.13] keeps the style', () => {})") == ["E6.13"]
