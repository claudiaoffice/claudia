# A turned object looks the same on screen, in the preview and in print (E10.31; UX-51, CODE-115 to CODE-118; D1226)
@draft
Feature: What I turned on the screen is what the page and the PDF show, in every app
  Creates already does this and is the yardstick: a turned object stands at the same place, at the same angle and the
  same size on screen, in the print preview and in the PDF. Composes also lets the words give way to the box that
  holds a turned object, and computes prints a turned object whole.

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
  Scenario: A turned container's source is written upright
    Given a creates presentation with a LaTeX container turned by 30°
    When I choose Edit Text in its menu
    Then its source opens upright in the container's own editor
    When I change the source and accept it
    Then the new drawing is shown turned by 30°

  # ---------------------------------------------------------------- composes: the words give way to a turned object

  @core @app:composes
  Scenario Outline: The words give way to the box that holds a turned object
    # UX-51, D1226: the box that holds the turned frame, not the frame and not the outline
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
    # owner 2026-11-30: as an object dropped there would (D1228), no clamping
    Given a text with a picture 300 by 100 in the third paragraph, the words going above and below it
    When I turn the picture by 90°
    Then the box that holds it reaches above the third paragraph, and the words of the second give way to it too
    And it is the same in the Page view and in print

  @extended @app:composes
  Scenario: Over and behind the text, the words do not give way, turned or not
    Given a text with a picture turned by 45° over the text, and one turned by 45° behind it
    Then the words run on under the first and over the second, on screen and in print

  # ---------------------------------------------------------------- composes: what I put in a text prints

  @core @app:composes
  Scenario: Everything I put into a text is printed, where the page shows it
    # CODE-115, CODE-116
    Given a text of six paragraphs with a text box, a rectangle, a picture and a drawn LaTeX container, each in its own paragraph
    When I open File ▸ Print…
    Then the preview shows all four, without a note
    And each stands on the page where the Page view has it
    And the PDF shows the same

  # ---------------------------------------------------------------- containers print

  @core
  Scenario Outline: A container prints as its drawing
    # CODE-117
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
    # CODE-118
    Given a sheet with a picture 200 by 100 on B5, turned by <angle>
    When I open File ▸ Print…
    Then the preview and the PDF show the whole picture, none of its corners cut off

    Examples:
      | angle |
      | 30°   |
      | 90°   |

  @extended @app:computes
  Scenario: The printed part of a sheet holds what a turned object covers
    Given a sheet with numbers in A1 to D20 and a picture on C18 turned by 45°, whose corners reach row 24 when turned
    When I open File ▸ Print…
    Then the printed part reaches row 24, as it would for an upright picture that tall
    And where a page ends inside the picture, each page shows its part of the picture, turned
