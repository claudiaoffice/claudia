# The editors draw with the document's fonts (E3.13 slice h; D905, D1041). One file for screen and print.
@draft
Feature: What I see on screen is laid out with the fonts the document was written with

  @core @firefox @app:composes
  Scenario: A page and its print preview use the same font file
    Given a document set in Fraunces that the server has
    When I look at the text and at the print preview
    Then both are drawn with the same Fraunces file

  @core @firefox @app:composes
  Scenario: Text waits a moment for its fonts, then draws once
    Given the document's fonts take half a second to arrive
    When I open it
    Then the text is drawn when they have arrived, and does not change after
    
  @extended @firefox @app:composes
  Scenario: A slow font swaps in without moving me
    Given a font takes three seconds to arrive and I have scrolled to the middle of a long document
    When it arrives
    Then the text is redrawn in it once, and the line I was reading stays where it was

  @extended @firefox @app:composes
  Scenario: A font that never arrives leaves the document usable
    Given a font cannot be fetched
    Then I can type, and the text shows in its stand-in, and Fonts… says what is wrong

  @extended @firefox @app:computes
  Scenario: A cell is drawn in its style's font
    Given a cell style set in Fraunces
    Then the cell and its print preview use the same Fraunces file

  @extended @firefox @app:creates
  Scenario: A text box on a slide is drawn in its style's font
    Given a slide whose text box style is set in Fraunces
    Then the text box and the presenter show use the same Fraunces file

  @extended @desktop @app:composes
  Scenario: The desktop windows draw with the same fonts as the browser
    Given a document set in Fraunces
    When I open it in the Linux, the Windows and the macOS client
    Then each draws the text with the Fraunces file the server sent
