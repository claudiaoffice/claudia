"""The built-in word styles have one list, the composes style book's (E9.35, D2241, D2242).

The menu definition gives each built-in an entry of Format ▸ Apply Word Style ▸ (its key), and the web takes the
built-ins from the generated key table rather than writing the list again. The one list a client keeps by hand is
the element each built-in is drawn as (``TAGS`` in ``web/app/lib/word-styles.ts``), and it may name only built-ins.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from claudia_composes import TextModel

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "clients" / "contract" / "src"))

from claudia_menus import manifest  # noqa: E402

WORD_STYLES_TS = ROOT / "web" / "app" / "lib" / "word-styles.ts"
PREFIX = "format.word-style."


def _built_ins() -> list[str]:
    return [s.id for s in TextModel().styles if s.kind == "word" and s.origin == "builtin"]


def test_every_built_in_word_style_has_an_entry_and_every_entry_a_built_in():
    entries = [a.id.removeprefix(PREFIX) for a in manifest.composes().actions if a.id.startswith(PREFIX)]
    assert entries[0] == "none"
    assert entries[1:] == _built_ins()


def test_the_web_draws_only_built_ins_as_elements_of_their_own():
    tags = re.search(r"const TAGS[^{]*\{([^}]*)\}", WORD_STYLES_TS.read_text(encoding="utf-8"))
    assert tags, "web/app/lib/word-styles.ts no longer has TAGS"
    named = re.findall(r"'?([a-z-]+)'?\s*:", tags.group(1))
    assert named and set(named) <= set(_built_ins())
