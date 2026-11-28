"""The glossary's words are the code's words (E1.18, D1430, D1433, coding standards §5).

``claudiaoffice-log/glossary.md`` is the source of truth. A word it lists under ``_avoid_`` for a notion does not name
that notion in a code identifier, a message, a help text, a document of the repository or a translation. The key risk
of this test: a rename that is finished in the code but comes back through a new string, a new test or a translation,
so that people and agents mean two things by one word again.

Each guarded word below is one finished slice of E1.18. A word is added when its slice is done, together with the
places where it is rightly still used:

* the words of a protocol that is not ours (the chat format of language models calls its own side ``assistant``);
* the history: changelogs, decisions, notes and stories keep the word they were written with.
"""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

#: Where the history lives (it keeps the words it was written with), and what is not text. The Gherkin specs in the
#: log are live (the tests are written against them), so they are not history.
HISTORY = ("claudiaoffice-log/",)
LIVE_IN_THE_LOG = ("claudiaoffice-log/specs/",)
LIVE_SUFFIXES = (".feature",)
HISTORY_FILES = ("CHANGELOG.md", "uv.lock", "package-lock.json")
BINARY = (".mo", ".png", ".jpg", ".svg", ".ico", ".woff", ".woff2", ".ttf", ".otf", ".docx", ".odt", ".xlsx", ".pptx")
#: This file names the guarded words; it is the one place that has to.
SELF = "tests/test_glossary_words.py"


@dataclass(frozen=True)
class Guarded:
    """A word of the glossary's ``_avoid_`` list, the notion it must not name, and where it is still right."""

    word: re.Pattern[str]
    notion: str
    allowed: tuple[re.Pattern[str], ...] = ()

    def found_in(self, line: str) -> bool:
        """Does ``line`` use the word for the notion? An allowed use is removed before looking."""
        for rule in self.allowed:
            line = rule.sub("", line)
        return self.word.search(line) is not None


GUARDED = (
    Guarded(
        # German too: "Assistent" (de.po, the web catalogue); "AI user" is the glossary's other avoid-word
        re.compile(r"assistant|assistent|\bAI[ -]users?\b|KI-Benutzer", re.IGNORECASE),
        "ai: the one non-human user of a document (glossary: avoid assistant, bot, agent, AI user)",
        allowed=(
            # the role the chat format of language models gives its own side
            re.compile(r"""["']role["']\s*[:=]\s*["']assistant["']|role\s*==\s*["']assistant["']"""),
            # the roles named side by side, as a list of roles or a type of roles, or as a (role, text) pair
            re.compile(r"""["']user["']\s*[,|]\s*["']assistant["']|\(["']assistant["'],\s*["']reply"""),
            # the marker a chat template puts where the model's own turn begins
            re.compile(r"\|assistant:"),
        ),
    ),
)


def tracked_texts() -> list[Path]:
    """The tracked text files that are not history."""
    listed = subprocess.run(
        ["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True, text=True
    ).stdout.split("\0")
    return [
        ROOT / name
        for name in listed
        if name
        and name != SELF
        and (not name.startswith(HISTORY) or (name.startswith(LIVE_IN_THE_LOG) and name.endswith(LIVE_SUFFIXES)))
        and not name.endswith(HISTORY_FILES)
        and not name.endswith(BINARY)
        and (ROOT / name).is_file()
    ]


def uses(guarded: Guarded) -> list[str]:
    """``path:line`` of every use of the guarded word, in the contents and in the names of tracked files."""
    found = []
    for path in tracked_texts():
        name = path.relative_to(ROOT).as_posix()
        if guarded.found_in(name):
            found.append(f"{name} (the file's name)")
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except UnicodeDecodeError:
            continue
        found.extend(f"{name}:{number}" for number, line in enumerate(lines, 1) if guarded.found_in(line))
    return found


def test_no_guarded_word_names_its_notion() -> None:
    """Every guarded word is gone from names, messages, help, docs, tests and translations."""
    left = {guarded.notion: uses(guarded) for guarded in GUARDED}
    report = "\n".join(
        f"{notion}: {len(places)} left, e.g.\n  " + "\n  ".join(places[:8]) for notion, places in left.items() if places
    )
    assert not report, report


def test_the_guard_knows_its_allowed_use() -> None:
    """The chat format's own names for its side are not uses of the word for the ai; the word for the ai is."""
    guarded = GUARDED[0]
    allowed = (
        'messages.append({"role": "assistant", "content": answer})',
        'assert roles == ["system", "user", "assistant", "user"]',
        '{"role": "system" | "user" | "assistant", "content": text}',
        'assert roles == [("user", "hi"), ("assistant", "reply 0")]',
        'return "|".join(parts) + "|assistant:"',
    )
    for line in allowed:
        assert not guarded.found_in(line), line
    for line in (
        "the assistant does not print",
        "ob der Assistent druckt",
        "the AI user does not answer",
        "ein KI-Benutzer im Chat",
        "the assistants of the documents",
    ):
        assert guarded.found_in(line), line
