"""How a step written against an older text follows what colleagues did since: the spans each command moves
(`follow`), the step moved over another one (`through`, `None` when its place is gone), and whether a colleague's step
refuses its undo, as their footprints decide (AR-37, D46)."""

from __future__ import annotations

from claudia_composes.commands import (
    AcceptProposal,
    DeleteText,
    InsertText,
    JoinParagraphs,
    Propose,
    ResolveProposal,
    SetPageSetup,
    SetStyle,
    SplitParagraph,
)
from claudia_composes.model import TextModel
from claudia_composes.page import PageSetup
from claudia_core import refuses


def refused(mine, theirs):
    """Is the undo ``mine`` refused after a colleague's ``theirs``, as the kernel decides it?"""
    return refuses(mine, theirs, TextModel())


def test_deleting_moves_what_comes_after_and_breaks_what_it_cuts_into():
    cut = DeleteText("b", 2, 3)  # characters 2, 3, 4
    assert cut.follow(("b", 6, 8)) == ("b", 3, 5)
    assert cut.follow(("b", 3, 6)) == ("b", 2, 3)
    assert cut.follow(("other", 6, 8)) == ("other", 6, 8)
    assert refused(DeleteText("b", 4, 2), cut)
    assert not refused(DeleteText("b", 5, 1), cut)


def test_a_caret_inside_what_a_colleague_cut_is_moved_not_broken():
    assert not refused(InsertText("b", 3, "x"), DeleteText("b", 2, 3))


def test_typing_follows_a_delete_before_it_and_lands_where_a_delete_around_it_began():
    typed = InsertText("b", 6, "x")
    assert typed.through(DeleteText("b", 0, 2)) == InsertText("b", 4, "x")
    assert typed.through(DeleteText("b", 5, 3)) == InsertText("b", 5, "x")
    assert typed.through(SetPageSetup(PageSetup())) is typed  # not a text command: nothing to follow


def test_deleting_follows_typing_before_it_and_is_refused_when_typed_into():
    cut = DeleteText("b", 4, 2)
    assert cut.through(InsertText("b", 0, "ab")) == DeleteText("b", 6, 2)
    assert refused(cut, SplitParagraph("b", 5, "c", "body"))
    assert cut.through(SetPageSetup(PageSetup())) is cut
    assert cut.redacted() is cut


def test_a_split_sends_what_follows_into_the_new_paragraph():
    split = SplitParagraph("b", 4, "c", "body")
    assert split.follow(("b", 6, 9)) == ("c", 2, 5)
    assert split.follow(("b", 1, 9)) == ("b", 1, 4)
    assert split.follow(("x", 1, 2)) == ("x", 1, 2)
    assert refused(DeleteText("b", 2, 4), split)
    assert not refused(DeleteText("b", 4, 2), split)
    assert split.through(InsertText("b", 0, "ab")) == SplitParagraph("b", 6, "c", "body")
    assert split.through(DeleteText("b", 3, 2)) == SplitParagraph("b", 3, "c", "body")
    assert split.through(SetPageSetup(PageSetup())) is split


def test_a_join_moves_the_second_paragraph_into_the_first():
    join = JoinParagraphs("c", "b", 5)
    assert join.follow(("c", 1, 2)) == ("b", 6, 7)
    assert join.follow(("b", 1, 2)) == ("b", 1, 2)
    assert join.to_data() == {"paragraph": "c", "into": "b", "at": 5}
    assert JoinParagraphs.from_data(join.to_data(), None) == join
    assert join.summary == "joined paragraphs"
    assert join.through(InsertText("b", 0, "ab")) == JoinParagraphs("c", "b", 7)
    assert join.through(DeleteText("b", 4, 2)) == JoinParagraphs("c", "b", 4)
    assert join.through(SetPageSetup(PageSetup())) is join


def test_styling_a_paragraph_that_was_joined_into_another_is_refused():
    style = SetStyle("c", "heading-1")
    assert refused(style, JoinParagraphs("c", "b", 5))
    assert not refused(style, JoinParagraphs("d", "c", 5))


def test_a_resolved_proposal_keeps_its_anchor_on_the_text_it_was_about():
    resolved = ResolveProposal("s1", "accepted", ("b", 4, 6))
    assert ResolveProposal.from_data(resolved.to_data(), None) == resolved
    assert ResolveProposal.from_data({"id": "s1", "state": "open"}, None).anchor is None
    assert resolved.through(InsertText("b", 0, "ab")) == ResolveProposal("s1", "accepted", ("b", 6, 8))
    assert ResolveProposal("s1", "open").through(InsertText("b", 0, "ab")).anchor is None
    assert resolved.stub() == {"id": "s1"}


def test_what_a_proposal_says_is_blanked_when_the_history_is_redacted():
    proposed = Propose("s1", "b", 0, 3, "teh", "the", "spelling")
    blank = proposed.redacted()
    assert (blank.original, blank.replacement, blank.reason) == ("███", "███", "")
    assert Propose("s2", "b", 0, 3, "foo", None, "why").redacted().replacement is None
    assert proposed.stub() == {"id": "s1"}
    accepted = AcceptProposal("s1", "b", 0, 3, "the")
    assert accepted.redacted().replacement == "███"
    assert accepted.stub() == {"id": "s1"}
    assert accepted.follow(("b", 5, 6)) == ("b", 5, 6)  # three characters out, three in
