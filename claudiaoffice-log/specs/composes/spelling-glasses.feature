# Spelling glasses (E17.3, D1840, D1841, D1843, D1846, D1857)
# Architecture: notes/e17-6-e17-3-architecture.md. Built together with glasses and glosses in composes (E17.6,
# specs/composes/glasses.feature). Each word is checked in the language the detector gives it (E17.2) with that
# language's dictionary (E17.9). Not here, with their stories (D1857): the paragraph gloss "This paragraph seems to be
# English" with "Set its language to English" (E17.7), and "Ignore in this document" / "Add to document-specific
# dictionary" (E17.8).
# Words in the glossary: Glasses, Gloss, Alternative, Language.
@draft
Feature: Spelling glasses mark misspelled words and offer the right ones

  As a writer, I want spelling glasses that mark misspelled words and offer the right ones, so that I can correct my
  text quickly, also when it mixes languages.

  Background:
    Given a server with the German and the English language package

  Scenario: A misspelled German word is marked and the right one offered
    Given Ann wears spelling glasses in a German text
    When she types "Meine neue Adress ist in Berlin" and pauses
    Then within about half a second "Adress" gets a wavy underline and a tick in the margin
    And its gloss says "“Adress” is not a German word" and offers "Adresse"

  Scenario: A misspelled English word is marked in an English text
    Given Ann wears spelling glasses in an English text
    When she types "my adress is in London" and pauses
    Then "adress" is glossed with the alternative "address"

  Scenario: English words inside a German sentence are not marked
    Given Ann wears spelling glasses in a German text
    When she types „Na dann“, meinte Klaus, „bye und take care.“
    Then no word of it is glossed

  Scenario: A word no installed language writes is not checked
    Given Ann wears spelling glasses in a German text
    When she types "Wir fahren nach Москва im Mai"
    Then no word of it is glossed

  Scenario: Taking an alternative is an ordinary step in the history
    Given Ann wears spelling glasses and "Adress" is glossed
    When she takes the alternative "Adresse"
    Then the text says "Adresse" and the gloss is gone
    And the history has her step that changed it
    And undo brings "Adress" back, glossed again

  Scenario: Shift+F10 at a marked word opens its context menu with the alternatives first
    Given Ann wears spelling glasses and the caret is in the glossed "Adress"
    When she presses Shift+F10
    Then the context menu starts with "Adresse", then "Dismiss here", then the text menu's own entries

  Scenario: The alternatives are worked out when she opens the gloss
    Given Ann wears spelling glasses and a paragraph has many misspelled words
    Then they are marked without their alternatives being worked out
    And a word's alternatives are worked out when she opens its gloss

  Scenario: A viewer sees the glosses but no alternative to take
    Given Vera may only view a German text with "Adress" in it, and wears spelling glasses
    Then "Adress" is glossed with "“Adress” is not a German word"
    And its gloss offers no alternative and no step that changes the text

  Scenario: A text in a language the server has no package for is not checked
    Given a server with only the German language package
    And Ann wears spelling glasses in an English text
    When she types "my adress is in London"
    Then no word of it is glossed
