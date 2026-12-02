# A turned object looks the same on screen, in the preview and in print (E10.31; UX-51, CODE-115 to CODE-118; D1226, D1700–D1708)
Feature: What I turned on the screen is what the page and the PDF show, in every app
  Creates already does this and is the yardstick: a turned object stands at the same place, at the same angle and the
  same size on screen, in the print preview and in the PDF. Composes also lets the words give way to the box that
  holds a turned object, and computes prints a turned object whole.

  # How "the same" is measured (owner, 2026-11-30): by the four corners of the turned frame, within 2 pt (0.7 mm) on
  # the page, the screen's coordinates scaled to the page. The preview's drawing is compared with the PDF's; the screen
  # with the Page view in composes, the slide in creates and the grid at 100 % in computes.
  # Angles: @core runs at 30° (and 45° and 90° for the words that give way); @extended adds 90°, 180°, 315° and 345°.
  # 0° is the upright case the other specs already cover.
  # Two people and undo are not repeated here: a turn and its undo are in turning.feature and objects.cjs, and printing
  # reads the document as it is.
  # Browsers: the scenarios with the editor run in Chromium and Firefox, the print scenarios in Chromium only (Firefox
  # prints the same PDF). The GTK and Neutralino clients show the same web page and hand the same PDF to the system's
  # viewer (D502): no desktop scenario; "use it before delivery" says that the desktop print was not run.
  # The print comparisons read the preview's drawing and the PDF (rasterised with pdftoppm where a drawing has to be
  # compared by its pixels).

  # ---------------------------------------------------------------- the same on screen and on paper

  @core @firefox
  Scenario Outline: A turned <kind> prints where I see it, as turned as I see it
    Given a <app> document with a <kind> turned by 30°
    When I open File ▸ Print…
    Then the preview shows the <kind> at the place, the size and the turning angle it has on screen
    And the PDF shows it the same way

    Examples:
      | app      | kind      |
      | creates  | text box  |
      | creates  | shape     |
      | creates  | picture   |
      | creates  | container |
      | composes | text box  |
      | composes | shape     |
      | composes | picture   |
      | composes | container |
      | computes | picture   |
      | computes | container |

  @extended
  Scenario Outline: Any turning angle prints as it shows
    Given a <app> document with a picture turned by <angle>
    When I open File ▸ Print…
    Then the preview and the PDF show it at the place, the size and the turning angle it has on screen

    Examples:
      | app      | angle |
      | creates  | 90°   |
      | creates  | 315°  |
      | composes | 90°   |
      | composes | 180°  |
      | computes | 90°   |
      | computes | 345°  |

  @core
  Scenario Outline: The words of a turned box turn with it, on paper too
    Given a <app> document with a <kind> that says "Quarterly figures", turned by 30°
    Then on screen, in the preview and in the PDF the words run along the <kind>, at 30°

    Examples:
      | app      | kind     |
      | creates  | text box |
      | creates  | shape    |
      | composes | text box |
      | composes | shape    |

  # ---------------------------------------------------------------- writing in a turned box
  # In place and turned, the caret and the selection along the turned line, in creates and composes (owner,
  # 2026-11-30). Computes has no text boxes or shapes (CODE-68). A container's source has its own upright editor.

  @core @firefox
  Scenario Outline: I write in a turned box where it stands
    Given a <app> document with a <kind> that says "Draft", turned by 30°
    When I double-click it and type " two"
    Then I write in the <kind> where it stands, turned by 30°, with the caret on the turned line
    When I press Enter
    Then the <kind> says "Draft two" and is still turned by 30°, in one entry of the history

    Examples:
      | app      | kind     |
      | creates  | text box |
      | creates  | shape    |
      | composes | text box |
      | composes | shape    |

  @extended
  Scenario Outline: A turned container's source is written upright
    # D1707: the editor opens upright over the container's centre, in all three apps (computes: owner, 2026-11-30)
    Given a <app> document with a container turned by 30°
    When I choose Edit Text in its menu
    Then its source opens upright in the container's own editor
    When I change the source and accept it
    Then the new drawing is shown turned by 30°

    Examples:
      | app      |
      | creates  |
      | composes |
      | computes |

  # ---------------------------------------------------------------- composes: the words give way to a turned object

  @core @app:composes
  Scenario Outline: The words give way to the box that holds a turned object
    # UX-51, D1226, D1704: the box that holds the turned frame, not the frame and not the outline
    Given a text of six paragraphs with a picture 200 by 100 in the third, the words going <wrap>
    When I turn the picture by <angle>
    Then no line of words runs into the box that holds the turned picture, in the Flow view
    And it is the same in the Page view, in the preview and in the PDF

    Examples:
      | wrap                       | angle |
      | around the object          | 45°   |
      | around the object          | 90°   |
      | above and below the object | 45°   |
      | above and below the object | 90°   |

  @extended @app:composes
  Scenario: A turned object that reaches above its paragraph
    # owner 2026-11-30: as an object dropped there would (D1228), no clamping (D1704, D1705)
    Given a text with a picture 300 by 100 in the third paragraph, the words going above and below it
    When I turn the picture by 90°
    Then the box that holds it reaches above the third paragraph, and the words of the second give way to it too
    And it is the same in the Page view and in print

  @extended @app:composes
  Scenario: Over and behind the text, the words do not give way, turned or not
    # owner 2026-11-30: as they are, the words give way neither to a turned object nor to an upright one
    Given a text with a picture turned by 45° over the text, and one turned by 45° behind it
    Then the words run on under the first and over the second, on screen and in print

  # ---------------------------------------------------------------- composes: what I put in a text prints

  @core @app:composes
  Scenario: Everything I put into a text is printed, where the page shows it
    # CODE-115, CODE-116; D1701, D1703: each object stands where the text with the objects before it puts it
    Given a text of six paragraphs with a text box, a rectangle, a picture and a drawn LaTeX container, each in its own paragraph
    When I open File ▸ Print…
    Then the preview shows all four, without a note
    And each stands on the page where the Page view has it
    And the PDF shows the same

  # ---------------------------------------------------------------- containers print

  @core
  Scenario Outline: A container prints as its drawing
    # CODE-117, D1701
    Given a <app> document with a drawn LaTeX container
    When I open File ▸ Print…
    Then the preview and the PDF show its drawing where it is on screen

    Examples:
      | app      |
      | creates  |
      | composes |
      | computes |

  @extended
  Scenario Outline: A container that was never drawn is named, not printed
    # D1702, D1708: the same note in all three apps, translated with the others; a drawn container gets none
    Given a <app> document with an empty LaTeX container
    When I open File ▸ Print…
    Then the container is not printed
    And the preview says "An object cannot be printed: its container has not been drawn yet."

    Examples:
      | app      |
      | creates  |
      | composes |
      | computes |

  # ---------------------------------------------------------------- computes: a turned object prints whole

  @core @app:computes
  Scenario Outline: A turned object on a sheet prints whole
    # CODE-118, D1706
    Given a sheet with a picture 200 by 100 on B5, turned by <angle>
    When I open File ▸ Print…
    Then the preview and the PDF show the whole picture, none of its corners cut off

    Examples:
      | angle |
      | 30°   |
      | 90°   |

  @extended @app:computes @unit:layout/tests/computes.test.ts
  Scenario: The printed part of a sheet holds what a turned object covers
    # D1706: the printed part and the page cuts count the box that holds a turned object, as they count an upright
    # object of that size; the rows it reaches are worked out in the step code from the picture's size. A box that
    # reaches above row 1 or left of column A is cut at the sheet's edge, with no note (owner, 2026-11-30). The used
    # range and the page cuts are the layout library's: its tests check this, no browser is needed.
    Given a sheet with numbers in A1 to D20 and a picture on C18 turned by 45°, whose corners reach row 24 when turned
    When I open File ▸ Print…
    Then the printed part reaches row 24, as it would for an upright picture that tall
    And where a page ends inside the picture, each page shows its part of the picture, turned
