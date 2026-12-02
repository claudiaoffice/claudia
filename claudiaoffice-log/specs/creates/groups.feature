# Several objects at once, and groups of objects (E10.34; the design is in notes/e10-1-order-and-groups.md and
# notes/e10-1-architecture.md). Reviewed by the owner 2026-12-01, every proposal accepted; decisions D1745 to D1751, D1755.
# Bound 2026-12-01 (step 3 of the build order, several objects at once): tests/e2e/specs/test_groups.py. The scenarios
# of groups skip until their steps are built (step 4 and later).
Feature: I choose several objects, put them together as a group and take the group apart again
  A group is an object made of other objects, its members. It moves, turns, scales, is held and is copied as one, it
  has a name of its own, and it can be a member of another group. Several objects can be chosen at once, and a group is
  made from the menu or by dropping one row of the objects list on another.

  Background:
    Given a new creates presentation "pitch" in which I am Ann, an owner
    And on its slide "Opening" lie the shapes "Head", "Arm" and "Body", from the front, overlapping at one spot

  # ---------------------------------------------------------------- several objects at once

  @core @firefox
  Scenario: Shift and a click add an object to the selection, and the selection moves as one
    Given "Head" is selected
    When I press "Body" with Shift held
    Then "Head" and "Body" are both selected
    When I drag "Body" 100 units to the right
    Then "Head" and "Body" have both moved 100 units to the right, as one entry in the history

  @core
  Scenario: Delete takes away everything selected, and undo brings it back
    Given "Head" and "Body" are selected
    When I press Delete
    Then only "Arm" is left on the slide, and the history has one entry for it
    When I undo
    Then "Head", "Arm" and "Body" are back, in their order

  @extended
  Scenario: A frame drawn on the slide takes what lies wholly inside it
    When I drag a frame on the empty slide that holds "Head" and "Arm" wholly and "Body" only in part
    Then "Head" and "Arm" are selected, and "Body" is not

  @extended
  Scenario: Select all objects
    When I choose Edit ▸ Select all objects
    Then "Head", "Arm" and "Body" are selected

  @extended
  Scenario: Several objects cannot be scaled or turned until they are a group
    When I select "Head" and "Body"
    Then their frames show no handles to scale and no turn handle
    And Format offers Group, and not Rotate by…

  @extended @two-users
  Scenario: What I have selected is held for me
    Given I have selected "Head" and "Body"
    When Ben, an editor, presses "Body"
    Then Ben is told that I hold it, and he cannot move it

  # ---------------------------------------------------------------- group and ungroup

  @core @firefox @must-not-break:E10.34
  Scenario: Group makes one object that moves as one, for good
    Given "Head" and "Body" are selected
    When I choose Format ▸ Group
    Then one object "Group 1" is selected, its frame around "Head" and "Body"
    And the history has one entry for it
    When I drag "Group 1" 100 units down
    Then "Head" and "Body" have both moved 100 units down, as one entry in the history
    When I reload the page
    Then "Group 1" is still there, with "Head" and "Body" in it

  @core
  Scenario: The group lies where its front-most member lay
    Given "Head" and "Body" are selected
    When I choose Format ▸ Group
    Then "Group 1" lies in front of "Arm"
    And inside "Group 1" "Head" lies in front of "Body"

  @core
  Scenario: Ungroup gives the members back as they were
    Given "Head" and "Body" are a group "Group 1"
    When I select "Group 1" and choose Format ▸ Ungroup
    Then "Head" and "Body" are on the slide with their names, at their places and in their order, and "Group 1" is gone
    And the history has one entry for it
    When I undo
    Then "Group 1" is back, with "Head" and "Body" in it

  @extended
  Scenario: Group is offered only for two or more objects
    Given "Head" is selected
    When I open Format
    Then Group is not there

  @extended
  Scenario: A press on a member selects its group; Enter goes inside
    Given "Head" and "Body" are a group "Group 1"
    When I press "Head"
    Then "Group 1" is selected
    When I press Enter
    Then "Head" is selected inside "Group 1", the rest of the slide is veiled, and the bar says "Opening ▸ Group 1"
    When I press Esc
    Then "Group 1" is selected again, and the veil is gone

  @extended
  Scenario: A group can be a member of another group
    Given "Head" and "Body" are a group "Group 1"
    When I select "Group 1" and "Arm" and choose Format ▸ Group
    Then "Group 2" holds "Group 1" and "Arm"
    When I ungroup "Group 2"
    Then "Group 1" and "Arm" are on the slide, and "Group 1" still holds "Head" and "Body"

  @extended
  Scenario: Groups go eight deep at most
    Given a group whose members nest eight groups deep
    When I select it together with "Arm" and choose Format ▸ Group
    Then a notice says "Groups go eight deep at most", and nothing changes

  @extended
  Scenario: Delete on a group takes away its members too
    Given "Head" and "Body" are a group "Group 1"
    When I select "Group 1" and press Delete
    Then only "Arm" is left on the slide
    When I undo
    Then "Group 1" is back, with "Head" and "Body" in it

  @extended
  Scenario: Scaling a group scales the frames and places, not the words or the lines
    Given "Head" and "Body" are a group "Group 1", and "Body" holds words of size 24 inside a line 2 wide
    When I make "Group 1" twice as wide and twice as tall by a corner
    Then "Head" and "Body" are twice as large, and as far from each other as twice the distance before
    And the words of "Body" are still of size 24, and its line is still 2 wide

  @extended
  Scenario: A viewer cannot group
    Given Ann made me a viewer of "pitch"
    When I select "Head" and "Body" and press the key of Group
    Then a notice says "Only editors and owners can group or arrange objects."

  @extended @pending:e10.4
  Scenario: An object that follows a placeholder of the layout cannot be grouped
    Given the slide's title follows the title placeholder of its layout
    When I select the title and "Head"
    Then Format does not offer Group, and its key says why

  # ---------------------------------------------------------------- turning

  @core
  Scenario: A group turns as one, and turns back exactly
    Given "Head" and "Body" are a group "Group 1", and "Body" is turned by 10°
    When I turn "Group 1" to 30°
    Then "Head" and "Body" turn about the centre of "Group 1", and "Body" still lies at 10° to the group
    And Rotate by… shows 30° for "Group 1"
    When I turn "Group 1" back to 0°
    Then "Head" and "Body" lie exactly where they lay before, "Body" at 10°

  # The next four scenarios wait for a chart (or a table) on a slide of creates, which E10.1 does not bring: they stay out
  # of E10.1 (owner, 2026-12-01) and unbound until a story puts charts on slides. The rule itself is built and tested
  # in the core (`can_turn_object`, `stiff_kind`).
  @core
  Scenario: A group with a chart does not turn
    Given a chart "Sales" and "Head" are a group "Group 1"
    When I select "Group 1"
    Then it has handles to scale and no turn handle, and Format does not offer Rotate by…
    When I press the key of Rotate
    Then a notice says "A group with a chart does not turn."

  @extended
  Scenario: A chart in a group anywhere inside takes the turn away from every group around it
    Given a group "Outer" holds "Arm" and a group "Inner", and "Inner" holds a table and "Head"
    When I select "Outer"
    Then it has no turn handle, and the key of Rotate says "A group with a table does not turn."

  @extended
  Scenario: A turned group cannot take a chart
    Given "Head" and "Body" are a group "Group 1" turned by 30°, and a chart "Sales" is on the slide
    When I drop the row of "Sales" on the row of "Group 1" in the list "Objects here"
    Then a notice says "A turned group cannot hold a chart.", and nothing changes

  @extended
  Scenario: A group with a chart starts upright; its turn handle comes back when the chart leaves
    Given "Head" is turned by 30°, and a chart "Sales" is on the slide
    When I group "Head", "Body" and "Sales"
    Then "Group 1" stands upright and has no turn handle, and "Head" is still turned by 30°
    When I drag the row "Sales" out of "Group 1" in the list "Objects here"
    Then "Group 1" has its turn handle again, at 0°

  # ---------------------------------------------------------------- held by someone else

  @core @two-users
  Scenario: A group a colleague holds is held whole
    Given "Head" and "Body" are a group "Group 1", and Ben, an editor, has selected it
    When I press "Head"
    Then I am told that Ben holds "Group 1", and "Head" is not selected
    And Format offers me neither Ungroup nor Arrange for it

  @extended @two-users
  Scenario: Select all and a frame leave out a group a colleague holds, and say so
    Given "Head" and "Body" are a group "Group 1", and Ben, an editor, has selected it
    When I choose Edit ▸ Select all objects
    Then only "Arm" is selected, and a notice says that "Group 1" is held by Ben

  # ---------------------------------------------------------------- copy, cut and paste

  @core
  Scenario: A copied group is pasted whole, with names of its own
    Given "Head" and "Body" are a group "Group 1"
    When I select "Group 1", copy it and paste it
    Then a second group lies on the slide in front of everything, one step of the grid lower and to the right, with two members that look like "Head" and "Body"
    And they are called "Group 2", "Shape 1" and "Shape 2", the first free names of their kinds
    And the history has one entry for the paste

  @extended
  Scenario Outline: Cut and Copy work for a <kind>
    Given a <kind> is selected
    When I open its menu
    Then it offers Cut and Copy

    Examples:
      | kind     |
      | shape    |
      | text box |
      | picture  |
      | group    |

  # ---------------------------------------------------------------- groups made in the objects list

  @core
  Scenario: Dropping a row on the middle of another row makes a group
    Given the list "Objects here" is open where the three shapes overlap
    When I drag the row "Body" onto the middle of the row "Head" and rest there
    Then the list shows "Head" and "Body" framed together as a new row "Group 1", and the slide outlines both
    When I let go
    Then "Group 1" holds "Head" and "Body", and lies in front of "Arm"
    And a notice says "Group 1 made from Head and Body" and offers Undo
    And the history has one entry for it

  @extended
  Scenario: Passing over rows makes nothing
    Given the list "Objects here" is open where the three shapes overlap
    When I drag the row "Body" up past "Arm" and "Head" without resting and let go above "Head"
    Then "Body" lies in front of the others, and no group was made

  @extended
  Scenario: An object dropped on a group joins it
    Given "Head" and "Arm" are a group "Group 1"
    When I drop the row "Body" on the row "Group 1" in the list "Objects here"
    Then "Group 1" holds "Head", "Arm" and "Body", "Body" as the last member
    And the notice offers "New group of both"
    When I choose "New group of both"
    Then "Group 2" holds "Group 1" and "Body", and "Group 1" holds "Head" and "Arm"

  @extended
  Scenario: An object dropped on a member makes a group inside the group
    Given "Head" and "Arm" are a group "Group 1", open in the list "Objects here"
    When I drop the row "Body" on the row "Arm"
    Then "Group 1" holds "Head" and "Group 2", and "Group 2" holds "Arm" and "Body"

  @core
  Scenario: A member dragged out of its group leaves it; a group of two goes away
    Given "Head", "Arm" and "Body" are a group "Group 1", open in the list "Objects here"
    When I drag the row "Body" to the left, below "Group 1", and let go
    Then "Body" lies on the slide behind "Group 1", and "Group 1" holds "Head" and "Arm"
    When I drag the row "Arm" out in the same way
    Then "Group 1" is gone, and a notice says "Group 1 had one object left and is gone."

  @extended @two-users
  Scenario: A row a colleague holds is no place to drop on
    Given Ben, an editor, has selected "Head"
    When I drag the row "Body" onto the middle of the row "Head" in the list "Objects here"
    Then the list shows only a line, and letting go moves "Body" without making a group

  @core
  Scenario: A group made by keyboard
    Given the list "Objects here" is open where the three shapes overlap, with "Head" focused
    When I press Shift+↓ and then the key of Group
    Then "Group 1" holds "Head" and "Arm", and I hear "Group 1 made from Head and Arm"

  # ---------------------------------------------------------------- office files
  # An odp group (draw:g) has no turn of its own: a turned group is written as its members, turned where they lie, and
  # comes back upright (owner, 2026-12-02). A group in a file that holds something the model does not show stays
  # whole in the file, as a table does (owner, 2026-12-02).

  @core @io:packages/claudia-creates-io/tests/test_groups_files.py
  Scenario: Groups go through pptx as groups
    Given "Head" and "Body" are a group "Group 1", and "Group 1" and "Arm" are a group "Group 2" turned by 20°
    When I export the presentation as pptx and import the file
    Then "Group 2" holds "Group 1" and "Arm", and is turned by 20°
    And "Group 1" holds "Head" and "Body", and every object lies where it lay

  @core @io:packages/claudia-creates-io/tests/test_groups_files.py
  Scenario: Groups go through odp as groups, and a turned group comes back upright
    Given "Head" and "Body" are a group "Group 1", and "Group 1" and "Arm" are a group "Group 2" turned by 20°
    When I export the presentation as odp
    Then the export reports that the turn of a group is not kept
    When I import the file
    Then "Group 2" holds "Group 1" and "Arm", and stands upright
    And "Group 1" holds "Head" and "Body", and every object lies where it lay, turned as it was

  @core @io:packages/claudia-creates-io/tests/test_groups_files.py
  Scenario Outline: A group from another program comes in as a group
    Given a <format> file written by <program> with a group of a circle and a triangle
    When I import it
    Then the slide has a group that holds the circle and the triangle, and the import reports no loss for it

    Examples:
      | format | program     |
      | pptx   | PowerPoint  |
      | odp    | LibreOffice |

  @extended @io:packages/claudia-creates-io/tests/test_groups_files.py
  Scenario Outline: A group with something the model does not show stays whole in the file
    Given a <format> file with a group of a circle and <thing>
    When I import it
    Then the slide shows neither of them, and the import reports a group

    Examples:
      | format | thing   |
      | pptx   | a chart |
      | odp    | a star  |

  @core @io:packages/claudia-creates-io/tests/test_groups_files.py
  Scenario Outline: The order of the objects is written into an imported <format> file
    Given a <format> file with a circle, a table and a triangle, each in front of the one before
    When I import it, bring the circle to the front and export the presentation onto the file
    Then the file has the triangle, the circle and the table, from the back to the front

    Examples:
      | format |
      | pptx   |
      | odp    |

  @core @io:packages/claudia-creates-io/tests/test_groups_files.py
  Scenario Outline: Grouping and ungrouping are written into an imported <format> file
    Given a <format> file with a circle, a table and a triangle, each in front of the one before
    When I import it, group the circle and the triangle and export the presentation onto the file
    Then the file has a group of the circle and the triangle, and the table in front of it
    And every object lies where it lay
    Given a <format> file with a table and, in front of it, a group of a circle and a triangle
    When I import it, ungroup the group and export the presentation onto the file
    Then the file has the table, the circle and the triangle, from the back to the front, each where it lay

    Examples:
      | format |
      | pptx   |
      | odp    |
