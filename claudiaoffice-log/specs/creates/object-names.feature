# The name of an object, shown where the object is and changed with a click (E10.35, on E1.13's names; the design is in
# notes/e10-1-order-and-groups.md). Reviewed by the owner 2026-12-01, every proposal accepted; decision D1752.
Feature: A selected object shows its name, and a click on the name changes it
  Every object has a name, unique in the document (E1.13). A selected object wears it as a chip on its frame, the
  objects list shows it in each row, and a click on the name opens a field to change it, with the same rules as
  Name & describe…

  Background:
    Given a new creates presentation "pitch" in which I am Ann, an owner
    And on its slide "Opening" lie a picture "Picture 1" and a shape "Shape 1", overlapping at one spot

  @core @firefox @must-not-break:E10.35
  Scenario: The chip on the frame renames the object
    When I select "Picture 1"
    Then its name "Picture 1" shows above the top-left corner of its frame
    When I click the name and type "Logo" and press Enter
    Then the picture is called "Logo" on its frame, in the list "Objects here" and in the # list of the chat
    And the history has one entry "Rename Picture 1 → Logo"
    When I undo
    Then the picture is called "Picture 1" again

  @core
  Scenario: A name in the objects list is changed in its row
    Given the list "Objects here" is open where the two objects overlap
    When I click the name in the row "Shape 1"
    Then a field opens in the row with the whole name selected
    When I type "Badge" and press Tab
    Then the shape is called "Badge", and the field of the row "Picture 1" is open

  @core
  Scenario: A name another thing has is refused, and my entry stays
    Given the second slide is called "Agenda"
    When I click the name on the chip of "Picture 1" and type "agenda " and press Enter
    Then I am told that the slide "Agenda" has that name already
    And the field is still open with "agenda "
    And the picture is still called "Picture 1"

  @extended
  Scenario Outline: Leaving the field
    Given the field on the chip of "Picture 1" is open and I have typed "<typed>"
    When I <leave>
    Then the picture is called "<name>"<and>

    Examples:
      | typed | leave                     | name      | and                                     |
      | Logo  | press Esc                 | Picture 1 |                                         |
      | Logo  | click elsewhere           | Logo      |                                         |
      |       | click elsewhere           | Picture 1 | , and a notice says a name is not empty |

  @extended
  Scenario: A name is at most 60 characters
    Given the field on the chip of "Picture 1" is open
    When I type a name of 55 characters
    Then a counter shows "55 / 60"
    And the field takes no more than 60 characters

  @extended
  Scenario: A new group's name can be changed at once
    Given I have just made "Group 1" by dropping "Shape 1" on "Picture 1" in the list "Objects here"
    When I click the name in the row "Group 1" and type "Logo set" and press Enter
    Then the group is called "Logo set"

  @extended
  Scenario: F2 renames in a list, and edits the words on the slide
    Given the list "Objects here" is open with the row "Shape 1" focused
    When I press F2
    Then the field of the row "Shape 1" opens
    When I close the list, select "Shape 1" on the slide and press F2
    Then I am writing in the words of "Shape 1", and no name field is open

  @extended
  Scenario: A reference in the chat follows the new name
    Given I wrote "#Picture 1 is too large" in the chat
    When I rename "Picture 1" to "Logo" on its chip
    # Step 7 (2026-12-02): "selects" read "points at": a reference marks what it points at and selects nothing (E5.20,
    # D551). To be confirmed by the owner.
    Then the message reads "#Logo is too large", and pressing the reference still points at the picture

  @extended @two-users
  Scenario: An object a colleague holds cannot be renamed
    Given Ben, an editor, has selected "Picture 1"
    When I point at the name of "Picture 1" in the list "Objects here"
    Then the name shows no pencil, and I am told that Ben holds it

  @extended
  Scenario: A viewer sees names, and cannot change them
    Given Ann made me a viewer of "pitch"
    When I select "Picture 1"
    Then its chip shows "Picture 1" as text that does not open a field

  @extended
  Scenario: The chip is a button a screen reader names
    When I select "Picture 1" and move the focus to its chip
    Then a screen reader says "Rename Picture 1, button"
