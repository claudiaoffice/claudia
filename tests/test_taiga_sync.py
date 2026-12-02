"""The Taiga sync (``claudiaoffice-log/taiga``) neither loses what one side wrote nor takes formatting for a change."""

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
NAMES = ("backlog", "bugs", "client", "git_branches", "merge", "sync")
FOOTER = (
    "**Status in repo:** todo  \n**Progress:** 40%  \n**Priority:** medium  \n**Risks:** some  \n**Source:** `x.md`"
)
STORY = (
    '---\nparentId: "[[e3-x|E3 X]]"\nid: "abc"\ntitle: "E3.1 A story"\ntype: "subtask"\nstatus: "todo"\n'
    'priority: "medium"\nprogress: 40\ncustomFields:\n  lejp26ewmw2k8c89: "some"\n---\n'
    "\nIntro.\n\n- one\n- two [[e3.2-b|E3.2 B]]\n\nParent: [[e3-x|E3 X]]\n"
)


@pytest.fixture
def mods(monkeypatch):
    """The sync's modules, whose plain names must not stay importable for other tests."""
    monkeypatch.syspath_prepend(str(ROOT / "claudiaoffice-log" / "taiga"))
    for name in NAMES:
        monkeypatch.delitem(sys.modules, name, raising=False)
    import sync

    yield SimpleNamespace(sync=sync, **{n: sys.modules[n] for n in NAMES if n != "sync"})
    for name in NAMES:
        sys.modules.pop(name, None)


class FakeTaiga:
    epic_status = us_status = {1: "New", 2: "In progress", 3: "Done"}

    def __init__(self, d):
        self.d, self.sent = d, []

    def req(self, method, _path, body=None):
        if method == "PATCH":
            self.sent.append(body)
            return {**self.d, "modified_date": "later"}
        return self.d

    def story_view(self, d):
        return {
            "subject": d["subject"],
            "status": self.us_status[d["status"]],
            "is_blocked": False,
            "description": d["description"],
            "tags": [],
            "epic": "E3",
        }


def setup(mods, body="Intro.\n\n- one\n- two E3.2 B", footer=FOOTER, **over):
    """A story in step with Taiga, and then Taiga's copy with ``body``, ``footer`` and ``over``."""
    tf = mods.backlog.TaskFile(Path("e3.1-a.md"), STORY)
    run = mods.sync.Run.__new__(mods.sync.Run)
    run.args = SimpleNamespace(dry_run=False, theirs=False, item=None)
    run.log, run.conflicts = [], []
    run.backlog = SimpleNamespace(by_id=lambda _i: tf, by_num=lambda _n: None)
    description = f"{body}\n\n---\n\n{footer}" if footer else body
    d = {"id": 7, "version": 1, "modified_date": "now", "subject": "E3.1 A story", "status": 1}
    d |= {"description": description, **over}
    run.t = FakeTaiga(d)
    fields = mods.backlog.fields_of(mods.backlog.view_of(tf))
    entry = {"key": "abc", "modified": "before", "h": {f: mods.client.mark(f, v) for f, v in fields.items()}}
    return run, tf, d, entry


def test_a_footer_under_the_rule_taigas_editor_writes_is_read(mods):
    body, meta = mods.client.split_footer("Text\n\n* * *\n\n" + FOOTER.replace("  \n", "     \n"))
    assert body == "Text"
    assert meta["Progress"] == "40%" and meta["Risks"] == "some"


def test_formatting_alone_is_no_change(mods):
    run, tf, d, entry = setup(mods, body="Intro.   \n\n*   one\n*   two E3.2 B")
    run.pull_task("userstories", d, entry)
    assert not tf.dirty and not run.conflicts


def test_a_changed_word_is_a_change(mods):
    assert not mods.client.equal("body", "- one", "- two")
    assert mods.client.equal("body", "1. a\n2. b", "1.  a\n\n2.  b")
    assert not mods.client.equal("body", "```\na  b\n```", "```\na b\n```")


def test_an_edit_in_taiga_keeps_the_links_of_the_lines_nobody_edited(mods):
    run, tf, d, entry = setup(mods, body="Intro, longer.\n\n*   one\n*   two E3.2 B")
    run.pull_task("userstories", d, entry)
    assert "Intro, longer." in tf.body
    assert "- one\n- two [[e3.2-b|E3.2 B]]\n" in tf.body


def test_a_footer_taken_out_in_taiga_empties_no_field(mods):
    run, tf, d, entry = setup(mods, footer="")
    run.pull_task("userstories", d, entry)
    assert tf.get("progress") == "40"
    assert tf.custom() == {"lejp26ewmw2k8c89": "some"}


def test_a_conflict_is_reported_again_by_the_next_pull(mods):
    run, tf, d, entry = setup(mods, body="Taiga's words.")
    tf.body = tf.body.replace("Intro.", "The repo's words.")
    run.pull_task("userstories", d, entry)
    assert len(run.conflicts) == 1 and entry["modified"] == "before"
    assert "The repo's words." in tf.body


