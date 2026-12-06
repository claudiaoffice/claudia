# What is always true of an object in a computes workbook (the composes invariants, for computes)
@invariant
Feature: Every object in a computes workbook behaves like an object
  Whatever kind of object a person puts into a workbook, a few things are always true. They are written once here and run
  for each kind; a new kind of object is added as a row of `Examples` and must pass all of them before it is called
  done. The pilot has the picture and the LaTeX container on a sheet, and the text box and the shape (a rectangle) on a
  slide tab (E6.31), which is drawn as a creates slide is. The chart is tested on its own. `<where>` is where the object
  is put: on a sheet with its top left corner at a cell, or on a slide tab.

  Background:
    Given a new computes workbook "budget" in which I am Ann, an owner
    And the sheet "Sheet1" has the numbers 4, 8 and 15 in A1:A3
    And the workbook has a slide tab "Board" after "Sheet1"

  # ---------------------------------------------------------------- it is there once

  @core @firefox
  Scenario Outline: A new <kind> is shown exactly once
    When I insert a <kind> <where>
    Then the <kind> is shown once, <where>
    And the <kind> is in the list of things I can refer to with "#" in the chat, once
    And the cells A1:A3 are as they were

    Examples:
      | kind      | where             |
      | picture   | at B5 on "Sheet1" |
      | container | at B5 on "Sheet1" |
      | text box  | on "Board"        |
      | shape     | on "Board"        |

  @core @firefox
  Scenario Outline: A <kind> is still there once after the page is reloaded
    Given I have inserted a <kind> <where>
    When I reload the page and open "budget" again
    Then the <kind> is shown once, <where>

    Examples:
      | kind      | where             |
      | picture   | at B5 on "Sheet1" |
      | container | at B5 on "Sheet1" |
      | text box  | on "Board"        |
      | shape     | on "Board"        |

  @core
  Scenario Outline: A <kind> is still there once after the connection drops and comes back
    Given I have inserted a <kind> <where>
    When the connection to the server is lost and comes back
    Then the <kind> is shown once, <where>
    And I can still work in the <kind>

    Examples:
      | kind      | where             |
      | picture   | at B5 on "Sheet1" |
      | container | at B5 on "Sheet1" |
      | text box  | on "Board"        |
      | shape     | on "Board"        |

  @extended
  Scenario Outline: A <kind> is shown on its own tab only, and once in the print preview
    Given I have inserted a <kind> <where>
    When I go to another tab and back
    Then the <kind> is shown once, <where>, and on no other tab
    When I open the print preview
    Then the <kind> is shown once on the pages

    Examples:
      | kind      | where             |
      | picture   | at B5 on "Sheet1" |
      | container | at B5 on "Sheet1" |
      | text box  | on "Board"        |
      | shape     | on "Board"        |

  # ---------------------------------------------------------------- I can work in it

  # Moving, resizing and turning every kind with the mouse and the keyboard is web/e2e/objects.cjs's, in every app.
  @core
  Scenario Outline: I can work in a new <kind> straight away
    When I insert a <kind> <where>
    Then I can work in the <kind> with the mouse
    And I can work in the <kind> with the keyboard alone, and leave it again with the keyboard alone
    And what I did is shown in the <kind> and nowhere else in the workbook

    Examples:
      | kind      | where             |
      | picture   | at B5 on "Sheet1" |
      | container | at B5 on "Sheet1" |

    # UX-133: a space typed after the words a text box or a shape already has is lost (a slide's words, as in creates).
    @pending:UX-133
    Examples:
      | kind     | where      |
      | text box | on "Board" |
      | shape    | on "Board" |

  @core
  Scenario Outline: Typing in the cells around a <kind> does not move or copy it
    Given I have inserted a <kind> <where>
    When I type 16 into A4 and "Total" into B4
    Then the <kind> is shown once, <where>

    Examples:
      | kind      | where             |
      | picture   | at B5 on "Sheet1" |
      | container | at B5 on "Sheet1" |

  # The same as on a creates slide: a text box laid over it (the owner, 2026-12-04).
  @core
  Scenario Outline: Going to another tab and back, and writing in a new text box on top of it, does not move or copy a <kind>
    Given I have inserted a <kind> <where> and worked in it
    When I go to "Sheet1" and back to "Board"
    And I insert a text box on top of the <kind>, covering it, and type "Over" into it
    Then the <kind> is shown once, <where>, as I left it
    And "Over" is shown in the new text box and nowhere else

    Examples:
      | kind     | where      |
      | text box | on "Board" |
      | shape    | on "Board" |

  # UX-53: an object keeps its place in pixels when the rows and columns before it change; it should stay over its cells.
  @extended @pending:UX-53
  Scenario Outline: Changing the rows or columns before a <kind> keeps it over the same cells
    Given I have inserted a <kind> at B5 on "Sheet1", covering B5 to D10
    When I <change>
    Then the <kind> covers <covers>
    And the <kind> is shown once

    Examples:
      | kind      | change                              | covers    |
      | picture   | insert two rows above row 5         | B7 to D12 |
      | picture   | insert two columns left of column B | D5 to F10 |
      | picture   | make row 5 twice as high            | B5 to D10 |
      | container | insert two rows above row 5         | B7 to D12 |
      | container | insert two columns left of column B | D5 to F10 |
      | container | make row 5 twice as high            | B5 to D10 |

  # ---------------------------------------------------------------- history

  @core @firefox
  Scenario Outline: Undo takes a <kind> away, redo brings it back
    Given I have inserted a <kind> <where>
    When I undo
    Then there is no <kind> in the workbook
    When I redo
    Then the <kind> is shown once, <where>
    And the history shows one entry for adding it

    Examples:
      | kind      | where             |
      | picture   | at B5 on "Sheet1" |
      | text box  | on "Board"        |
      | shape     | on "Board"        |

    # UX-129: drawing a container is an undo step of its own.
    @pending:UX-129
    Examples:
      | kind      | where             |
      | container | at B5 on "Sheet1" |

  @core
  Scenario Outline: A removed <kind> is gone everywhere, and undo brings it back as it was
    Given I have inserted a <kind> <where> and worked in it
    When I remove the <kind>
    Then there is no <kind> in the workbook, in the "#" list, or in the print preview
    When I reload the page and open "budget" again
    Then there is no <kind> in the workbook
    When I undo
    Then the <kind> is shown once as I left it

    Examples:
      | kind      | where             |
      | picture   | at B5 on "Sheet1" |
      | text box  | on "Board"        |
      | shape     | on "Board"        |
      | container | at B5 on "Sheet1" |

  # ---------------------------------------------------------------- other people

  @core @two-users
  Scenario Outline: A colleague sees a new <kind> once, and sees what I do in it
    Given Ben, an editor, has the workbook open as well
    When I insert a <kind> <where> and work in it
    Then Ben sees the <kind> once, <where>, as I left it
    When Ben reloads the page
    Then Ben sees the <kind> once

    Examples:
      | kind      | where             |
      | picture   | at B5 on "Sheet1" |
      | container | at B5 on "Sheet1" |
      | text box  | on "Board"        |
      | shape     | on "Board"        |

  @extended @two-users
  Scenario Outline: A reader can see a <kind> but not change it
    Given I have inserted a <kind> <where> and worked in it
    And Cleo, a reader, has the workbook open
    Then Cleo sees the <kind> once
    And Cleo cannot change anything in the <kind>
    And the entries for changing a <kind> are not offered to Cleo or are shown as unavailable

    Examples:
      | kind      | where             |
      | picture   | at B5 on "Sheet1" |
      | container | at B5 on "Sheet1" |
      | text box  | on "Board"        |
      | shape     | on "Board"        |

  # ---------------------------------------------------------------- names and description

  @extended
  Scenario Outline: A <kind> has a name nobody else has, and a description for people who cannot see it
    When I insert a <kind> <where>
    Then the <kind> has a name
    And that name is different from the name of every other thing in the workbook, the tabs included
    When I give it a description
    Then a screen reader reads the <kind> by its name and its description

    # UX-126: a screen reader hears the kind and the description as an object's name, not its own name.
    @pending:UX-126
    Examples:
      | kind      | where             |
      | picture   | at B5 on "Sheet1" |
      | container | at B5 on "Sheet1" |
      | text box  | on "Board"        |
      | shape     | on "Board"        |

  # ---------------------------------------------------------------- files

  @extended
  Scenario Outline: A <kind> survives saving as <format> and opening that file as a new workbook
    Given I have inserted a <kind> <where>, worked in it and given it the name "Mine"
    When I download the workbook as <format> and open that file as a new workbook
    Then the new workbook has the <kind> once, <where>, as I left it, called "Mine"

    Examples:
      | kind      | where             | format       |
      | picture   | at B5 on "Sheet1" | OpenDocument |
      | picture   | at B5 on "Sheet1" | Excel        |
      | text box  | on "Board"        | OpenDocument |
      | text box  | on "Board"        | Excel        |
      | shape     | on "Board"        | OpenDocument |
      | shape     | on "Board"        | Excel        |

    # UX-136: the picture a container is written as is not shown when the file is opened again.
    @pending:UX-136
    Examples:
      | kind      | where             | format       |
      | container | at B5 on "Sheet1" | OpenDocument |
      | container | at B5 on "Sheet1" | Excel        |

  # A file brought in and kept (D460) is written again with what was added, so that what claudia's model does not hold
  # is not lost on export (the owner, 2026-12-04; CODE-66, CODE-70).
  @extended
  Scenario Outline: A <kind> added to an opened <format> file is in that file when it is downloaded again
    Given I have opened a <format> file with numbers in A1:A3 and something claudia does not show, and kept the file
    When I insert a <kind> at B5 on its first sheet and download the workbook as <format>
    Then the file has the <kind> once, on its first sheet, at B5
    And what the file had that claudia does not show is still in it
    And the Export dialog does not say that the <kind> is not in the file

    Examples:
      | kind      | format       |
      | picture   | OpenDocument |
      | picture   | Excel        |
      | container | OpenDocument |
      | container | Excel        |

  # ---------------------------------------------------------------- copy and paste

  # D1229: the object clipboard of computes holds pictures only, and the menu says so (UX-48).
  @core
  Scenario Outline: Copy and paste gives a second <kind>, shown once, with a name of its own
    Given I have inserted a <kind> <where> and worked in it
    When I copy the <kind> and paste it
    Then the <kind> and its copy are each shown once
    And the copy shows what I put in the <kind>
    And the copy has a name of its own

    Examples:
      | kind    | where             |
      | picture | at B5 on "Sheet1" |

    @pending:UX-48
    Examples:
      | kind      | where             |
      | container | at B5 on "Sheet1" |
      | text box  | on "Board"        |
      | shape     | on "Board"        |
