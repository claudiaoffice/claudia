# Turned objects through the office formats, in every app (E10.32; CODE-119 to CODE-126; D1022, D1720 to D1725)
Feature: A turned object keeps its turning angle and its place through docx, xlsx, pptx, odt, ods and odp
  Every kind of object that turns already reads and writes its turning angle in all six formats. This is about the
  rest: a file I imported and export again (a kept file) changes only where I changed it, the same deck reads the
  same in pptx and odp, and what claudia cannot hold (a flip, a turned chart) is reported, and kept in the file.

  # What "changed in claudia" means for a kept file (D1720, owner 2026-11-30): a person (or the ai) changed the
  # object's turning angle, its place or its size. New words, a new name, a new description or a new style do not
  # count: they leave the file's turn and place as they are. What a move is depends on the anchor: on a slide x and y,
  # on a sheet the row and the column, in a text dx and dy (wrapping and the gap are not the place).
  # "The import reports that a turn (a flip) was lost" is checked by the loss code the converter returns (`turn`,
  # `flip`); the words a person reads for them are CODE-127's, outside this story.
  # "The same place" in a file: the corner and the size in the file's own units, as the format rounds them (EMU,
  # 1/100 mm), within one unit. Each scenario is an @io test in the package of its app; where LibreOffice is on the
  # machine, odt, ods and odp are also opened in it and compared; without it the run says so. Word, Excel and
  # PowerPoint cannot be run here: files written by them become fixtures when the owner has some.

  # ---------------------------------------------------------------- a kept file changes only where I changed it

  @core @must-not-break:E10.32
  Scenario Outline: A turned <kind> of a kept <format> file stays as the file had it
    Given a <format> file with a <kind> turned by 30°, placed as the program that wrote it places it
    When I import it, change something else in the document and export it to the kept file
    Then the <kind> in the file has the same turning angle and stands at the same place as before

    @io:packages/claudia-creates-io/tests/test_creates_io_turning_files.py::test_a_turned_object_of_a_kept_deck_stays_as_the_file_had_it
    Examples: in creates
      | format | kind     |
      | pptx   | text box |
      | pptx   | picture  |
      | odp    | text box |
      | odp    | picture  |

    @io:packages/claudia-composes-io/tests/test_composes_io_turning_files.py::test_a_turned_object_of_a_kept_text_stays_as_the_file_had_it
    Examples: in composes
      | format | kind     |
      | docx   | text box |
      | docx   | picture  |
      | odt    | text box |
      | odt    | picture  |

    @io:packages/claudia-computes-io/tests/test_computes_io_turning_files.py::test_a_turned_picture_of_a_kept_workbook_stays_as_the_file_had_it
    Examples: in computes
      | format | kind     |
      | xlsx   | picture  |
      | ods    | picture  |

  @core @app:creates
  @io:packages/claudia-creates-io/tests/test_creates_io_turning_files.py::test_an_object_read_upright_keeps_the_files_turn_when_its_words_change
  Scenario: An object read upright keeps the file's turn when I change its words
    # CODE-119
    Given a pptx file with a text box turned by 45° that is too large to lie on the slide when turned
    When I import it
    Then the text box comes in upright, and the import reports that a turn was lost
    When I change its words and export it to the kept file
    Then the text box in the file has the new words and is still turned by 45°

  @extended @app:creates
  @io:packages/claudia-creates-io/tests/test_creates_io_turning_files.py::test_turning_an_object_read_upright_writes_my_turn
  Scenario: When I do turn such an object, my turn is written
    # D1720: claudia's turning angle replaces the file's. Moved or made another size instead (not turned), it is written
    # as claudia holds it, upright, and the export reports that a turn was lost (owner, 2026-11-30).
    Given the text box of the last scenario, read in upright
    When I turn it by 10° and export it to the kept file
    Then the text box in the file is turned by 10°

  @core @app:composes
  @io:packages/claudia-composes-io/tests/test_composes_io_turning_files.py::test_turning_an_odt_frame_does_not_move_it
  Scenario Outline: Turning a frame of an odt file does not move it
    # CODE-120, D1724: it turns about the centre it has in the file, in the file's own coordinates, keeping its style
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
  @io:packages/claudia-composes-io/tests/test_composes_io_turning_files.py::test_a_word_drawing_without_a_transform_of_its_own_is_turned
  Scenario: A Word drawing without a transform of its own is turned
    # CODE-121, D1725
    Given a docx file with a text box whose drawing has no transform of its own, as Word writes some
    When I turn it by 30° and export it to the kept file
    Then the text box in the file is turned by 30°

  @extended @app:composes
  @io:packages/claudia-composes-io/tests/test_composes_io_turning_files.py::test_word_wraps_the_words_round_the_box_of_a_turned_drawing
  Scenario Outline: Word wraps the words round the box that holds a turned drawing
    # CODE-121, D1226, D1725: the box beyond the frame and half the line, as LibreOffice writes it
    Given a document with a picture 200 by 100 turned by 45°, the words going around it
    When I export it as docx, <how>
    Then the file says that the words keep clear of the box that holds the turned picture

    Examples:
      | how                  |
      | to a new file        |
      | to its kept file     |

  @extended @app:computes
  @io:packages/claudia-computes-io/tests/test_computes_io_turning_files.py::test_turning_a_picture_of_a_kept_ods_keeps_its_place_in_the_cell
  Scenario: Turning a picture of a kept ods file keeps its place in the cell
    # CODE-122, D1724: as an xlsx does
    Given an ods file with a picture on C3, 10 points right of and 5 points below the cell's corner
    When I turn it by 30° and export it to the kept file
    Then the picture in the file is turned by 30° and still 10 points right of and 5 points below C3's corner

  # ---------------------------------------------------------------- the same deck reads the same in pptx and odp

  @core @app:creates
  @io:packages/claudia-creates-io/tests/test_creates_io_turning_files.py::test_a_turned_object_that_sticks_out_is_moved_in_in_either_format
  Scenario Outline: A turned object that sticks out of the slide is moved in, in either format
    # CODE-124, D1022, D1721: odp no longer leaves it out (`off-slide-object`)
    Given a <format> deck with a shape turned by 30° whose corner sticks out of the slide
    When I import it
    Then the shape is on the slide, turned by 30°, moved the least that brings its corners in
    And the import reports nothing lost for it

    Examples:
      | format |
      | pptx   |
      | odp    |

  @extended @app:creates
  @io:packages/claudia-creates-io/tests/test_creates_io_turning_files.py::test_a_turned_object_that_can_never_fit_comes_in_upright_in_either_format
  Scenario Outline: A turned object that can never fit comes in upright, in either format
    # D1721
    Given a <format> deck with a shape turned by 45° that is too large to lie on the slide when turned
    When I import it
    Then the shape comes in upright, and the import reports that a turn was lost

    Examples:
      | format |
      | pptx   |
      | odp    |

  @extended @app:creates
  @io:packages/claudia-creates-io/tests/test_creates_io_turning_files.py::test_an_empty_placeholder_is_no_lost_turn
  Scenario: An empty placeholder is no lost turn
    # CODE-123
    Given a pptx deck whose only turned thing is an empty title placeholder, too large to lie on the slide turned
    When I import it
    Then the import reports no lost turn

  # ---------------------------------------------------------------- what claudia cannot hold is reported, and kept

  @core @app:creates
  @io:packages/claudia-creates-io/tests/test_creates_io_turning_files.py::test_a_flipped_shape_comes_in_unflipped_and_the_kept_file_keeps_the_flip
  Scenario: A flipped shape comes in upright, and the kept file keeps the flip
    # CODE-125, D1722: claudia has no flip. A flipped picture is refused, as before. A text box or a shape both flipped
    # and turned comes in at its turning angle; only the flip is lost. Moved, made another size or turned, it is
    # written as claudia holds it, unflipped, and the export reports that a flip was lost.
    Given a pptx deck with a triangle flipped upside down and a text box flipped left to right
    When I import it
    Then both come in unflipped, and the import reports that a flip was lost
    When I export it to the kept file without changing them
    Then both are still flipped in the file

  @core @app:computes
  @io:packages/claudia-computes-io/tests/test_computes_io_turning_files.py::test_a_turned_chart_comes_in_upright_and_the_kept_file_keeps_its_turn
  Scenario Outline: A turned chart comes in upright, and the kept file keeps its turn
    # CODE-126, D1021: charts do not turn; D1723. A chart I move or make another size is written upright, and the
    # export reports that a turn was lost; a fresh export says it as before (`chart`, detail `rotation`).
    Given a <format> file with a chart turned by 30°
    When I import it
    Then the chart comes in upright, and the import reports that a turn was lost
    When I export it to the kept file without changing the chart
    Then the chart in the file is still turned by 30°

    Examples:
      | format |
      | xlsx   |
      | ods    |
