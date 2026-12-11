"""The word style: a fourth style kind, put on some words of a composes paragraph (E9.35, D2241).

It holds only part of the text facet — weight, slant, decoration, font family, small caps, raised and lowered, and a
palette colour — never a size, a spacing or a literal colour. Slant and weight may be relative to the paragraph around
the words (``font-style: opposite``, ``font-weight: bolder``). Styled words are a slot of their own, which takes only
word styles; a character has at most one word style, kept on its run beside its language (D2241, as E17.7 keeps the
language).
"""

import pytest

from claudia_core import (
    CSS_VERSION,
    KINDS,
    SLOTS,
    TEXT_FACET,
    StyleBook,
    StyleDef,
    check_kind,
    fits,
    validate_css,
)
from claudia_core.paragraphs import Paragraph, Run, with_word_style, word_styles_of


# ------------------------------------------------------------------------------------------------- the kind
def test_a_word_style_holds_the_text_facet_only():
    assert KINDS["word"] == (TEXT_FACET,)


@pytest.mark.parametrize(
    "css",
    [
        {"font-style": "opposite"},
        {"font-weight": "bolder"},
        {"font-family": "monospace"},
        {"text-decoration": "underline"},
        {"font-variant-caps": "small-caps"},
        {"font-variant-position": "super"},
        {"color": "@accent"},
    ],
)
def test_a_word_style_may_set_how_its_words_stand_out(css):
    check_kind("word", validate_css(css))


@pytest.mark.parametrize(
    ("css", "named"),
    [
        ({"font-size": "14pt"}, "font-size"),
        ({"letter-spacing": "2px"}, "letter-spacing"),
        ({"word-spacing": "2px"}, "word-spacing"),
        ({"color": "#ff0000"}, "palette"),
        ({"margin-top": "1em"}, "margin-top"),
    ],
)
def test_a_word_style_never_sets_a_size_a_spacing_or_a_colour_of_its_own(css, named):
    with pytest.raises(ValueError, match=named):
        check_kind("word", validate_css(css))


def test_only_a_word_style_may_ask_for_the_opposite_slant():
    """``opposite`` means something only against the paragraph around the words (D2241)."""
    with pytest.raises(ValueError, match="opposite"):
        check_kind("paragraph", validate_css({"font-style": "opposite"}))


def test_a_paragraph_style_may_set_small_caps_and_raised_words_too():
    check_kind("paragraph", validate_css({"font-variant-caps": "small-caps", "font-variant-position": "sub"}))


def test_small_caps_raised_and_lowered_are_css_version_5():
    assert CSS_VERSION == 5
    assert validate_css({"font-variant-caps": "Small-Caps"}) == {"font-variant-caps": "small-caps"}
    with pytest.raises(ValueError, match="font-variant-position"):
        validate_css({"font-variant-position": "3px"})


# ------------------------------------------------------------------------------------------------- the slot
def test_styled_words_are_a_slot_of_a_composes_paragraph_and_of_nothing_else():
    slot = SLOTS.slot("paragraph", "styled words")
    assert (slot.kind, slot.reads) == ("word", (TEXT_FACET,))
    for thing in SLOTS.things():
        if thing != "paragraph":
            assert all(s.kind != "word" for s in SLOTS.slots_of(thing)), thing


def test_styled_words_take_only_word_styles_and_a_word_style_fits_nothing_else():
    words = SLOTS.slot("paragraph", "styled words")
    assert fits("word", words)
    assert not fits("paragraph", words)
    assert not fits("word", SLOTS.slot("paragraph", "paragraph"))
    assert not fits("word", SLOTS.slot("text", "words"))


def test_a_word_style_is_based_on_a_word_style_or_on_nothing():
    book = StyleBook([StyleDef("emphasis", "Emphasis", "stands out", None, {"font-style": "opposite"}, kind="word")])
    book.add(
        StyleDef("key-term", "Key term", "a term defined here", "emphasis", {"font-weight": "bolder"}, kind="word")
    )
    with pytest.raises(ValueError, match="same kind"):
        book.add(StyleDef("odd", "Odd", "x", "emphasis", {}, kind="paragraph"))


# ------------------------------------------------------------------------------------------------- the runs
def test_a_word_style_is_kept_on_the_run_beside_its_author_and_language():
    p = Paragraph("b1", "body", "ab", (Run(1, "ann"), Run(1, "ann", language="en", word_style="emphasis")))
    assert Paragraph.from_data(p.to_data()) == p


def test_older_runs_read_as_words_with_no_word_style():
    p = Paragraph.from_data({"id": "b1", "style": "body", "text": "ab", "runs": [[2, "ann", None, "en"]]})
    assert p.runs == (Run(2, "ann", language="en"),)


def test_runs_of_one_author_with_different_word_styles_are_not_joined():
    p = Paragraph("b1", "body", "").typed(0, "ab", [Run(1, "ann"), Run(1, "ann", word_style="strong")])
    assert len(p.runs) == 2


def test_setting_a_word_style_keeps_who_wrote_the_words_and_their_language():
    runs = [Run(3, "ann", language="en"), Run(3, "ben")]
    styled = with_word_style(runs, 2, ((3, "strong"),))
    assert styled == [
        Run(2, "ann", language="en"),
        Run(1, "ann", language="en", word_style="strong"),
        Run(2, "ben", word_style="strong"),
        Run(1, "ben"),
    ]
    assert word_styles_of(styled, 0, 6) == ((2, None), (3, "strong"), (1, None))


def test_words_typed_take_the_word_style_of_the_character_before_them():
    p = Paragraph("b1", "body", "ab", (Run(1, "ann"), Run(1, "ann", word_style="strong")))
    assert [p.word_style_at(n) for n in (0, 1, 2)] == [None, None, "strong"]
    starts = Paragraph("b1", "body", "ab", (Run(1, "ann", word_style="code"), Run(1, "ann")))
    assert starts.word_style_at(0) == "code"  # at the start, the word after it
