"""A note may only say "built" about a file that is actually in the tree (PROC-03).

``e4-e6-formulas-notes.md`` once described point-and-click cell references as built on 2026-11-03, naming
``web/app/lib/pointing.ts`` and two test files; none of it was in any commit on any branch — the patch had not been
pushed, and nothing caught it until this was checked by hand. The rule going forward: status lives in the backlog
(`claudiaoffice-log/Projects/claudia-office/_tasks/`) and is derived from the code, and a note never gets to outrun
the commit that proves its claim. A path that exists on another branch only is written `branch:path`, which this
check does not read as a claim about the tree.

This is the cheap guard the fix asked for: every paragraph in `claudiaoffice-log/` that says "built" and names a
root-relative path (`web/…`, `packages/…`, `clients/…`, `scripts/…`, `docs/…`) must have that path actually in the
tree. It is deliberately narrow — a bare filename like `` `window.py` `` or a path relative to something other than
the repository root is not unambiguous enough for a mechanical check and is left to a reader — but a path this
specific, claimed as built, and missing is exactly PROC-03's shape.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NOTES = ROOT / "claudiaoffice-log"

BUILT = re.compile(r"\bbuilt\b", re.IGNORECASE)
PATH = re.compile(r"`((?:web|packages|clients|scripts|docs)/[a-zA-Z0-9_.\-/]+)`")
# directories that a fresh, unbuilt checkout never has: naming one of these is not a claim the tree must satisfy
NOT_EXPECTED_IN_A_CHECKOUT = {"node_modules", ".venv", ".nuxt", ".output", "dist", "_build", "__pycache__"}
# folders and files a decision moved: a note written before the move keeps the old name, and the claim holds if the
# file is at the new place (D660: the macOS and Windows clients became one package; E11.9 #884: the sheet workspace's
# component was renamed)
MOVED = {
    "clients/macos": "clients/neutralino",
    "clients/windows": "clients/neutralino",
    "web/app/components/Workspace.vue": "web/app/components/SheetWorkspace.vue",
}

# CODE-29: the apps' modules of the server went into claudia_server/apps/<app>/ (CODE-21 then split computes' methods
# into a module per feature; its table is assembled in apps/computes/methods.py)
SERVER = "packages/claudia-server/src/claudia_server/"
SERVER_MOVED = {
    "apps": "apps/registry",
    "computes": "apps/computes/methods",
    "computes_search": "apps/computes/search",
    "workbook_lens": "apps/computes/lens",
    "standin": "apps/computes/standin",
    "composes": "apps/composes/methods",
    "composes_annotations": "apps/composes/annotations",
    "composes_contents": "apps/composes/contents",
    "composes_sections": "apps/composes/sections",
    "composes_words": "apps/composes/words",
    "composes_search": "apps/composes/search",
    "glasses_methods": "apps/composes/glasses",
    "document_lens": "apps/composes/lens",
    "standin_text": "apps/composes/standin",
    "creates": "apps/creates/methods",
    "creates_search": "apps/creates/search",
    "slide_lens": "apps/creates/lens",
    "layout_methods": "apps/creates/layouts",
    "template_methods": "apps/creates/templates",
}
MOVED.update({f"{SERVER}{old}.py": f"{SERVER}{new}.py" for old, new in SERVER_MOVED.items()})


def _build_outputs() -> set[str]:
    """The plain paths `.gitignore` names (no wildcards): what a build makes, which a fresh checkout cannot have.
    `web/public/wasm` is copied there by `npm run build` (D903); a note saying so is right on a clean clone too."""
    lines = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    return {line.strip().rstrip("/") for line in lines if line.strip() and not line.startswith("#") and "*" not in line}


def _made_by_a_build(cited: str, outputs: set[str]) -> bool:
    return any(cited == out or cited.startswith(out + "/") for out in outputs)


#: The web app's components went into folders by app and purpose (CODE-39): a note written before names a component
#: at the top of this folder, and the claim holds if a component of that file name is in one of its folders.
COMPONENTS = "web/app/components"


def _where_it_is_now(cited: str) -> str:
    for old, new in MOVED.items():
        if cited == old or cited.startswith(old + "/"):
            cited = new + cited[len(old) :]
    folder, _, name = cited.rpartition("/")
    if folder == COMPONENTS and name.endswith(".vue") and not (ROOT / cited).exists():
        found = sorted((ROOT / COMPONENTS).rglob(name))
        if found:
            return found[0].relative_to(ROOT).as_posix()
    return cited


def paragraphs_claiming_built():
    for path in sorted(NOTES.rglob("*.md")):
        if ".obsidian" in path.parts:
            continue
        text = path.read_text(encoding="utf-8")
        for paragraph in re.split(r"\n\s*\n", text):
            if BUILT.search(paragraph):
                yield path, paragraph


def test_a_built_claim_names_only_files_that_exist():
    missing, outputs = [], _build_outputs()
    for note, paragraph in paragraphs_claiming_built():
        for match in PATH.finditer(paragraph):
            cited = match.group(1)
            if NOT_EXPECTED_IN_A_CHECKOUT & set(Path(cited).parts) or _made_by_a_build(cited, outputs):
                continue
            if not (ROOT / _where_it_is_now(cited)).exists():
                missing.append(f"{note.relative_to(ROOT)}: claims {cited!r} is built, but it is not in the tree")
    assert not missing, "\n".join(missing)


def test_a_build_output_named_in_gitignore_is_not_expected_in_a_fresh_checkout():
    """The check failed on every fresh clone (CI included) once a note named `web/public/wasm`, which only exists
    after `npm run build` (PROC-18). It must still catch a real source path that is missing."""
    outputs = _build_outputs()
    assert _made_by_a_build("web/public/wasm", outputs)
    assert _made_by_a_build("web/public/wasm/harfbuzz.wasm", outputs)
    assert not _made_by_a_build("web/public/wasmfile.ts", outputs)
    assert not _made_by_a_build("web/app/lib/pointing.ts", outputs)


def test_a_note_from_before_a_move_names_the_old_folder():
    """Notes are history: one written before D660 says `clients/macos/src/menu.ts`, which now is in clients/neutralino.
    A file that is at neither place is still missing."""
    assert _where_it_is_now("clients/macos/src/menu.ts") == "clients/neutralino/src/menu.ts"
    assert _where_it_is_now("clients/windows") == "clients/neutralino"
    assert _where_it_is_now("clients/macosx/a.ts") == "clients/macosx/a.ts"
    assert _where_it_is_now("web/app/lib/pointing.ts") == "web/app/lib/pointing.ts"


def test_a_note_from_before_the_component_folders_names_the_component_at_the_top():
    """Notes written before CODE-39 say `web/app/components/SheetGrid.vue`; it is in `sheet/` now. A component that is
    in no folder is still missing, and a renamed one is followed into its folder."""
    assert _where_it_is_now("web/app/components/SheetGrid.vue") == "web/app/components/sheet/SheetGrid.vue"
    assert _where_it_is_now("web/app/components/Workspace.vue") == "web/app/components/sheet/SheetWorkspace.vue"
    assert _where_it_is_now("web/app/components/NoSuchThing.vue") == "web/app/components/NoSuchThing.vue"
