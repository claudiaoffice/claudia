# Fonts an imported file carries, and how they are written back (E3.13 slice j). ODF (odt, odp, ods) and docx first;
# pptx and xlsx do not carry fonts in a form Claudia reads yet.
@io:packages/claudia-server/tests/test_server_embedded_fonts.py
Feature: An imported document brings its fonts, and an export gives them back

  Background:
    Given "Studio server" does not have the font "Source Serif 4"

  @core @firefox @app:composes
  Scenario Outline: The fonts a file carries are kept in the document
    When I import a <format> file that carries Source Serif 4
    Then Fonts… says "✓ Kept" for Source Serif 4
    And the text shows in Source Serif 4

    Examples:
      | format |
      | odt    |
      | docx   |

  @extended @firefox @app:creates
  Scenario: A presentation brings its fonts too
    When I import an .odp file that carries Source Serif 4
    Then Fonts… says "✓ Kept" for Source Serif 4

  @extended @firefox @app:computes
  Scenario: A workbook brings its fonts too
    When I import an .ods file that carries Source Serif 4
    Then Fonts… says "✓ Kept" for Source Serif 4

  @extended @firefox @app:composes
  Scenario: A font the file carries but forbids embedding is not kept, and is said
    When I import a .docx file that carries a font marked "preview and print only"
    Then Fonts… says "✗ Missing" for it, with the reason

  @extended @firefox @app:composes
  Scenario: A font the server already has is not kept from the file
    When I import an .odt file that carries Inter
    Then Fonts… says "✓ As written" for Inter, from the server

  @extended @firefox @app:composes
  Scenario: A file with a damaged font still opens
    When I import a .docx file whose embedded font is damaged
    Then the document opens, and Fonts… says the font could not be read

  @extended @firefox @app:composes
  Scenario: A file with an oversized font keeps the font out and says why
    When I import an .odt file that carries a 10 MB font
    Then the document opens, and Fonts… says it is too large to keep

  @core @firefox @app:composes
  Scenario Outline: A round trip keeps the fonts and the original names
    Given I imported a <format> file asking for Arial and Source Serif 4, which it carries
    When I export it as <format>
    Then the file asks for Arial and Source Serif 4, and carries Source Serif 4 but not Arial

    Examples:
      | format |
      | odt    |
      | docx   |
