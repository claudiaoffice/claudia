# The fonts of a document, and whether they are the ones it was written with (E3.13 slice i; mock-ups
# notes/mockups/fonts-3-fonts-in-this-document.svg and fonts-10-replace-and-notice.svg; D306, D1306).
#
# Words (glossary): "as written" = the very file the document was written with is here; "stand-in" = not here, a font
# with the same widths is shown; "missing" = not here, nothing with its widths; "kept" = the file is inside the document.
# "Other version" = the same family, another file than the one the document was written with.
# The missing font of these scenarios is Aptos (Office's default since 2023): since Selawik ships, Segoe UI is a same-widths
# stand-in and no longer missing (D1807, 2026-12-02).
Feature: I can see which fonts my document asks for and whether it looks as it was written

  Background:
    Given "Studio server" has Inter and Fraunces, and has neither Calibri nor Aptos
    And the document "report" was imported from report.docx, whose styles ask for Fraunces, Inter, Calibri and Aptos

  # -- the way in ---------------------------------------------------------------------------------------------------
  @core @firefox @desktop @app:composes
  Scenario Outline: Fonts… is in the Style menu of every app, with the same key
    Given I am <role> of a <app> document
    When I open Format, then Style
    Then the Style menu offers Fonts… with Ctrl+Shift+F
    When I press Ctrl+Shift+F
    Then the dialog "Fonts in this document" opens

    Examples:
      | role      | app      |
      | the owner | composes |
      | an editor | computes |
      | a viewer  | creates  |

  @extended @firefox @app:composes
  Scenario: A viewer sees the list but nothing that changes the document
    Given I am a viewer of "report"
    When I open Fonts…
    Then I see every font with its status
    And there is no Replace…, no Add font…, no Add to server… and no checkbox I can change

  # -- the list ----------------------------------------------------------------------------------------------------
  @core @firefox @app:composes
  Scenario: Every font the styles ask for has one line, with its status in words and a sign
    Given I am the owner of "report"
    When I open Fonts…
    Then the line of Fraunces says "✓ As written" and "the same file, from the server"
    And the line of Calibri says "≈ Stand-in" and "Carlito: same widths, same breaks"
    And the line of Aptos says "✗ Missing" and "Inter: widths differ"

  @core @firefox @app:composes
  Scenario: One sentence first says whether the document looks as written
    Given I am the owner of "report"
    When I open Fonts…
    Then the first thing in the dialog is one sentence that counts the fonts that are not as written
    And it names the styles' purposes (the footer) and not cells or pages
    And it says that a stand-in with the same widths keeps the line breaks

  @extended @firefox @app:composes
  Scenario: When every font is as written the dialog says so
    Given a document whose styles ask for Inter and Fraunces only
    When I open Fonts…
    Then the sentence says all fonts are as written, and no line has a button except the checkbox

  @core @firefox @app:composes
  Scenario: Used by names the paragraph styles, also those that only inherit the font
    Given "Body text" sets Inter and "List" and "Caption" are based on "Body text"
    When I open Fonts… and open the list of styles of Inter
    Then it names Body text, List and Caption, and says Body text sets it and the others inherit it
    When I follow the name "Caption"
    Then Edit… opens for the style Caption

  @extended @firefox @app:creates @unit:packages/claudia-server/tests/test_server_fonts_dialog.py
  Scenario: In a presentation the styles are those of the paragraphs in text boxes and shapes
    Given a presentation whose text boxes and shapes use the paragraph style "Quote" set in Source Serif 4
    When I open Fonts…
    Then Source Serif 4 is used by "Quote" and by no style of a slide, a shape outline or a box

  @extended @firefox @app:computes @unit:packages/claudia-server/tests/test_server_fonts_dialog.py
  Scenario: In a workbook the styles are those of cells and of text on slides
    Given a workbook whose cell style "Total" is set in Aptos
    When I open Fonts…
    Then Aptos is used by "Total"

  @extended @firefox @app:composes @unit:packages/claudia-server/tests/test_server_fonts_dialog.py
  Scenario: A style nothing is applied to still counts
    Given a style "Spare" that no paragraph has, set in Calibri
    When I open Fonts…
    Then Calibri is used by "Spare"

  # -- Replace… ------------------------------------------------------------------------------------------------------
  @core @firefox @app:composes
  Scenario: Replace… changes the font of the styles that set it, as one step
    Given I am an editor of "report" and "Footer" sets Aptos
    When I open Fonts…, choose Replace… on Aptos and pick Inter
    Then the line of Aptos is gone and Inter is used by Footer as well
    And the history has one entry "Aptos replaced by Inter in 1 style"
    When I undo
    Then the line of Aptos is back, as missing

  @extended @firefox @app:composes @unit:packages/claudia-server/tests/test_server_fonts_dialog.py
  Scenario: Styles based on the replaced style follow it
    Given "Body text" sets Calibri and "List" is based on "Body text"
    When I replace Calibri with Inter
    Then "List" is shown in Inter and its own definition has not changed

  @extended @firefox @app:composes @unit:packages/claudia-server/tests/test_server_fonts_dialog.py
  Scenario: Later families of a style's list are left alone
    Given a style asks for "Aptos, Arial, sans-serif"
    When I replace Aptos with Inter
    Then the style asks for "Inter, Arial, sans-serif"

  @extended @firefox @app:composes
  Scenario: A name that is not here can be typed
    When I choose Replace… on Aptos and type "Aptos Display"
    Then the document asks for "Aptos Display" and its line says missing

  @extended @firefox @app:composes
  Scenario: A replaced font is exported under its new name
    Given I replaced Aptos with Inter
    When I export the document as .docx
    Then the file names Inter and not Aptos

  # -- the notice on opening ---------------------------------------------------------------------------------------------
  @core @firefox @app:composes
  Scenario: Opening a document that may break shows one notice with a way to the dialog
    When I open "report"
    Then under the header bar a notice says Aptos is missing
    When I press Fonts… in the notice
    Then the dialog "Fonts in this document" opens

  @extended @firefox @app:composes
  Scenario: A same-width stand-in is quiet
    Given a document whose only font that is not as written is Calibri, shown in Carlito
    When I open it
    Then no notice is shown

  @extended @firefox @app:composes
  Scenario: Dismissing the notice keeps it away for me and that document
    Given the notice is shown
    When I press Dismiss and open the document again
    Then no notice is shown to me
    But another person who opens it sees it

  # -- other version -------------------------------------------------------------------------------------------------------
  @extended @firefox @app:composes
  Scenario: Another file of a family than the document was written with is said, and re-pinning is a step
    Given the document was written with Liberation Serif 2.1.3 and this server has 2.1.5
    When I open Fonts…
    Then the line says "≠ Other version" and "2.1.5 here; written with 2.1.3"
    When I press "Use this version"
    Then the line says "✓ As written"
    And the history has an entry for it
