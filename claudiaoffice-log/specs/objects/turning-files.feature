# Turned objects through the office formats, in every app (E10.32; CODE-119 to CODE-126; D1022)
@draft
Feature: A turned object keeps its turning angle and its place through docx, xlsx, pptx, odt, ods and odp
  Every kind of object that turns already reads and writes its turning angle in all six formats. This is about the
  rest: a file I imported and export again (a kept file) changes only where I changed it, the same deck reads the
  same in pptx and odp, and what claudia cannot hold (a flip, a turned chart) is reported, and kept in the file.

  # ---------------------------------------------------------------- a kept file changes only where I changed it

  @core
  Scenario Outline: A turned <kind> of a kept <format> file stays as the file had it
    Given a <format> file with a <kind> turned by 30°, placed as the program that wrote it places it
    When I import it, change something else in the document and export it to the kept file
    Then the <kind> in the file has the same turning angle and stands at the same place as before

    Examples:
      | format | kind     |
      | pptx   | text box |
      | pptx   | picture  |
      | odp    | text box |
      | odp    | picture  |
      | docx   | text box |
      | docx   | picture  |
      | odt    | text box |
      | odt    | picture  |
      | xlsx   | picture  |
      | ods    | picture  |

  @core @app:creates
  Scenario: An object read upright keeps the file's turn when I change its words
    # CODE-119
    Given a pptx file with a text box turned by 45° that is too large to lie on the slide when turned
    When I import it
    Then the text box comes in upright, and the import reports that a turn was lost
    When I change its words and export it to the kept file
    Then the text box in the file has the new words and is still turned by 45°

  @extended @app:creates
  Scenario: When I do turn such an object, my turn is written
    Given the text box of the last scenario, read in upright
    When I turn it by 10° and export it to the kept file
    Then the text box in the file is turned by 10°

  @core @app:composes
  Scenario Outline: Turning a frame of an odt file does not move it
    # CODE-120
    Given an odt file with a <kind> placed from the <measured from>, upright
    When I turn it by 30° and export it to the kept file
    Then LibreOffice shows it turned by 30° about the centre it had in the file
    When I turn it back to 0° and export it to the kept file again
    Then it stands where the file had it

    Examples:
      | kind     | measured from |
      | picture  | paragraph     |
      | picture  | page          |
      | text box | paragraph     |
      | text box | page          |

  @core @app:composes
  Scenario: A Word drawing without a transform of its own is turned
    # CODE-121
    Given a docx file with a text box whose drawing has no transform of its own, as Word writes some
    When I turn it by 30° and export it to the kept file
    Then the text box in the file is turned by 30°

  @extended @app:composes
  Scenario Outline: Word wraps the words round the box that holds a turned drawing
    # CODE-121, D1226
    Given a document with a picture 200 by 100 turned by 45°, the words going around it
    When I export it as docx, <how>
    Then the file says that the words keep clear of the box that holds the turned picture

    Examples:
      | how                  |
      | to a new file        |
      | to its kept file     |

  @extended @app:computes
  Scenario: Turning a picture of a kept ods file keeps its place in the cell
    # CODE-122
    Given an ods file with a picture on C3, 10 points right of and 5 points below the cell's corner
    When I turn it by 30° and export it to the kept file
    Then the picture in the file is turned by 30° and still 10 points right of and 5 points below C3's corner

  # ---------------------------------------------------------------- the same deck reads the same in pptx and odp

  @core @app:creates
  Scenario Outline: A turned object that sticks out of the slide is moved in, in either format
    # CODE-124, D1022
    Given a <format> deck with a shape turned by 30° whose corner sticks out of the slide
    When I import it
    Then the shape is on the slide, turned by 30°, moved the least that brings its corners in
    And the import reports nothing lost for it

    Examples:
      | format |
      | pptx   |
      | odp    |

  @extended @app:creates
  Scenario Outline: A turned object that can never fit comes in upright, in either format
    Given a <format> deck with a shape turned by 45° that is too large to lie on the slide when turned
    When I import it
    Then the shape comes in upright, and the import reports that a turn was lost

    Examples:
      | format |
      | pptx   |
      | odp    |

  @extended @app:creates
  Scenario: An empty placeholder is no lost turn
    # CODE-123
    Given a pptx deck whose only turned thing is an empty title placeholder, too large to lie on the slide turned
    When I import it
    Then the import reports no lost turn

  # ---------------------------------------------------------------- what claudia cannot hold is reported, and kept

  @core @app:creates
  Scenario: A flipped shape comes in upright, and the kept file keeps the flip
    # CODE-125
    Given a pptx deck with a triangle flipped upside down and a text box flipped left to right
    When I import it
    Then both come in unflipped, and the import reports that a flip was lost
    When I export it to the kept file without changing them
    Then both are still flipped in the file

  @core @app:computes
  Scenario Outline: A turned chart comes in upright, and the kept file keeps its turn
    # CODE-126, D1021: charts do not turn
    Given a <format> file with a chart turned by 30°
    When I import it
    Then the chart comes in upright, and the import reports that a turn was lost
    When I export it to the kept file without changing the chart
    Then the chart in the file is still turned by 30°

    Examples:
      | format |
      | xlsx   |
      | ods    |
