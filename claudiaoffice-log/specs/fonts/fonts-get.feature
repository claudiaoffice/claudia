# Getting an open font from a font source with one click (E3.13 slice d; mock-up notes/mockups/fonts-11-get-from-a-font-source.svg;
# D1800, D1802–D1807). The font sources are those Claudia ships (D1807): Google Fonts and the Liberation fonts. In the
# tests a fake font source serves the files from the test's own folder; no scenario reaches the internet.
# Here: "Studio server" gets open fonts (the switch is on), and the document "report" asks for Lato and Lora (missing,
# on Google Fonts), Liberation Serif (drawn in Tinos, on the Liberation fonts) and Calibri (drawn in Carlito, no font
# source has it). Approved by the owner on 2026-12-02 ("start coding").
Feature: I get a missing open font onto the server with one click, and my document shows it as written

  Background:
    Given "Studio server" gets open fonts when a document asks for them
    And the document "report" asks for Lato, Lora, Liberation Serif and Calibri, which Studio server does not have

  # ---------------------------------------------------------------------------------------------------- d2: Get
  @core @firefox @app:composes
  Scenario: Get puts the font on the server and the document shows it as written
    Given I am an editor of "report"
    When I open Fonts… and press Get on Lato
    Then the Lato row says "Getting…" with how much of it has arrived
    And then Lato says "✓ As written" with "got from Google Fonts just now"
    And the history has one line "<me> got Lato from Google Fonts for Studio server"
    And the text in Lato is drawn in Lato

  @core @firefox @app:composes
  Scenario: Only the rows a font source has get a Get button
    Given I am an editor of "report"
    When I open Fonts…
    Then Lato, Lora and Liberation Serif have Get, and Calibri has none
    And Calibri's line says it is Microsoft's font, which no font source has
    And the sentence at the top offers "Get all 3 from font sources"

  @core @firefox @app:composes
  Scenario: Get all gets every font a source has, in one history line
    Given I am an editor of "report"
    When I open Fonts… and press "Get all 3 from font sources"
    Then Lato and Lora say "✓ As written", and Liberation Serif says "✓ As written"
    And the history has one line naming the three fonts and where each came from

  @extended @firefox @app:creates
  Scenario: Get works the same in creates and computes
    Given a presentation "talk" asks for Lato, which Studio server does not have
    When I open Fonts… and press Get on Lato
    Then Lato says "✓ As written"

  @extended @firefox @app:composes
  Scenario: A viewer sees what is missing, but no Get
    Given I am a viewer of "report"
    When I open Fonts…
    Then no row has a Get button and there is no "Get all"

  @extended @firefox @app:composes
  Scenario: Closing the dialog does not stop a Get
    Given I am an editor of "report"
    When I press Get on Lato and close Fonts… at once
    Then a moment later the text in Lato is drawn in Lato
    And the history has the line "<me> got Lato from Google Fonts for Studio server"

  @extended @firefox @app:composes
  Scenario: Another window of the document sees the Get as it happens
    Given Ann and Ben both have "report" open with Fonts… open
    When Ann presses Get on Lato
    Then Ben's Lato row says "Getting…" too
    And then Ben's Lato row says "✓ As written"

  @extended @firefox @app:composes
  Scenario: Undo takes back the pin, the server keeps the font
    Given I got Lato for "report"
    When I undo
    Then the step is undone, and Lato still says "✓ As written", since Studio server has it now
    And Studio server still has Lato

  # ---------------------------------------------------------------------------------------- d2: two at once
  @extended @unit:packages/claudia-server/tests/test_server_font_getting.py
  Scenario: Two documents ask for the same font at once, and it is got once
    Given the documents "report" and "letter" both ask for Lora
    When an editor of each presses Get on Lora at the same moment
    Then Lora is downloaded once
    And each document has its own history line naming its own person

  @extended @firefox @app:composes
  Scenario: A row says it waits while another document gets the font
    Given an editor of "letter" is getting Lora
    When I press Get on Lora in "report"
    Then the Lora row says "Waiting: Lora is being got for another document on this server"
    And then Lora says "✓ As written"

  @extended @unit:packages/claudia-server/tests/test_server_font_getting.py
  Scenario: A font the server already has is not downloaded again
    Given Studio server got Lato for another document
    When an editor of "report" presses Get on Lato
    Then nothing is downloaded and the document pins the server's Lato in one step

  @extended @unit:packages/claudia-server/tests/test_server_font_getting.py
  Scenario: The server restarts during a Get
    Given an editor of "report" is getting Lato
    When the server restarts before it has arrived
    Then nothing was added to the server and nothing changed in the document
    And after opening "report" again Lato offers Get again

  # -------------------------------------------------------------------------------------------- d2: failures
  @core @firefox @app:composes
  Scenario: A font source that cannot be reached
    Given Google Fonts cannot be reached from Studio server
    When I press Get on Lato
    Then the Lato row says "Google Fonts could not be reached from this server. Nothing changed. Try again later."
    And Lato still offers Get

  @extended @unit:packages/claudia-fonts/tests/test_fonts_sources.py
  Scenario Outline: A file that is not the one expected is never used
    Given <source> serves a file for <family> that is not the one in Claudia's list
    When an editor presses Get on <family>
    Then the row says "A file was not the one expected, so it was not used. Nothing changed."
    And nothing was added to the server

    Examples:
      | source               | family           |
      | Google Fonts         | Lato             |
      | the Liberation fonts | Liberation Serif |

  @extended @unit:packages/claudia-fonts/tests/test_fonts_sources.py
  Scenario: A release archive is opened with care
    Given the Liberation fonts' archive holds a file outside its folder, or a file far larger than the list says
    When an editor presses Get on Liberation Serif
    Then nothing is taken out of the archive and nothing was added to the server

  @extended @unit:packages/claudia-server/tests/test_server_font_getting.py
  Scenario: The server's space for got fonts is full
    Given the fonts got from font sources fill the server's limit
    When an editor presses Get on Lato
    Then the row says "The server's space for fonts is full (2 GB). Ask an administrator to make room."

  @extended @unit:packages/claudia-server/tests/test_server_font_getting.py
  Scenario: A page asks for a family the document does not ask for
    When a page sends Get for "Roboto", which no style of "report" asks for
    Then the server refuses and gets nothing

  @extended @unit:packages/claudia-server/tests/test_server_font_getting.py
  Scenario: At most 20 fonts at a time
    Given a document asks for 25 fonts that Google Fonts has
    When an editor presses Get all
    Then 20 are got, and the sentence offers to get the other 5

  # ---------------------------------------------------------------------------- d3: Server settings ▸ Fonts
  @core @firefox
  Scenario: The administrator switches getting off, and the Get buttons go
    Given I am signed in to Studio server's settings
    When I switch off "Get open fonts when a document asks for them"
    Then an editor of "report" who opens Fonts… sees no Get and no "Get all"

  @extended @firefox
  Scenario: The settings page shows the space got fonts take
    Given Studio server got Lato and Lora from font sources
    When I open Server settings ▸ Fonts
    Then it says how much fonts got from font sources take, of 2 GB
    And "Lato · Google Fonts" is a collection that says it was got on request, its licence and "Anywhere"
    And it names no document and no person

  @extended @firefox
  Scenario: The administrator changes the limit
    Given I am signed in to Studio server's settings
    When I change the limit for fonts got from font sources to 500 MB
    Then the space line says "of 500 MB"

  @core @firefox
  Scenario: Removing a got collection deletes it for real, and says so first
    Given Studio server got Lato, and "report" pins it and is open
    When I choose Remove collection… on "Lato · Google Fonts"
    Then the dialog says 1 document open now asks for Lato and will show it in a stand-in
    And it says which files are deleted from the server's disk, with their copies for browsers
    And Cancel has the focus
    When I remove it
    Then Studio server no longer has Lato, nor any copy of it for browsers
    And "report" shows Lato missing, with Get

  # ---------------------------------------------------------------------------------- d1: the font sources list
  @extended @unit:packages/claudia-fonts/tests/test_fonts_sources.py
  Scenario: The first source in the list answers for a family
    Given a family is in two font sources
    Then Get gets it from the source listed first

  @extended @unit:packages/claudia-fonts/tests/test_fonts_sources.py
  Scenario: A style-linked name gets the whole family
    Given a style asks for "Open Sans Light"
    Then Get gets every file of Open Sans

  @extended @unit:packages/claudia-fonts/tests/test_fonts_starter.py
  Scenario: Segoe UI is drawn in Selawik out of the box
    Given a server that has only the fonts shipped with Claudia
    Then a document that asks for Segoe UI shows it as a stand-in in Selawik, with the same widths
