# The arrange bar: aligning, sizing and distributing the objects of a selection on a slide (E10.37, tasks 1 to 6 · Taiga
# #928–#933; decisions D2501–D2511; mock-up notes/mockups/creates-arrange-on-a-slide on branch slide-alignment, panels A and B). Written
# 2026-12-10; approved by the owner 2026-12-11 and bound in tests/e2e/specs/test_arrange_bar.py. The commands are in
# the bar only, not in Format ▸ Arrange (D2511).
Feature: I line up, size alike or space out the objects I have selected with one click
  With two or more objects selected, a bar floats above them. Its buttons align their left edges, centres, right edges,
  tops, middles or bottoms, make them the same width, height or size, space them out across or down, evenly or with a fixed gap, stack them, dock them to the anchor, fill or stretch them up to it, or swap two. They line up with the anchor, the object I picked last, which carries a pin; or with the
  box around the whole selection; or with the slide; or with the content area, the box around the placeholders of the
  slide's layout; or with the grid. Pointing at a button or focusing it shows where the objects will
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

  @core @must-not-break:E10.37
  Scenario: Distribute evenly: the outer objects stay and the gaps come out the same
    Given "Rail" lies at 350, 260 instead
    And I select "Heat", "Rail" and "Solar"
    When I choose "Distribute horizontally" in the arrange bar
    Then "Rail" lies at 400, 260, and "Heat" and "Solar" have not moved
    And the history has one entry for it, "Distributed 1 object across, evenly"
    And a screen reader hears "3 objects distributed horizontally, evenly"

  @core
  Scenario: Distribute with a fixed gap: the anchor stays and the others line up beside it
    Given I select "Heat", then "Solar", then "Rail"
    When I choose "fixed gap", type 20 as the gap and choose "Distribute horizontally"
    Then "Rail" has not moved, "Heat" lies at 180 and "Solar" at 620, each 20 from "Rail"

  @core @must-not-break:E10.37
  Scenario: Same width as the anchor: each keeps its top-left corner
    Given "Rail" is 300 by 100 instead
    And I select "Heat", then "Solar", then "Rail"
    When I choose "Same width" in the arrange bar
    Then "Heat" and "Solar" are 300 wide and still 150 high, at the places they were
    And the history has one entry for it, "Made 2 objects the same width"
    And a screen reader hears "3 objects made the same width"

  @core
  Scenario: Same size relative to the selection takes the widest width and the tallest height
    Given "Rail" is 300 by 100 instead
    And "Heat", "Rail" and "Solar" are selected
    When I choose "relative to the selection" and then "Same size"
    Then all three are 300 by 150

  @extended
  Scenario: A picture keeps its proportions
    Given a picture "Map" 200 by 100 lies on the slide, and "Rail" is 300 by 100 instead
    And I select "Map", then "Rail"
    When I choose "Same width"
    Then "Map" is 300 wide and 150 high

  @core @must-not-break:E10.37
  Scenario: Stack across puts the objects edge to edge in the order I picked them
    Given I select "Solar", then "Heat", then "Rail"
    When I choose "Stack across" in the arrange bar
    Then "Solar" lies at 0, "Heat" at 200 and "Rail" at 400 across, each at the height it had
    And the history has one entry for it, "Stacked 3 objects across"
    And a screen reader hears "3 objects stacked across"

  @core
  Scenario: Dock across moves the others up to the anchor, the nearest first
    Given I select "Heat", then "Solar", then "Rail"
    When I choose "Dock across" in the arrange bar
    Then "Heat" ends at 400 across, "Solar" starts at 600, and "Rail" has not moved
    And each is at the height it had

  @core
  Scenario: Fill closes the gap up to the anchor; Stretch reaches past it to its far edge
    Given I select "Heat", then "Rail"
    When I choose "Fill across" in the arrange bar
    Then "Heat" lies from 100 to 400 across, 300 wide
    When I undo it and choose "Stretch across" instead
    Then "Heat" lies from 100 to 600 across, 500 wide

  @core
  Scenario: Swap exchanges two objects' places
    Given I select "Heat", then "Solar"
    When I choose "Swap" in the arrange bar
    Then "Heat" lies at 700, 230 and "Solar" at 100, 200
    And the history has one entry for it, "Swapped 2 objects"

  @extended
  Scenario: Swap needs exactly two objects
    Given I select "Heat", "Rail" and "Solar"
    When I choose "Swap" in the arrange bar
    Then nothing moves, and a screen reader hears "Swap needs exactly two objects"

  @core
  Scenario: Relative to the content area, the objects line up with the layout's margins
    Given the slide "Opening" follows a layout whose title and body placeholders lie from 100 to 1500 across
    And "Heat", "Rail" and "Solar" are selected
    When I choose "relative to the content area"
    Then the content area is outlined, dashed, on the slide
    When I choose "Align right edges"
    Then all three have their right edge at 1500

  @extended
  Scenario: A layout without placeholders has no content area: the bar goes by the slide
    Given the slide "Opening" follows the basic layout
    And "Heat" and "Rail" are selected
    When I choose "relative to the content area" and then "Align centres"
    Then the centres of "Heat" and "Rail" both lie on the slide's centre line

  @core @must-not-break:E10.37
  Scenario: Relative to the grid, each object goes to the grid line nearest to it
    Given "Heat" lies at 130, 210 and "Rail" at 420, 240
    And "Heat" and "Rail" are selected
    When I choose "relative to the grid" and then "Align left edges"
    Then "Heat" lies at 150, 210 and "Rail" at 400, 240
    And a screen reader hears "2 objects aligned at left on the grid"

  @extended
  Scenario: Distribute relative to the slide: the outer objects go to the slide's edges
    Given "Heat", "Rail" and "Solar" are selected
    When I choose "relative to the slide" and then "Distribute horizontally"
    Then "Heat" lies at the slide's left edge, "Solar" at its right edge, and "Rail" midway between them

  @extended
  Scenario: Pointing at a distribute button previews it
    Given "Rail" lies at 350, 260 instead
    And I select "Heat", "Rail" and "Solar"
    When I point at "Distribute horizontally"
    Then a dashed ghost shows "Rail" at 400, 260, and nothing has moved

  @extended
  Scenario: One object alone shows no arrange bar
    Given only "Rail" is selected
    Then there is no arrange bar, and Format ▸ Arrange offers no aligning either (D2511)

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
