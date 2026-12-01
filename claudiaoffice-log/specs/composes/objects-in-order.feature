# Objects that overlap in a text lie in the order of the text's object stack (CODE-136; one stack for the whole text,
# owner 2026-12-01). Reviewed by the owner 2026-12-01, every proposal accepted; decision D1754.
@draft
Feature: Objects that overlap in a text lie the same way for everybody and after a reload
  A text keeps one object stack for all its objects, whatever paragraph they hang from. What lies in front of it is
  drawn in front, for every person who has the text open and after a reload.

  Background:
    Given a new composes text "letter" in which I am Ann, an owner, with two paragraphs

  @core @firefox
  Scenario: The object put in last lies in front, also after a reload
    # Fails today (read, not run): after a reload the text box, hung from the earlier paragraph, is drawn under the picture
    Given I insert a picture in the second paragraph
    And I insert a text box over it in the first paragraph
    Then the text box is drawn over the picture
    When I reload the page
    Then the text box is still drawn over the picture

  @core @two-users
  Scenario: A colleague sees the same order
    Given I insert a picture in the second paragraph and a text box over it in the first paragraph
    When Ben, an editor, opens "letter"
    Then Ben sees the text box drawn over the picture

  @extended
  Scenario: An object hung from another paragraph keeps its place in the stack
    Given a text box lies over a picture, the text box hung from the second paragraph
    When I drag the text box's anchor to the first paragraph
    Then the text box is still drawn over the picture, also after a reload

  @extended
  Scenario: Joining two paragraphs keeps the order of their objects
    Given a text box hung from the second paragraph lies over a picture hung from the first
    When I join the two paragraphs
    Then the text box is still drawn over the picture