def test_a_push_writes_the_changed_field_and_keeps_the_rest(mods):
    run, tf, _d, entry = setup(mods)
    tf.set("progress", 60)
    run.update_task("userstories", 7, entry, tf)
    (sent,) = run.t.sent
    assert set(sent) == {"description", "version"}
    assert "**Progress:** 60%" in sent["description"] and "**Risks:** some" in sent["description"]
    assert sent["description"].startswith("Intro.\n\n- one")
    assert entry["modified"] == "before"  # Taiga moved since the last sync: the next pull still looks at it


def test_a_push_never_writes_over_what_changed_in_taiga(mods):
    run, tf, _d, entry = setup(mods, body="Taiga's words.")
    tf.body = tf.body.replace("Intro.", "The repo's words.")
    run.update_task("userstories", 7, entry, tf)
    assert run.t.sent == [] and len(run.conflicts) == 1


def test_a_push_of_an_unchanged_story_asks_taiga_nothing(mods):
    run, tf, _d, entry = setup(mods)
    run.t = None
    run.update_task("userstories", 7, entry, tf)


def test_the_tasks_are_listed_and_are_not_part_of_the_description(mods):
    tf = mods.backlog.TaskFile(Path("e3.1-a.md"), STORY)
    before = mods.backlog.body_of(tf)
    tf.set_tasks(["- #5 · New · first", "- #6 · Needs Info · second"])
    assert "## Tasks in Taiga\n- #5 · New · first\n- #6 · Needs Info · second\n\nParent: " in tf.body
    assert mods.backlog.body_of(tf) == before
    tf.set_body(before.replace("Intro.", "Other."))
    assert "- #5 · New · first" in tf.body and "Other." in tf.body
    tf.set_tasks([])
    assert tf.body == STORY.split("---\n")[2].replace("Intro.", "Other.")


def test_listing_tasks_changes_the_description_of_no_story(mods):
    for tf in mods.backlog.Backlog().files.values():
        before = mods.backlog.body_of(tf)
        tf.set_tasks(["- #1 · New · x"])
        assert mods.backlog.body_of(tf) == before, tf.path.name


def test_ready_for_test_survives_the_trackers_words(mods):
    words = mods.bugs.STATUS_WORDS["Ready for test"]
    assert mods.bugs.status_for(words, closed_file=False) == "Ready for test"


def test_a_branch_belongs_to_the_story_its_name_starts_with(mods):
    found = mods.git_branches.from_names(["e3-17-office-formats", "e11.7-one", "e1-core", "research/e17-02-x", "menus"])
    assert found == {"E3.17": ["e3-17-office-formats"], "E11.7": ["e11.7-one"]}


def test_a_merge_that_cites_a_story_names_its_branch_and_never_main(mods):
    found = mods.git_branches.from_merges(
        [
            "Merge fonts-in-document: E3.13 slices g–k and E3.3, fonts",
            "Merge remote-tracking branch 'origin/font-sources' into main: E3.13 slice d",
            "Merge menus into main: the menus of the workbook (E5.23, E5.24)",
            "Merge main into backlog: E1.18, the ai in the code",
            "Merge backlog into e10-1-order: the stories E10.33 to E10.35",
        ]
    )
    assert found == {
        "E3.13": ["fonts-in-document", "font-sources"],
        "E3.3": ["fonts-in-document"],
        "E5.23": ["menus"],
        "E5.24": ["menus"],
    }


def test_branches_reach_taiga_and_come_back_the_same(mods):
    run, tf, _d, entry = setup(mods)
    tf.set_custom(mods.backlog.F_BRANCH, "ai_server, e3-1-a")
    run.update_task("userstories", 7, entry, tf, ("branches",))
    (sent,) = run.t.sent
    assert "**Branches:** `ai_server`, `e3-1-a`  \n**Source:**" in sent["description"]
    assert mods.backlog.names_of("`ai\\_server`, `e3-1-a`, ") == ["ai_server", "e3-1-a"]


def test_a_branch_named_on_each_side_is_kept_from_both(mods):
    footer = FOOTER.replace("**Source", "**Branches:** `theirs`  \n**Source")
    run, tf, d, entry = setup(mods, footer=footer)
    tf.set_custom(mods.backlog.F_BRANCH, "ours")
    run.pull_task("userstories", d, entry)
    assert tf.custom()[mods.backlog.F_BRANCH] == "theirs, ours" and not run.conflicts
    run.update_task("userstories", 7, entry, tf, ("branches",))
    assert "`theirs`, `ours`" in run.t.sent[0]["description"]


def test_a_branch_a_person_took_out_is_not_added_again(mods, monkeypatch):
    run, tf, _d, entry = setup(mods)
    run.state = {"items": {"us:7": entry}}
    monkeypatch.setattr(mods.git_branches, "found", lambda: {"E3.1": ["e3-1-a"]})
    run.name_branches()
    assert tf.custom()[mods.backlog.F_BRANCH] == "e3-1-a"
    tf.set_custom(mods.backlog.F_BRANCH, "")
    run.name_branches()
    assert mods.backlog.F_BRANCH not in tf.custom()
