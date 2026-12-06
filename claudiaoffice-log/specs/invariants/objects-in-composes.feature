@invariant
Feature: Every object in a composes text behaves like an object
  Whatever kind of object a person puts into a text, a few things are always true. They are written once here and run
  for each kind; a new kind of object (text box, picture, shape, diagram, table of contents, ...) is added as a row of
  `Examples` and must pass all of them before it is called done. The pilot has the table, the text box, the shape (a
  rectangle), the picture and the LaTeX container; what "working in" each means is in the step code (a table: words in
  its boxes; a text box and a shape: words in it; a picture: moving it and making it larger; a container: its source).

  Background:
    Given a new composes document "report" in which I am Ann, an owner
    And the text has the paragraphs "Before" and "After"
    And my caret is at the end of "Before"

  # ---------------------------------------------------------------- it is there once

  @core @firefox
  Scenario Outline: A new <kind> is shown exactly once
    When I insert a <kind>
    Then the <kind> is shown once, between "Before" and "After"
    And the <kind> is in the list of things I can refer to with "#" in the chat, once
    And the paragraphs "Before" and "After" are as they were

    Examples:
      | kind      |
      | table     |
      | text box  |
      | shape     |
      | picture   |
      | container |

  @core @firefox
  Scenario Outline: A <kind> is still there once after the page is reloaded
    Given I have inserted a <kind>
    When I reload the page and open "report" again
    Then the <kind> is shown once, between "Before" and "After"

    Examples:
      | kind      |
      | table     |
      | text box  |
      | shape     |
      | picture   |
      | container |

  @core
  Scenario Outline: A <kind> is still there once after the connection drops and comes back
    Given I have inserted a <kind>
    When the connection to the server is lost and comes back
    Then the <kind> is shown once, between "Before" and "After"
    And I can still work in the <kind>

    Examples:
      | kind      |
      | table     |
      | text box  |
      | shape     |
      | picture   |
      | container |

  @extended
  Scenario Outline: A <kind> is shown once in every view
    Given I have inserted a <kind>
    When I switch to the page view
    Then the <kind> is shown once
    When I open the print preview
    Then the <kind> is shown once on the pages
    When I switch back to the flow view
    Then the <kind> is shown once

    Examples:
      | kind      |
      | table     |
      | text box  |
      | shape     |
      | picture   |
      | container |

  # ---------------------------------------------------------------- I can work in it

  @core @firefox
  Scenario Outline: I can work in a new <kind> straight away
    When I insert a <kind>
    Then I can work in the <kind> with the mouse
    And I can work in the <kind> with the keyboard alone, and leave it again with the keyboard alone
    And what I did is shown in the <kind> and nowhere else on the page

    Examples:
      | kind      |
      | table     |
      | picture   |
      | container |

    # UX-127: Enter on a text box or a shape reached with Tab only selects it.
    @pending:UX-127
    Examples:
      | kind     |
      | text box |
      | shape    |

  @core
  Scenario Outline: Typing before and after a <kind> does not move or copy it
    Given I have inserted a <kind>
    When I type " and more" at the end of "Before"
    And I type "First " at the start of "After"
    Then the <kind> is shown once, between "Before and more" and "First After"

    Examples:
      | kind      |
      | table     |
      | text box  |
      | shape     |
      | picture   |
      | container |

  # ---------------------------------------------------------------- history

  @core @firefox
  Scenario Outline: Undo takes a <kind> away, redo brings it back
    Given I have inserted a <kind>
    When I undo
    Then there is no <kind> in the text
    When I redo
    Then the <kind> is shown once, between "Before" and "After"
    And the history shows one entry for adding it

    Examples:
      | kind      |
      | table     |
      | text box  |
      | shape     |
      | picture   |

    # UX-129: drawing a container is an undo step of its own.
    @pending:UX-129
    Examples:
      | kind      |
      | container |

  @core
  Scenario Outline: A removed <kind> is gone everywhere, and undo brings it back as it was
    Given I have inserted a <kind> and worked in it
    When I remove the <kind>
    Then there is no <kind> in the text, in the "#" list, or in the print preview
    When I reload the page and open "report" again
    Then there is no <kind> in the text
    When I undo
    Then the <kind> is shown once as I left it

    Examples:
      | kind      |
      | table     |
      | text box  |
      | shape     |
      | picture   |

    # UX-129: a drawing that ends after the container was removed is the step Undo takes back.
    @pending:UX-129
    Examples:
      | kind      |
      | container |

  # ---------------------------------------------------------------- other people

  @core @two-users
  Scenario Outline: A colleague sees a new <kind> once, and sees what I do in it
    Given Ben, an editor, has the document open as well
    When I insert a <kind> and work in it
    Then Ben sees the <kind> once, between "Before" and "After", as I left it
    When Ben reloads the page
    Then Ben sees the <kind> once

    Examples:
      | kind      |
      | table     |
      | text box  |
      | shape     |
      | picture   |
      | container |

  @extended @two-users
  Scenario Outline: A reader can see a <kind> but not change it
    Given I have inserted a <kind> and worked in it
    And Cleo, a reader, has the document open
    Then Cleo sees the <kind> once
    And Cleo cannot change anything in the <kind>
    And the entries for changing a <kind> are not offered to Cleo or are shown as unavailable

    Examples:
      | kind      |
      | table     |
      | text box  |
      | shape     |
      | picture   |
      | container |

  # ---------------------------------------------------------------- names and description

  @extended
  Scenario Outline: A <kind> has a name nobody else has, and a description for people who cannot see it
    When I insert a <kind>
    Then the <kind> has a name
    And that name is different from the name of every other thing in the document
    When I give it a description
    Then a screen reader reads the <kind> by its name and its description

    Examples:
      | kind  |
      | table |

    # UX-126: a screen reader hears the kind and the description as an object's name, not its own name.
    @pending:UX-126
    Examples:
      | kind      |
      | text box  |
      | shape     |
      | picture   |
      | container |

  # ---------------------------------------------------------------- files

  @extended
  Scenario Outline: A <kind> survives saving as <format> and opening that file as a new document
    Given I have inserted a <kind> and worked in it
    When I download the document as <format> and open that file as a new document
    Then the new document has the <kind> once, between "Before" and "After", with what I put in it

    Examples:
      | kind      | format       |
      | table     | OpenDocument |
      | table     | Word         |
      | text box  | OpenDocument |
      | text box  | Word         |
      | shape     | OpenDocument |
      | shape     | Word         |
      | picture   | OpenDocument |
      | picture   | Word         |

    # UX-129 (most likely): a container's drawing in flight when the file is made. A container is saved as the picture
    # last drawn from it (D464).
    @pending:UX-129
    Examples:
      | kind      | format       |
      | container | OpenDocument |
      | container | Word         |

  # A file brought in and kept (D460) is written again with what was added, so that what claudia's model does not hold
  # is not lost on export (the owner, 2026-12-04).
  @extended
  Scenario Outline: A <kind> added to an opened <format> file is in that file when it is downloaded again
    Given I have opened a <format> file with the paragraphs "Before" and "After" and something claudia does not show, and kept the file
    And my caret is at the end of "Before"
    When I insert a <kind> and download the document as <format>
    Then the file has the <kind> once, between "Before" and "After"
    And what the file had that claudia does not show is still in it
    And the Export dialog does not say that the <kind> is not in the file

    Examples:
      | kind      | format       |
      | table     | OpenDocument |
      | table     | Word         |
      | text box  | OpenDocument |
      | text box  | Word         |
      | shape     | OpenDocument |
      | shape     | Word         |
      | picture   | OpenDocument |
      | picture   | Word         |
      | container | OpenDocument |
      | container | Word         |

  # ---------------------------------------------------------------- copy and paste

  # D1229: the object clipboard of composes holds pictures only, and the menu says so (UX-48).
  @core
  Scenario Outline: Copy and paste gives a second <kind>, shown once, with a name of its own
    Given I have inserted a <kind> and worked in it
    When I copy the <kind> and paste it
    Then the <kind> and its copy are each shown once
    And the copy shows what I put in the <kind>
    And the copy has a name of its own

    Examples:
      | kind    |
      | picture |

    @pending:UX-48
    Examples:
      | kind      |
      | table     |
      | text box  |
      | shape     |
      | container |

  # ---------------------------------------------------------------- the end of the text (UX-104)
  # UX-104 (2026-12-01, size 2): a container at the very end of the text left nowhere to write after it; D1331 had
  # settled that for tables only (reason: spec gap, this file had the table only). A kind that floats hangs from the
  # last paragraph and the words after it go on in that paragraph, below it; a table and a table of contents stand in
  # the flow, and a paragraph is made after them when the caret is asked to go there (D1331). The rows of these
  # Examples are every kind a person can insert in composes, not only the pilot's table; a chart and an object group
  # cannot be inserted in composes, so they have no row (question 1 of the UX-104 review, the owner 2026-12-01).

  @core @firefox
  Rule: Whatever ends the text, I can go on writing after it (D1331, widened by D1780 to D1784)

    Scenario Outline: Ctrl+End takes me past a <kind> that ends the text
      Given my caret is at the end of "After"
      And I have inserted a <kind> there
      When I press Esc, then Ctrl+End, and type "Next"
      Then the text reads <then>
      And "Next" is shown below the <kind>
      And the caret is shown after "Next", not under the <kind>

      Examples:
        | kind              | then                                                       |
        | text box          | "Before", "AfterNext"                                      |
        | rectangle         | "Before", "AfterNext"                                      |
        | picture           | "Before", "AfterNext"                                      |
        | LaTeX container   | "Before", "AfterNext"                                      |
        | table             | "Before", "After", the table, "Next"                       |
        | table of contents | "Before", "After", "Contents", the table of contents, "Next" |

    Scenario Outline: A click below a <kind> that ends the text does the same
      Given my caret is at the end of "After"
      And I have inserted a <kind> there
      When I click in the empty space below the <kind> and type "Next"
      Then the text reads <then>
      And "Next" is shown below the <kind>

      Examples:
        | kind              | then                                                       |
        | text box          | "Before", "AfterNext"                                      |
        | rectangle         | "Before", "AfterNext"                                      |
        | picture           | "Before", "AfterNext"                                      |
        | LaTeX container   | "Before", "AfterNext"                                      |
        | table             | "Before", "After", the table, "Next"                       |
        | table of contents | "Before", "After", "Contents", the table of contents, "Next" |

    Scenario Outline: The down arrow alone takes me past a <kind> that ends the text
      Given my caret is at the end of "After"
      And I have inserted a <kind> there
      When I press Esc, click at the start of "Before", press the down arrow until the caret goes no further, and type "Next"
      Then the text reads <then>
      And "Next" is shown below the <kind>

      Examples:
        | kind              | then                                                       |
        | text box          | "Before", "AfterNext"                                      |
        | LaTeX container   | "Before", "AfterNext"                                      |
        | table             | "Before", "After", the table, "Next"                       |
        | table of contents | "Before", "After", "Contents", the table of contents, "Next" |

    # The owner's report: an empty last paragraph, an object put into it, and the caret was hidden under the object.
    Scenario Outline: In an empty last paragraph, a <kind> leaves me a place below it to write in
      Given the text has an empty paragraph after "After", the last of the text
      And my caret is in that empty paragraph
      And I have inserted a <kind> there
      When I press Esc, then Ctrl+End
      Then the caret is shown below the <kind>, not under it
      And when I type "Next", "Next" is shown below the <kind>

      Examples:
        | kind              |
        | text box          |
        | rectangle         |
        | picture           |
        | LaTeX container   |
        | table             |
        | table of contents |

    Scenario Outline: Enter after a <kind> that ends the text starts a new paragraph below, and the <kind> stays where it is
      Given my caret is at the end of "After"
      And I have inserted a <kind> there
      And I have pressed Esc, then Ctrl+End, and typed "Next"
      When I press Enter and type "More"
      Then the text reads <then>
      And the <kind> is where it was on the page
      And "More" is shown below "Next"
      And the history has one entry for the new paragraph

      Examples:
        | kind              | then                                                               |
        | text box          | "Before", "AfterNext", "More"                                      |
        | LaTeX container   | "Before", "AfterNext", "More"                                      |
        | table             | "Before", "After", the table, "Next", "More"                       |
        | table of contents | "Before", "After", "Contents", the table of contents, "Next", "More" |

    Scenario Outline: Enter right at the end of the paragraph a <kind> hangs from keeps the <kind> where it is (D1781)
      Given my caret is at the end of "After"
      And I have inserted a <kind> there
      When I press Esc, then Ctrl+End, then Enter, and type "More"
      Then the text reads "Before", "After", "More"
      And the <kind> is where it was on the page
      And "More" is shown below the <kind>, in a paragraph of its own
      And the history has one entry for the new paragraph

      Examples:
        | kind            |
        | text box        |
        | rectangle       |
        | picture         |
        | LaTeX container |

    Scenario Outline: Enter in an empty last paragraph that holds a <kind> keeps the <kind> where it is
      Given the text has an empty paragraph after "After", the last of the text
      And my caret is in that empty paragraph
      And I have inserted a <kind> there
      When I press Esc, then Ctrl+End, then Enter, and type "More"
      Then the <kind> is where it was on the page
      And "More" is shown below the <kind>, in a paragraph of its own
      And the history has one entry for the new paragraph

      Examples:
        | kind            |
        | text box        |
        | rectangle       |
        | LaTeX container |

    Scenario Outline: A text may end with a <kind>: no empty paragraph is added after it
      Given my caret is at the end of "After"
      When I insert a <kind> there
      Then nothing comes after the <kind> in the text
      And when I reload the page and open "report" again, still nothing comes after the <kind>

      Examples:
        | kind              |
        | text box          |
        | LaTeX container   |
        | table             |
        | table of contents |

    Scenario Outline: Going past a <kind> and coming back without typing leaves at most one empty paragraph
      Given my caret is at the end of "After"
      And I have inserted a <kind> there
      When I press Esc, then Ctrl+End, click at the start of "Before", and press Ctrl+End again
      Then at most one empty paragraph comes after the <kind>
      And my caret is in the last paragraph of the text

      Examples:
        | kind              |
        | table             |
        | table of contents |

    # UX-108 (2026-12-01, size 2): the object moved right as the words typed at its place came (reason: spec gap).
    Scenario Outline: Typing at the place a <kind> hangs from leaves the <kind> where it is (D2018)
      Given the text has an empty paragraph after "After", the last of the text
      And my caret is in that empty paragraph
      And I have inserted a <kind> there
      When I press Esc, then Ctrl+End, and type "Below"
      Then "Below" is shown below the <kind>
      And the <kind> is where it was on the page
      And after undo and redo the <kind> is still where it was on the page

      Examples:
        | kind            |
        | text box        |
        | rectangle       |
        | picture         |
        | LaTeX container |

    Scenario: Typing at an object's place in the middle of words goes on after its place (D2018)
      Given my caret is in the middle of "Before"
      And I have inserted a rectangle there
      When I press Esc and type "xyz" at its place
      Then the text reads "Befxyzore", "After"
      And the rectangle is where it was on the page

    # UX-109 (2026-12-01, size 3): the caret jumped into the paragraph made late, and keys typed before it was there were
    # lost (reason: missing test; the steps above wait for the paragraph before the next key).
    Scenario Outline: A click elsewhere while the paragraph after a <kind> is being made keeps the caret where I clicked
      Given my caret is at the end of "After"
      And I have inserted a <kind> there
      And the server takes a while to make a paragraph
      When I press Esc, then Ctrl+End, click at the end of "Before" at once, and the paragraph has been made
      Then my caret is at the end of "Before"
      And when I press Ctrl+End twice more, exactly one empty paragraph comes after the <kind>

      Examples:
        | kind              |
        | table             |
        | table of contents |

    Scenario Outline: Ctrl+End again while the paragraph after a <kind> is being made makes no second one
      Given my caret is at the end of "After"
      And I have inserted a <kind> there
      And the server takes a while to make a paragraph
      When I press Esc, then Ctrl+End, click at the end of "Before" at once, press Ctrl+End, and type "Next"
      Then the text reads <then>

      Examples:
        | kind              | then                                                          |
        | table             | "Before", "After", the table, "Next"                          |
        | table of contents | "Before", "After", "Contents", the table of contents, "Next" |

    Scenario Outline: What I type before the paragraph after a <kind> is made is written in it
      Given my caret is at the end of "After"
      And I have inserted a <kind> there
      And the server takes a while to make a paragraph
      When I <way> and type "Next" at once
      Then the text reads <then>

      Examples:
        | kind              | way                                       | then                                                          |
        | table             | click in the empty space below it         | "Before", "After", the table, "Next"                          |
        | table             | press the down arrow in its last box      | "Before", "After", the table, "Next"                          |
        | table             | press Esc, then Ctrl+End                  | "Before", "After", the table, "Next"                          |
        | table of contents | click in the empty space below it         | "Before", "After", "Contents", the table of contents, "Next" |
        | table of contents | press Esc, then Ctrl+End                  | "Before", "After", "Contents", the table of contents, "Next" |

    Scenario: The up arrow before the paragraph after a table is made goes back into the table once it is
      Given my caret is at the end of "After"
      And I have inserted a table there
      And the server takes a while to make a paragraph
      When I press the down arrow in its last box and the up arrow at once
      Then my caret is in the last row of the table
      And the text reads "Before", "After", the table, ""

    Scenario Outline: Undo takes back what going past a <kind> made, and the <kind> stays the last thing in the text
      Given my caret is at the end of "After"
      And I have inserted a <kind> there
      And I have pressed Esc, then Ctrl+End, Enter, and typed "Next"
      When I undo <steps> times
      Then nothing comes after the <kind> in the text
      And the <kind> is where it was on the page

      # the steps: the words, the paragraph Enter made, and after a table or a table of contents the paragraph made there
      Examples:
        | kind              | steps |
        | text box          | 2     |
        | LaTeX container   | 2     |
        | table             | 3     |
        | table of contents | 3     |

    Scenario: The right arrow at the end of the title of a table of contents that ends the text goes past it
      Given my caret is at the end of "After"
      And I have inserted a table of contents there
      When I press Esc, click at the end of "Contents", press the right arrow, and type "Next"
      Then the text reads "Before", "After", "Contents", the table of contents, "Next"

    Scenario: Backspace at the start of the paragraph after a table of contents joins nothing
      Given my caret is at the end of "After"
      And I have inserted a table of contents there
      And I have pressed Esc, then Ctrl+End, and typed "Next"
      When I press Home, then Backspace
      Then the text reads "Before", "After", "Contents", the table of contents, "Next"
      And the caret is at the end of "Contents"

    Scenario Outline: Backspace at the start of the paragraph after a <kind> joins as usual, and nothing goes above the <kind>
      Given the text has an empty paragraph after "After", the last of the text
      And my caret is in that empty paragraph
      And I have inserted a <kind> there
      And I have pressed Esc, then Ctrl+End, then Enter, and typed "More"
      When I press Home, then Backspace
      Then the text reads "Before", "After", "More"
      And "More" is shown below the <kind>

      Examples:
        | kind            |
        | text box        |
        | LaTeX container |

  @extended
  Rule: Only a person who may write gets a paragraph made at the end (D1331)

    Scenario Outline: A reader goes to the end past a <kind>, and nothing is made
      Given my caret is at the end of "After"
      And I have inserted a <kind> there
      And Cleo, a reader, has the document open
      When Cleo presses Ctrl+End
      Then nothing comes after the <kind> in the text, for her and for me
      And the history is as it was

      Examples:
        | kind              |
        | table             |
        | table of contents |

  @extended
  Rule: The end of the text survives the office files

    Scenario Outline: A text that ends with a <kind> still ends with it after saving as <format> and opening that file
      Given my caret is at the end of "After"
      And I have inserted a <kind> there
      When I download the document as <format> and open that file as a new document
      Then nothing comes after the <kind> in the text of the new document

      Examples:
        | kind              | format       |
        | text box          | OpenDocument |
        | text box          | Word         |
        | table             | OpenDocument |
        | table             | Word         |
        | table of contents | OpenDocument |
        | table of contents | Word         |

    # UX-107: a container is written into a file as the picture of what it draws (D464), so one that has nothing drawn
    # yet is left out of the file, and the export says so.
    Scenario Outline: A container with nothing drawn yet is left out of a <format> file, and the export says so
      Given my caret is at the end of "After"
      And I have inserted a LaTeX container there
      When I export the document as <format>
      Then the export says a container that is not drawn yet is left out of the file

      Examples:
        | format       |
        | OpenDocument |
        | Word         |
