# The arrange bar: aligning the objects of a selection on a slide (E10.37, tasks 1 and 2 · Taiga #928, #929; decisions D2501,
# D2502; mock-up notes/mockups/creates-arrange-on-a-slide on branch slide-alignment, panels A and B). Written
# 2026-12-10 for the owner's review. Distribute, same size, stack and the rest, the content area and grid,
# and the Format ▸ Arrange entries are the story's later tasks.
@draft
Feature: I line up the objects I have selected with one click
  With two or more objects selected, a bar floats above them. Its buttons align their left edges, centres, right edges,
  tops, middles or bottoms. They line up with the anchor, the object I picked last, which carries a pin; or with the
  box around the whole selection; or with the slide. Pointing at a button or focusing it shows where the objects will
  go before anything moves. One click is one entry in the history and one undo.

  Background:
    Given a new creates presentation "pitch" in which I am Ann, an owner
    And on its slide "Opening" lie the shapes "Heat" at 100, 200, "Rail" at 400, 260 and "Solar" at 700, 230, each 200 by 150

  @core @firefox @must-not-break:E10.37
  Scenario: Align tops to the anchor, the object picked last
    Given I select "Rail", then "Solar", then "Heat"
    Then the arrange bar shows above the selection, and "Heat" carries the anchor pin
    When I choose "Align tops" in the arrange bar
    Then "Heat", "Rail" and "Solar" all have their top at 200, and "Heat" has not moved
    And the history has one entry for it, and one undo puts "Rail" and "Solar" back
    And a screen reader hears "3 objects aligned at top 200"

  @core
  Scenario: Pointing at a button shows where the objects will go, and nothing moves yet
    Given I select "Rail", then "Solar", then "Heat"
    When I point at "Align tops" in the arrange bar
    Then dashed ghosts show "Rail" and "Solar" with their top at 200, and a dashed line runs across the slide at 200
    And no object has moved, and the history has no new entry
    When I move the pointer off the bar
    Then the ghosts and the line are gone

  @extended
  Scenario: Focusing a button shows the same preview as pointing at it
    Given "Heat" and "Rail" are selected, "Heat" picked last
    When I move the focus to "Align left edges" in the arrange bar
    Then a dashed ghost shows "Rail" with its left edge at 100, and a dashed line runs down the slide at 100
    And no object has moved until I press Enter

  @core
  Scenario: The pin moves to another selected object
    Given "Heat", "Rail" and "Solar" are selected, "Solar" picked last
    When I press the anchor pin's place on "Rail"
    Then "Rail" carries the anchor pin
    When I choose "Align left edges"
    Then all three have their left edge at 400

  @core
  Scenario: Relative to the selection, the edges meet at the selection's own edge
    Given "Heat", "Rail" and "Solar" are selected
    When I choose "relative to the selection" and then "Align bottoms"
    Then all three have their bottom at 410, the lowest bottom among them

  @core
  Scenario: Relative to the slide, the objects line up on the slide's own lines
    Given "Heat" and "Rail" are selected
    When I choose "relative to the slide" and then "Align centres"
    Then the centres of "Heat" and "Rail" both lie on the slide's centre line

  @extended
  Scenario: One object alone shows no arrange bar
    Given only "Rail" is selected
    Then there is no arrange bar; aligning one object to the slide comes with Format ▸ Arrange (task 7)

  @core
  Scenario: If a colleague holds one of the objects, nothing moves
    Given "Heat", "Rail" and "Solar" are selected
    And Ben has since taken hold of "Solar"
    When I choose "Align tops"
    Then no object has moved, and I am told that Ben is working on it

  @extended
  Scenario: The bar is a toolbar I can use with the keyboard alone
    Given "Heat" and "Rail" are selected
    When I move the focus into the arrange bar
    Then the arrow keys move between its buttons, each with a name and its tooltip
    And Enter on "Align middles" aligns them
