"""The glossary's words are the code's words (E1.18, D1430, D1433, D1439, coding standards §5).

``claudiaoffice-log/glossary.md`` is the source of truth. A word it lists under ``_avoid_`` for a notion does not name
that notion in a code identifier, a message, a help text, a document of the repository or a translation. The key risk
of this test: a rename that is finished in the code but comes back through a new string, a new test or a translation,
so that people and agents mean two things by one word again.

Each guarded word below is one finished slice of E1.18. A word is added when its slice is done, together with the
places where it is rightly still used (``tag`` for a reference in the chat: D1438):

* the words of a protocol that is not ours (the chat format of language models calls its own side ``assistant``);
* the history: changelogs, decisions, notes and stories keep the word they were written with.

A word that has other, right uses in the repository (``tag``: an HTML or XML tag, a language tag, a Gherkin tag, the
label of a colleague's selection, the tag of an encrypted block) is guarded where it has none: in the files that are
only about the notion (``only_in``), and by the phrases and names that only the notion has.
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
    #: Tracked file names this guard reads, and nothing else; empty: every file that is not history.
    only_in: tuple[str, ...] = ()

    def found_in(self, line: str) -> bool:
        """Does ``line`` use the word for the notion? An allowed use is removed before looking."""
        for rule in self.allowed:
            line = rule.sub("", line)
        return self.word.search(line) is not None


#: The files that are only about references in the chat (E5.20): a word that starts with "tag" in one of them names one.
CHAT_REFERENCE_FILES = (
    "web/app/lib/chat-references.ts",
    "web/app/lib/chip-text.ts",
    "web/app/lib/chat-pick.ts",
    "web/app/lib/pointed.ts",
    "web/app/components/SidePanel.vue",
    "web/app/components/ChatInput.vue",
    "web/app/components/BackChip.vue",
    "web/tests/chat-references.test.ts",
    "web/tests/chat-references-session.test.ts",
    "web/tests/chip-text.test.ts",
    "web/tests/text-session-things.test.ts",
    "web/e2e/dock.cjs",
    "web/e2e/dock-text.cjs",
    "claudiaoffice-log/specs/objects/names.feature",
    "tests/e2e/specs/test_names.py",
    "tests/e2e/specs/test_objects_in_composes.py",
    "tests/e2e/test_things_have_names.py",
)

#: The files that are only about proposals (D1439): composes' proposals, the ai's modes, the restore mechanism and the
#: what-if; a word that starts with "suggest" in one of them names one.
PROPOSAL_FILES = (
    "packages/claudia-core/src/claudia_core/what_if.py",
    "packages/claudia-composes/src/claudia_composes/model.py",
    "packages/claudia-composes/src/claudia_composes/commands.py",
    "packages/claudia-composes/src/claudia_composes/events.py",
    "packages/claudia-composes/src/claudia_composes/ai/skills.md",
    "packages/claudia-composes/src/claudia_composes/help/asking-ai-to-review.md",
    "packages/claudia-composes/tests/test_proposals.py",
    "packages/claudia-composes-io/src/claudia_composes_io/_proposals.py",
    "packages/claudia-server/src/claudia_server/ai.py",
    "packages/claudia-server/src/claudia_server/ai_mode.py",
    "packages/claudia-server/src/claudia_server/apps.py",
    "packages/claudia-server/src/claudia_server/composes.py",
    "packages/claudia-server/src/claudia_server/composes_words.py",
    "packages/claudia-server/src/claudia_server/document_lens.py",
    "packages/claudia-server/src/claudia_server/restore.py",
    "packages/claudia-server/src/claudia_server/standin_text.py",
    "packages/claudia-server/tests/test_server_ai_account.py",
    "packages/claudia-server/tests/test_server_composes.py",
    "packages/claudia-server/tests/test_server_composes_words.py",
    "packages/claudia-server/tests/test_server_restore.py",
    "packages/claudia-server/tests/test_server_standin_text.py",
    "web/app/components/ProposalPopover.vue",
    "web/app/components/SidePanel.vue",
    "web/app/components/TextEditor.vue",
    "web/app/components/TextWorkspace.vue",
    "web/app/lib/ai-mode.ts",
    "web/app/lib/base-session.ts",
    "web/app/lib/export-losses.ts",
    "web/app/lib/text-session.ts",
    "web/tests/ai-mode.test.ts",
    "web/tests/text-session.test.ts",
    "web/e2e/composes.cjs",
)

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
    Guarded(
        # in the files that are only about the notion, any word that starts with "tag" (tags, tagged, encodeTag, TAG)
        re.compile(r"\b[Tt]ag|[a-z]Tags?\b|\bTAGS?\b"),
        "reference, in the files about it: the words a person writes into the chat with # to point at a thing"
        " (glossary: avoid tag)",
        allowed=(
            # Gherkin's own word for the @-marks on a scenario, which the step code of the names spec explains
            re.compile(r"``@\w+:?``\s+tags?\b|\bscenario tagged\b"),
        ),
        only_in=CHAT_REFERENCE_FILES,
    ),
    Guarded(
        # everywhere else, what only the notion says: "a tag in the chat", and the names the code gave it
        re.compile(
            r"(?i)\btags?\b[^\n]{0,60}\bchat\b|\bchat\b[^\n]{0,60}\btags?\b"
            r"|\b(?:split|encode|insert|with)Tags?\b|\btagIds?\b|\btaggable\w*|(?<![.\w])tagName\("
            r"|\btag-(?:list|option)|\btagList\b|\bchat-tags?\b|\bwrite an? tag for\b"
        ),
        "reference, anywhere: the phrases and names only the words a person writes into the chat with # have"
        " (glossary: avoid tag)",
        allowed=(
            # the front matter of a help topic: its ``tags:`` are the words the help search also finds it by
            re.compile(r"^\s*tags:.*$"),
        ),
    ),
    Guarded(
        # in the files that are only about proposals, any word that starts with "suggest"
        re.compile(r"(?i)suggest"),
        "proposal, in the files about it: changes offered but not made until a person accepts them, and the ai's"
        " mode that makes them (glossary: avoid suggestion, suggest)",
        allowed=(
            # the words a person may type to ask the stand-in for a review: both ways of asking work (D1439)
            re.compile(r"\|suggest\|propose\|"),
        ),
        only_in=PROPOSAL_FILES,
    ),
    Guarded(
        # everywhere else: "suggestion" names nothing any more, and what only the notion says of "suggest"
        re.compile(
            r"(?i)suggestion|\bsuggest[ -](?:mode|first|going|switching|restoring)\b|suggest_words|[\"']suggest[\"']"
            r"|(?-i:\bSUGGEST(?:_[A-Z]+)?\b)"
        ),
        "proposal, anywhere: suggestion, the suggest mode and the names the code gave them (glossary: avoid"
        " suggestion, suggest)",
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
        if guarded.only_in and name not in guarded.only_in:
            continue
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


def test_the_scoped_files_exist() -> None:
    """A guard that reads named files reads nothing when a file is renamed: so each name is a tracked file."""
    tracked = {path.relative_to(ROOT).as_posix() for path in tracked_texts()}
    gone = [name for guarded in GUARDED for name in guarded.only_in if name not in tracked]
    assert not gone, f"renamed or removed, and still named by the guard: {gone}"


def test_the_reference_guards_know_what_they_mean() -> None:
    """A tag in the chat is a reference; the other tags of the repository are not."""
    in_files, in_phrases = GUARDED[1], GUARDED[2]
    for line in (
        "Click something in the document to write a tag for it.",
        "export function splitTags(text: string): Segment[] {",
        "const TAG = /\\[#((?:\\\\.|[^\\\\\\]])*)\\]\\(thing:([^)\\s]+)\\)/g",
        "When I click the tag",
        "Given a tag took the view away",
    ):
        assert in_files.found_in(line), line
    for line in (
        "A scenario tagged with several ``@app:`` tags (and no table of examples) runs in each of those apps",
        "Click something in the document to write a reference to it.",
        "export function splitChatReferences(text: string): Segment[] {",
    ):
        assert not in_files.found_in(line), line
    for line in (
        "a tag in the chat keeps pointing at it",
        "# the names a tag in the chat shows",
        "const offered = await session.taggableThings()",
        'OPTIONS = "#tag-list [role=option]"',
    ):
        assert in_phrases.found_in(line), line
    for line in (
        "tags: ai, review, proposals, chat",
        "the first tag of its ``Accept-Language``, else English",
        "child.tag == qn('w:p')",
        "a colleague's name tag on her selection",
    ):
        assert not in_phrases.found_in(line), line


def test_the_proposal_guards_know_what_they_mean() -> None:
    """A suggestion is a proposal, and so is the suggest mode; a suggested file name or document id is not (D1439)."""
    in_files, anywhere = GUARDED[3], GUARDED[4]
    assert in_files.found_in("def suggest_words(ctx, paragraph, find):"), "the scoped guard reads every suggest word"
    assert not in_files.found_in(
        '_REVIEW = re.compile(r"\\b(review|check|proofread|edit|improve|suggest|propose|polish|fix)\\b", re.I)'
    ), "a person may still type suggest to ask for a review"
    for line in (
        "class Suggestion:",
        "the ai suggests, you decide: each suggestion is shown inline",
        "{ mode: 'suggest', label: t('Suggest first') },",
        'SUGGEST: AiMode = "suggest"',
        "In suggest mode it only proposes",
        'msgid "Suggest going back to this checkpoint"',
        'SUGGEST_METHODS = {"composes": ("propose",)}',
        'data-testid="open-suggestions"',
    ):
        assert anywhere.found_in(line), line
    for line in (
        'answer["id" if self.fmt == CLAUDIA else "suggested_id"] = self.doc_id',
        "export function suggestName(source: string, taken: string[]): string {",
        "def safe_download_name(suggested: str) -> str:",
        "saved.name = download.suggested_filename",
        "ruff must not suggest or allow syntax newer than the client's floor",
        "it('suggests the column that was meant', () => {",
    ):
        assert not anywhere.found_in(line), line
