"""Which branches a story's work is on, as far as git says so without guessing.

A branch counts for a story when its own name starts with the story's number (``e3-17-office-formats``), or when a merge
commit brought it in and cites the story (``Merge font-sources into main: E3.13 slice d``). Any other branch is named by
the person or agent who works on it, in the story's *Branches* line.
"""

from __future__ import annotations

import re
import subprocess

from client import REPO

NAME = re.compile(r"e(\d+)[-.](\d+)[-.]")
MERGE = re.compile(r"Merge (?:remote-tracking )?(?:branch )?'?([\w./-]+?)'?(?: of \S+)?(?: into [\w./-]+?)?(?::| \()(.*)$")
STORY = re.compile(r"\bE\d+\.\d+\b")
NOT_WORK = {"main", "backlog", "commit", "HEAD", "the"}


def from_names(branches: list[str]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for branch in branches:
        if m := NAME.match(branch):
            out.setdefault(f"E{m.group(1)}.{m.group(2)}", []).append(branch)
    return out


def from_merges(subjects: list[str]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for subject in subjects:
        if not (m := MERGE.match(subject)):
            continue
        branch = re.sub(r"^(origin|github)/", "", m.group(1))
        if branch in NOT_WORK:
            continue
        for story in STORY.findall(m.group(2)):
            if branch not in out.setdefault(story, []):
                out[story].append(branch)
    return out


def _git(*args: str) -> list[str]:
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True, check=True).stdout.splitlines()


def found() -> dict[str, list[str]]:
    """Story number -> the branches git knows for it (the remote's, as of the last ``git fetch``)."""
    refs = [r.split("/", 1)[1] for r in _git("for-each-ref", "--format=%(refname:lstrip=2)", "refs/remotes") if "/" in r]
    out = from_merges(_git("log", "--remotes", "--merges", "--reverse", "--format=%s"))
    for story, branches in from_names(sorted(set(refs))).items():
        out[story] = list(dict.fromkeys([*out.get(story, []), *branches]))
    return out
