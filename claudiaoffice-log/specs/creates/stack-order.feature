# The order in which objects lie over one another on a slide (E10.33; the design is in notes/e10-1-order-and-groups.md and
# notes/e10-1-architecture.md). Reviewed by the owner 2026-12-01, every proposal accepted; decisions D1740 to D1744, D1753.
# Bound 2026-12-01 (step 2 of the build order): the star of the last scenario became a triangle, because a star is not
# one of claudia's shapes and stays beyond-claudia content; the history entry is the command's own summary, which names
# no object (UX-106). Both confirmed by the owner 2026-12-01.
# Step 5 (2026-12-01): "A right press on a single object opens its menu" pressed "Front", whose Arrange cannot hold Bring
# to front (it is in front already, and an entry that changes nothing is not shown, the outline below); it presses
# "Middle", whose Arrange holds all three. To be confirmed by the owner.
Feature: I put an object in front of or behind the others, and see and change the order of what lies at a spot
  The objects of a slide lie over one another in one order, the object stack, front first. Bring to front and Send to
  back change it in one press. Where more than one object lies under the pointer, a right press lists them, front
  first, and dragging a row changes the order. Everybody sees the same order, and it survives a reload, an undo and
  the office files.

  Background:
    Given a new creates presentation "pitch" in which I am Ann, an owner
    And on its slide "Opening" the shapes "Back", "Middle" and "Front" overlap at one spot, put there in that order

  # ---------------------------------------------------------------- one press

  @core @firefox @must-not-break:E10.33
  Scenario: Bring to front puts an object in front, for good
    Given "Back" is selected
    When I choose Format ▸ Arrange ▸ Bring to front
    Then "Back" is drawn over "Front" and "Middle"
    And the history has one entry, "Brought an object to the front: 3 → 1 of 3"
    When I reload the page
    Then "Back" is still drawn over "Front" and "Middle"

  @core
  Scenario: Send to back, and undo
    Given "Front" is selected
    When I choose Send to back in the object's menu
    Then "Front" is drawn under "Middle" and "Back"
    When I undo
    Then "Front" is drawn over the other two again

  @core @two-users
  Scenario: A colleague sees the new order at once
    Given Ben, an editor, has "pitch" open on "Opening"
    When I bring "Back" to front
    Then Ben sees "Back" drawn over "Front" and "Middle"

  @extended
  Scenario Outline: An Arrange command that would change nothing is not shown
    Given "<object>" is selected
    When I open Format ▸ Arrange
    Then "<shown>" is there, and "<not shown>" is not

    Examples:
      | object | shown          | not shown      |
      | Front  | Send to back   | Bring to front |
      | Back   | Bring to front | Send to back   |

  @extended
  Scenario: The key of a command that is not shown says why
    Given "Front" is selected
    When I press the key of Bring to front
    Then a notice says "Front is already in front"
    And nothing is added to the history

  @extended
  Scenario: A viewer cannot change the order
    Given Ann made me a viewer of "pitch"
    When I select "Back" and press the key of Bring to front
    Then a notice says "Only editors and owners can group or arrange objects."
    And "Back" still lies at the back

  # ---------------------------------------------------------------- the objects that lie at a spot

  @core @firefox
  Scenario: A right press where several objects lie lists them, front first
    Given "Middle" is selected
    When I press the right button where all three overlap
    Then the list "Objects here" opens, and no object's menu
    And its rows are "Front", "Middle" and "Back", in this order, the top one marked FRONT and the last one BACK
    And "Middle" is still the only object selected

  @extended
  Scenario: A right press on a single object opens its menu
    When I press the right button on a part of "Middle" that covers nothing
    Then the object's menu of "Middle" opens
    And its Arrange holds Bring to front, Send to back and Objects here…

  @extended
  Scenario: A picture that fills the slide counts like any other object
    Given a picture as large as the slide lies behind the three shapes
    When I press the right button on a part of "Front" that covers nothing else but the picture
    Then the list "Objects here" opens with the rows "Front" and the picture

  @core
  Scenario: Dragging a row changes the order
    Given the list "Objects here" is open where all three overlap
    When I drag the row "Back" above the row "Front"
    Then a line shows where it would land, and the slide shows "Back" in front while the line is there
    When I let go
    Then "Back" is drawn over the other two, and the history has one entry for it

  @extended
  Scenario: Esc while dragging puts everything back
    Given I am dragging the row "Back" above the row "Front" in the list "Objects here"
    When I press Esc
    Then the rows and the slide show the order as it was, and nothing is added to the history

  @extended
  Scenario: Only the objects listed change places
    Given a shape "Far", elsewhere on the slide, lies between "Middle" and "Back" in the stack
    When I drag the row "Back" to the top of the list "Objects here" where the three overlap
    Then "Back" lies in front of "Front" and "Middle"
    And "Far" is still the third object of four from the front

  @extended
  Scenario: A row in the list shows its object on the slide
    Given the list "Objects here" is open where all three overlap
    When I point at the row "Back"
    Then the outline of "Back" is drawn on the slide, also where the others cover it

  @extended
  Scenario Outline: A press on a row
    Given the list "Objects here" is open where all three overlap
    When I press the <button> button on the row "Middle"
    Then <what happens>

    Examples:
      | button | what happens                                              |
      | left   | "Middle" is selected and the list closes                  |
      | right  | the object's menu of "Middle" opens, the list stays below |

  @extended @two-users
  Scenario: An object a colleague holds can be passed, not moved
    Given Ben, an editor, has selected "Middle"
    When I open the list "Objects here" where all three overlap
    Then the row "Middle" shows Ben's colour and has no grip
    When I drag the row "Back" to the top, past "Middle"
    Then "Back" is in front, and "Middle" kept its place

  # ---------------------------------------------------------------- without a pointer (BITV 2.1.1)

  @core
  Scenario: The list by keyboard
    Given "Middle" is selected
    When I press Shift+F10
    Then the list "Objects here" opens for the middle of "Middle", with its row focused
    When I press Alt+↑
    Then "Middle" is in front, and I hear "Middle, 1 of 3 from the front"
    When I press Enter
    Then the list closes, and "Middle" is selected and drawn over the others

  @core
  Scenario: Select next object walks from the front to the back
    Given nothing is selected
    When I choose Edit ▸ Select next object
    Then "Front" is selected, and the status line says "1 of 3 from the front"
    When I choose it twice more
    Then "Back" is selected, and the status line says "3 of 3 from the front"
    When I choose it once more
    Then "Front" is selected again

  @extended
  Scenario: Tab walks the same way
    Given nothing is selected and the slide has the focus
    When I press Tab three times
    Then "Front", "Middle" and "Back" were selected in this order

  @extended @app:computes
  Scenario: In computes, Select next object walks from the front too
    Given a sheet on which a picture "Back" and a picture "Front" overlap, put there in that order
    And nothing is selected
    When I press Ctrl+Alt+Page Down
    Then "Front" is selected

  # ---------------------------------------------------------------- reading and files

  @extended
  Scenario: A screen reader, the search and the ai read the slide front first
    Given "Back", "Middle" and "Front" hold the words "three", "two" and "one"
    When I search the presentation for "o"
    Then the results on "Opening" are "one", then "two"
    And a screen reader reads "one", "two", "three"

  @core @io:packages/claudia-creates-io/tests/test_stack_order_files.py
  Scenario Outline: The order survives <format>
    Given I have brought "Back" to front
    When I export the presentation as <format> and import the file
    Then the objects lie in this order from the front: "Back", "Front", "Middle"

    Examples:
      | format |
      | pptx   |
      | odp    |

  @extended @io:packages/claudia-creates-io/tests/test_stack_order_files.py
  Scenario Outline: A file from another program keeps its order
    Given a <format> file written by <program> in which a triangle lies over a circle
    When I import it
    Then the triangle is drawn over the circle, and the list "Objects here" shows the triangle first

    Examples:
      | format | program     |
      | pptx   | PowerPoint  |
      | odp    | LibreOffice |
