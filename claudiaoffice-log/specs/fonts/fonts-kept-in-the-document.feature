# What a document keeps of its fonts, and what a download leaves out (E3.13 slices g and j; D1041, D93;
# notes/e3-13-fonts-in-the-document-architecture.md). Server first: the server holds the fonts, the document keeps only
# what the server lacks, or what a person asks it to keep.
Feature: A document looks the same wherever it is opened, and carries only the fonts it needs

  Background:
    Given "Studio server" ships Inter and Fraunces, and has no Source Serif 4

  @core @firefox @app:composes
  Scenario: A font the server lacks is kept in the document
    Given a document whose style "Quote" asks for Source Serif 4, and I hold the font file
    When I add Source Serif 4 to this document
    Then the line of Source Serif 4 says "✓ Kept"
    And the document opens as written on a server that has no Source Serif 4

  @core @firefox @app:composes
  Scenario: Fonts the server has are not kept unless I ask
    When I open Fonts… in a document that uses Inter
    Then the box "Also keep the fonts this server has" is not ticked
    When I tick it
    Then it says what it costs in megabytes
    And the document also keeps Inter and Fraunces

  @extended @firefox @app:composes @unit:packages/claudia-server/tests/test_server_fonts_dialog.py
  Scenario: A font that may only stay on this server is never kept
    Given an administrator added the licensed font "Studio Sans" to this server as "This server"
    When I tick "Also keep the fonts this server has"
    Then Studio Sans is not kept and the dialog says it may only stay on this server

  @extended @firefox @app:composes @unit:packages/claudia-server/tests/test_server_fonts_in_document.py
  Scenario: A kept font is never "other version"
    Given the document keeps Source Serif 4 and a newer file of it is added to the server
    When I open Fonts…
    Then Source Serif 4 says "✓ Kept" and not "≠ Other version"

  @extended @firefox @app:composes
  Scenario: A family is kept whole
    Given I add Source Serif 4 from its Regular file
    Then the document also asks the server's check for its Bold and Italic files, and keeps the whole family that I hold

  # -- limits --------------------------------------------------------------------------------------------------------------
  @extended @firefox @app:composes
  Scenario: A font file of more than 8 MB is not kept
    When I add a font file of 9 MB
    Then the check says it is too large to keep, and the font stays as it was

  @extended @firefox @app:composes
  Scenario: A document keeps at most 24 MB of fonts
    Given the document already keeps 22 MB of fonts
    When I add a font of 3 MB
    Then the check says the document would keep more than 24 MB, and nothing is added

  @extended @firefox @app:composes
  Scenario: A font whose own rules forbid embedding is refused in words
    When I add a font file that allows preview and print only
    Then the check says so with the reason, and nothing is added

  # -- a font nobody asks for ----------------------------------------------------------------------------------------------
  @core @firefox @app:composes @unit:packages/claudia-server/tests/test_server_kept_fonts_download.py
  Scenario: A download leaves out fonts no style asks for any more
    Given the document keeps Source Serif 4 and I replace it with Inter in every style
    When I download the document without its history
    Then the downloaded file does not contain Source Serif 4
    And the document on the server still holds it until a copy is made

  @extended @firefox @app:composes @unit:packages/claudia-server/tests/test_server_kept_fonts_download.py
  Scenario: A download with history keeps the fonts of named checkpoints
    Given the checkpoint "Draft 1" used Source Serif 4, and no style asks for it now
    When I download the document with its history
    Then the downloaded file contains Source Serif 4
    When I download it without its history
    Then it does not

  @extended @firefox @app:composes
  Scenario: Going back past a dropped font shows that moment in a stand-in
    Given a downloaded copy that left out Source Serif 4, opened as a new document
    When I replay the history to a moment that used it
    Then the text shows in a stand-in, and the Fonts… line says "✗ Missing"

  @extended @firefox @app:composes @io:packages/claudia-server/tests/test_server_embedded_fonts.py
  Scenario: An export embeds kept fonts where the font allows it
    Given the document keeps Source Serif 4, whose rules allow embedding
    When I export as .odt, then as .docx
    Then both files carry Source Serif 4
    And a font that does not allow embedding is named but not carried

  @extended @firefox @app:composes @io:packages/claudia-server/tests/test_server_embedded_fonts.py
  Scenario: An export never writes a stand-in
    Given Calibri is shown in Carlito
    When I export as .docx
    Then the file names Calibri and does not carry or name Carlito
