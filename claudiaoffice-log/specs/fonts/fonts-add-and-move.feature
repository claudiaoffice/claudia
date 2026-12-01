# Adding a font to a document, and moving a kept font to the server (E3.13 slice k; mock-up
# notes/mockups/fonts-9-add-font.svg; D151, D153: a name in a document is never an administrator; D1056–D1060).
# CFF (.otf) files are accepted (owner, 2026-11-30, D1056's notes): the screen draws them, print lays the family out
# in a stand-in until Claudia can print CFF outlines.
Feature: I can get the real font, for my document or for my server, and the server decides who may add

  Background:
    Given "Studio server" has no Segoe UI, and the document "report" asks for it

  @core @firefox @app:composes
  Scenario: Add font… checks the files before anything changes
    Given I am an editor of "report"
    When I press Add font… on Segoe UI and choose SegoeUI.ttf and SegoeUI-Bold.ttf
    Then each file has one line with its family, style, size and whether it may be kept
    And nothing has changed in the document

  @core @firefox @app:composes
  Scenario: Without a sign-in a person can still keep the font in the document
    Given I am an editor and this tab has no administrator's sign-in
    When I add the checked files and choose "Only to this document"
    Then Segoe UI says "✓ Kept"
    And I was not asked for a name or a password

  @core @firefox @app:composes
  Scenario: Choosing the server asks for the administrator's sign-in
    Given I am an editor and this tab has no administrator's sign-in
    When I choose "Add to Studio server"
    Then I am asked for the administrator's name and a password
    When I give a wrong password
    Then I am told it did not work and nothing is added

  @extended @firefox @app:composes @unit:packages/claudia-server/tests/test_server_add_font.py
  Scenario: A person in the document with the administrator's name has no rights because of it
    Given a person called "admin" is an editor of the document, and "admin" is also an administrator account of the server
    When that person chooses "Add to Studio server" without signing in
    Then the sign-in is asked as for anybody else

  @core @firefox @app:composes
  Scenario: With a sign-in the font goes to the server and the document pins it
    Given this tab is signed in to Studio server's settings as an administrator
    When I add SegoeUI.ttf to the server from the dialog
    Then Segoe UI says "✓ As written" and "the same file, from the server"
    And it is listed under Server settings ▸ Fonts
    And the history says that Segoe UI was added to Studio server, naming me and not the administrator account

  @extended @firefox @app:composes
  Scenario: A server nobody named is "this server" in the history, and Server settings asks to name it
    Given the server has no name of its own
    And this tab is signed in to Studio server's settings as an administrator
    When I add SegoeUI.ttf to the server from the dialog
    Then the history says "Segoe UI was added to this server", and no account's name
    When I open Server settings in this tab
    Then it asks me to name the server, and once I name it "Studio server" it no longer asks

  @extended @firefox @app:composes
  Scenario: A font that came with the file is moved to the server from its line
    Given report.docx carried Source Serif 4, kept in the document
    When I press "Add to server…" on its line and sign in as an administrator
    Then the licence is recorded as "This server" with "Embedded in report.docx; licence not stated"
    And the document no longer keeps it, and the line says "✓ As written"

  @extended @firefox @app:composes @io:packages/claudia-server/tests/test_server_this_server_fonts_stay.py
  Scenario: A font that was moved to the server is not given to the people outside it
    Given Source Serif 4 was moved to the server as "This server"
    When the document is downloaded or exported
    Then the file neither carries nor embeds Source Serif 4

  @extended @firefox @app:composes @unit:packages/claudia-server/tests/test_server_font_file.py
  Scenario: The people of a document get a This-server font through the document
    Given Studio Sans is on this server as "This server" and the document asks for it
    When a person with the document open looks at it
    Then it is shown in Studio Sans
    But the same file asked for on its own, outside any document, is refused

  # -- refusals -----------------------------------------------------------------------------------------------------------
  @extended @firefox @app:composes
  Scenario Outline: A file that cannot be added is named with its reason
    When I choose the file "<file>" for Segoe UI
    Then the check says "<said>" and the add button says there is nothing to add

    Examples:
      | file               | said                                  |
      | SegoeUI-Light.ttf  | forbids being embedded                |
      | Arial.ttf          | is Arial, not Segoe UI                |

  @extended @firefox @app:composes
  Scenario: A font with CFF outlines (.otf) may be kept, and the dialogs say that print uses a stand-in for it
    When I choose the file "SegoeUI-Black.otf" for Segoe UI
    Then the check says "may be kept" and "Shown on screen; printed in a stand-in until Claudia can print this kind of font"
    When I add it only to this document
    Then Segoe UI says "✓ Kept"
    And its line says "shown on screen; printed in a stand-in until Claudia can print this kind of font"

  @extended @firefox @two-users @app:composes
  Scenario: Another editor sees the font as soon as it is added
    Given Ben is an editor of "report" with the dialog open
    When I add Segoe UI to this document
    Then Ben's line of Segoe UI changes to "✓ Kept" without his reloading
