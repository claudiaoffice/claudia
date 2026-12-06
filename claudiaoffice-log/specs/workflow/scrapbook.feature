# The scrapbook: a person's private notes in a floating panel (E16.7)
Feature: I keep notes and pictures beside a document, in a panel only I see
  The scrapbook is a person's private notes in a document (D1110, D1920): text notes and pictures, in folders, pinned
  to places in the text. View ▸ Scrapbook opens it as a floating panel over History & Chat, where Search & replace
  opens too (D1117, D1120). Owners and editors have one; a viewer has none (D1118). The answers of the review are
  D2101.

  # --- opening and closing -----------------------------------------------------------------------------------------

  @core @app:composes
  Scenario: View ▸ Scrapbook opens the panel over History & Chat
    Given a new composes document in which I am Ann, an owner
    When I choose View ▸ Scrapbook
    Then the scrapbook panel lies over History & Chat, as wide as it
    And the page of the document is not covered
    And the panel shows the Inbox, which is empty

  @core
  Scenario Outline: The scrapbook opens in every app
    Given a new <app> document in which I am Ann, an owner
    When I press Ctrl+Shift+Alt+6
    Then the scrapbook panel lies over History & Chat, as wide as it

    Examples:
      | app      |
      | composes |
      | computes |
      | creates  |

  @extended @app:composes
  Scenario: The same key, the close button and Esc close the panel
    Given a new composes document in which I am Ann, an owner
    And the scrapbook panel is open
    When I press Ctrl+Shift+Alt+6
    Then the scrapbook panel is closed and History & Chat shows as before
    When I press Ctrl+Shift+Alt+6 again and then Esc
    Then the scrapbook panel is closed

  @extended @app:composes
  Scenario: A viewer has no scrapbook
    Given a new composes document in which I am Ann, an owner, and Vera is a viewer
    When Vera opens the document and opens the View menu
    Then there is no Scrapbook entry in it
    And Ctrl+Shift+Alt+6 does nothing for Vera

  @extended @app:composes
  Scenario: The panel I move stays where I put it
    Given a new composes document in which I am Ann, an owner
    And the scrapbook panel is open
    When I drag the panel by its grip to the left of the page
    And I close the panel and open it again
    Then the scrapbook panel is where I put it

  # --- the scrapbook and Search & replace ----------------------------------------------------------------------------

  @core @app:composes
  Scenario: Search & replace opens in the same place
    Given a new composes document in which I am Ann, an owner
    When I press Ctrl+F
    Then the Search & replace panel lies over History & Chat, as wide as it

  @core @app:composes
  Scenario: With both open, the one I opened last is on top
    Given a new composes document in which I am Ann, an owner
    And the scrapbook panel is open
    When I press Ctrl+F
    Then the Search & replace panel lies on top of the scrapbook, 24 px to the left and down
    And the edge of the scrapbook panel shows beside it
    When I click the edge of the scrapbook panel
    Then the scrapbook panel is on top

  # --- notes -------------------------------------------------------------------------------------------------------

  @core @app:composes @must-not-break:E16.7
  Scenario: I jot a note, and only I see it
    Given a new composes document in which I am Ann, an owner, and Ben is an editor
    When I press Ctrl+Alt+J, type "Is 11 % weather-corrected?" and press Enter
    Then my Inbox shows the note "Is 11 % weather-corrected?"
    And Ben's scrapbook is empty
    And nothing about the note is in the history or the chat

  @core @app:composes
  Scenario: The jot field at the foot of the panel adds a note
    Given a new composes document in which I am Ann, an owner
    And the scrapbook panel is open
    When I type "Ask Mara about the figures" into the jot field and press Enter
    Then my Inbox shows the note "Ask Mara about the figures"

  @extended @app:composes
  Scenario: My notes are still there when I open the document again
    Given a new composes document in which I am Ann, an owner
    And I have jotted "Ask Mara about the figures"
    When I close the document and open it again with my password
    And I open the scrapbook
    Then my Inbox shows the note "Ask Mara about the figures"

  @core @app:composes
  Scenario: I add a picture as a note
    Given a new composes document in which I am Ann, an owner
    And the scrapbook panel is open
    When I drop a picture file onto the panel
    Then my Inbox shows a picture note with that picture
    And the Media folder shows it too

  @extended @app:composes
  Scenario: Selecting a note opens it into a card with its whole text
    Given a new composes document in which I am Ann, an owner
    And I have jotted a note of three paragraphs
    When I click the note in the scrapbook
    Then the note opens into a card that shows all three paragraphs and when I made it
    And no other note is open

  @extended @app:composes
  Scenario: I change a note's text and remove a note
    Given a new composes document in which I am Ann, an owner
    And I have jotted "Ask Mara" and "Check the boiler data"
    When I open "Ask Mara" and change its text to "Ask Mara about the figures"
    And I remove "Check the boiler data"
    Then my Inbox shows only "Ask Mara about the figures"

  @extended @app:composes
  Scenario: Search finds notes by their words
    Given a new composes document in which I am Ann, an owner
    And I have jotted "Ask Mara about the figures" and "Check the boiler data"
    When I type "boiler" into the scrapbook's search field
    Then the scrapbook shows only "Check the boiler data"

  # --- folders -----------------------------------------------------------------------------------------------------

  @core @app:composes
  Scenario: I file a note into a folder of my own
    Given a new composes document in which I am Ann, an owner
    And I have jotted "Janitor, school 7"
    When I make a folder "Interviews"
    And I move "Janitor, school 7" into "Interviews"
    Then "Interviews" shows "Janitor, school 7"
    And my Inbox is empty

  @core @app:composes
  Scenario: I drag a note into a folder of mine
    Given a new composes document in which I am Ann, an owner
    And I have jotted "Janitor, school 7"
    And I have a folder "Interviews"
    When I drag "Janitor, school 7" onto the folder "Interviews"
    Then "Interviews" shows "Janitor, school 7"
    And my Inbox is empty

  @extended @app:composes
  Scenario: Removing a folder puts its notes back into the Inbox
    Given a new composes document in which I am Ann, an owner
    And my folder "Interviews" holds "Janitor, school 7"
    When I remove the folder "Interviews"
    Then my Inbox shows "Janitor, school 7"

  # --- places ------------------------------------------------------------------------------------------------------

  @core @app:composes
  Scenario: I pin a note to the words I selected
    Given a new composes document in which I am Ann, an owner, with the text "Heating demand fell by 11 % in the first winter."
    And I have jotted "Is 11 % weather-corrected?"
    And the note is selected in the scrapbook
    When I select "fell by 11 %" in the text and press Alt+P
    Then the note's row shows that it has one place
    And a pin flag shows in the margin beside that paragraph

  @core @app:composes
  Scenario: A flag in the margin opens the scrapbook on the notes pinned there
    Given a new composes document in which I am Ann, an owner, with the text "Heating demand fell by 11 % in the first winter."
    And my note "Is 11 % weather-corrected?" is pinned to "fell by 11 %"
    And I have jotted "Ask Mara about the figures"
    And I have closed the scrapbook
    When I click the flag beside that paragraph
    Then the scrapbook shows only "Is 11 % weather-corrected?", with its card open
    When I choose Show all
    Then my Inbox shows "Ask Mara about the figures"

  @extended @app:composes
  Scenario: Go takes me to a place of the note
    Given a new composes document in which I am Ann, an owner, with three pages of text
    And my note "Check this" is pinned to a word on the third page
    When I open the note and press Go beside its place
    Then the third page is in view with that word selected

  @extended @app:composes
  Scenario: A place whose text is gone is shown as lost and kept
    Given a new composes document in which I am Ann, an owner, with the text "Heating demand fell by 11 % in the first winter."
    And my note "Is 11 % weather-corrected?" is pinned to "fell by 11 %"
    When I delete the sentence
    And I open the note
    Then its place says it is lost
    And the note is still there

  # --- sharing a copy ----------------------------------------------------------------------------------------------

  @core @app:composes @two-users
  Scenario: I share a note into the text, and only I see that I did
    Given a new composes document in which I am Ann, an owner, and Ben is an editor
    And I have jotted "Degree days were below average."
    And my cursor is at the end of the first paragraph
    When I open the note and choose Share into document
    Then "Degree days were below average." is in the text where my cursor was
    And the history shows it as my edit
    And my note says when I shared it
    And Ben sees the new text, but nothing about my note
