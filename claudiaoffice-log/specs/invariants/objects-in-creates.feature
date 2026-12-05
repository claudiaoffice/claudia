# What is always true of an object on a creates slide (the composes invariants, for creates)
@invariant
Feature: Every object on a creates slide behaves like an object
  Whatever kind of object a person puts on a slide, a few things are always true. They are written once here and run
  for each kind; a new kind of object is added as a row of `Examples` and must pass all of them before it is called
  done. The pilot has the text box, the shape (a rectangle), the picture and the LaTeX container.

  Background:
    Given a new creates presentation "pitch" in which I am Ann, an owner
    And it has the slides "Opening" and "Closing"
    And "Opening" is shown

  # ---------------------------------------------------------------- it is there once

  @core @firefox
  Scenario Outline: A new <kind> is shown exactly once
    When I insert a <kind>
    Then the <kind> is shown once, on "Opening"
    And the thumbnail of "Opening" shows it once, and the one of "Closing" does not
    And the <kind> is in the list of things I can refer to with "#" in the chat, once

    # UX-132: the editor shows no thumbnails of its slides.
    @pending:UX-132
    Examples:
      | kind      |
      | text box  |
      | shape     |
      | picture   |
      | container |

  @core @firefox
  Scenario Outline: A <kind> is still there once after the page is reloaded
    Given I have inserted a <kind> and worked in it
    When I reload the page and open "pitch" again
    Then the <kind> is shown once, on "Opening", as I left it

    Examples:
      | kind      |
      | text box  |
      | shape     |
      | picture   |
      | container |

  @core
  Scenario Outline: A <kind> is still there once after the connection drops and comes back
    Given I have inserted a <kind>
    When the connection to the server is lost and comes back
    Then the <kind> is shown once, on "Opening"
    And I can still work in the <kind>

    Examples:
      | kind      |
      | text box  |
      | shape     |
      | picture   |
      | container |

  @extended
  Scenario Outline: A <kind> is shown once in every view
    Given I have inserted a <kind>
    When I start the show
    Then the <kind> is shown once on the first slide
    When I end the show and open the print preview
    Then the <kind> is shown once, on the page of "Opening"

    Examples:
      | kind      |
      | text box  |
      | shape     |
      | picture   |
      | container |

  # ---------------------------------------------------------------- I can work in it

  # Moving, resizing and turning every kind with the mouse and the keyboard is web/e2e/objects.cjs's, in every app.
  @core
  Scenario Outline: I can work in a new <kind> straight away
    When I insert a <kind>
    Then I can work in the <kind> with the mouse
    And I can work in the <kind> with the keyboard alone, and leave it again with the keyboard alone
    And what I did is shown in the <kind> and nowhere else in the presentation

    Examples:
      | kind      |
      | picture   |
      | container |

    # UX-133: a space typed after the words a text box or a shape already has is lost.
    @pending:UX-133
    Examples:
      | kind     |
      | text box |
      | shape    |

  # Typing around it, on a slide: a text box laid over it, overlapping it (the owner, 2026-12-04).
  @core
  Scenario Outline: Going to another slide and back, and writing in a new text box on top of it, does not move or copy a <kind>
    Given I have inserted a <kind> and worked in it
    When I go to "Closing" and back to "Opening"
    And I insert a text box on top of the <kind>, covering it, and type "Over" into it
    Then the <kind> is shown once, on "Opening", as I left it
    And "Over" is shown in the new text box and nowhere else
    And there is no <kind> on "Closing"

    Examples:
      | kind      |
      | text box  |
      | shape     |
      | picture   |
      | container |

  # ---------------------------------------------------------------- history

  @core @firefox
  Scenario Outline: Undo takes a <kind> away, redo brings it back
    Given I have inserted a <kind>
    When I undo
    Then there is no <kind> on "Opening"
    When I redo
    Then the <kind> is shown once, on "Opening"
    And the history shows one entry for adding it

    Examples:
      | kind      |
      | text box  |
      | shape     |
      | picture   |
      | container |

  @core
  Scenario Outline: A removed <kind> is gone everywhere, and undo brings it back as it was
    Given I have inserted a <kind> and worked in it
    When I remove the <kind>
    Then there is no <kind> on the slide, in its thumbnail, in the "#" list, or in the print preview
    When I reload the page and open "pitch" again
    Then there is no <kind> on "Opening"
    When I undo
    Then the <kind> is shown once as I left it

    # UX-132: the editor shows no thumbnails of its slides.
    @pending:UX-132
    Examples:
      | kind      |
      | text box  |
      | shape     |
      | picture   |
      | container |

  # ---------------------------------------------------------------- other people

  @core @two-users
  Scenario Outline: A colleague sees a new <kind> once, and sees what I do in it
    Given Ben, an editor, has the presentation open as well
    When I insert a <kind> and work in it
    Then Ben sees the <kind> once, on "Opening", as I left it
    When Ben reloads the page
    Then Ben sees the <kind> once

    Examples:
      | kind      |
      | text box  |
      | shape     |
      | picture   |
      | container |

  @extended @two-users
  Scenario Outline: A reader can see a <kind> but not change it
    Given I have inserted a <kind> and worked in it
    And Cleo, a reader, has the presentation open
    Then Cleo sees the <kind> once
    And Cleo cannot change anything in the <kind>
    And the entries for changing a <kind> are not offered to Cleo or are shown as unavailable

    Examples:
      | kind      |
      | text box  |
      | shape     |
      | picture   |
      | container |

  # ---------------------------------------------------------------- names and description

  @extended
  Scenario Outline: A <kind> has a name nobody else has, and a description for people who cannot see it
    When I insert a <kind>
    Then the <kind> has a name
    And that name is different from the name of every other thing in the presentation, the slides included
    When I give it a description
    Then a screen reader reads the <kind> by its name and its description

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
  Scenario Outline: A <kind> survives saving as <format> and opening that file as a new presentation
    Given I have inserted a <kind>, worked in it and given it the name "Mine"
    When I download the presentation as <format> and open that file as a new presentation
    Then the new presentation has the <kind> once, on its first slide, as I left it, called "Mine"

    Examples:
      | kind      | format       |
      | text box  | OpenDocument |
      | text box  | PowerPoint   |
      | shape     | OpenDocument |
      | shape     | PowerPoint   |
      | picture   | OpenDocument |
      | picture   | PowerPoint   |
      | container | OpenDocument |
      | container | PowerPoint   |

  # A file brought in and kept (D460) is written again with what was added, so that what claudia's model does not hold
  # (its layouts and masters, a custom part) is not lost on export (the owner, 2026-12-04).
  @extended
  Scenario Outline: A <kind> added to an opened <format> file is in that file when it is downloaded again
    Given I have opened a <format> file with the slides "Opening" and "Closing" and something claudia does not show, and kept the file
    When I insert a <kind> on "Opening" and download the presentation as <format>
    Then the file has the <kind> once, on its first slide
    And what the file had that claudia does not show is still in it
    And the Export dialog does not say that the <kind> is not in the file

    Examples:
      | kind      | format       |
      | text box  | OpenDocument |
      | shape     | OpenDocument |
      | picture   | OpenDocument |
      | container | OpenDocument |

    # CODE-161: an object added to a kept pptx makes the server write the file anew (D460).
    @pending:CODE-161
    Examples:
      | kind      | format     |
      | text box  | PowerPoint |
      | shape     | PowerPoint |
      | picture   | PowerPoint |
      | container | PowerPoint |

  # ---------------------------------------------------------------- copy and paste

  # D1751: creates copies any object.
  @core
  Scenario Outline: Copy and paste gives a second <kind>, shown once, with a name of its own
    Given I have inserted a <kind> and worked in it
    When I copy the <kind> and paste it
    Then the <kind> and its copy are each shown once
    And the copy shows what I put in the <kind>
    And the copy has a name of its own

    Examples:
      | kind      |
      | text box  |
      | shape     |
      | picture   |
      | container |
