# The print preview narrows the menus to what belongs to printing, and shows the document as it was when I opened it
# (UX-103; D1603, D1645, D906, D917; decisions D1760–D1779). Draft for the owner's review, 2026-12-01.
# How the steps work:
#   - "a menu that changes the document" is checked against the list of entries that stay (D1760), not entry by entry.
#   - @desktop only on the menu bar: the shells draw the menu bar alone (D1645); keys and context menus are the page's.
#   - Ben's change is made in his own window, through the real server.
Feature: In the print preview I can only print, and what I see does not change under my hands

  # -- the menu bar --------------------------------------------------------------------------------------
  @core @firefox @desktop
  Scenario Outline: The menus shrink to printing while the preview is open, in every app
    Given I am the owner of <a document>
    When I open the print preview
    Then the File menu shows only Print…, Close and Quit where the client has it
    And the View menu shows only Dark mode
    And the Preferences menu and the Help menu show all their entries
    And the Edit, Insert, Format and Tools menus each hold only the greyed line "Not while the print preview is open."

    Examples:
      | a document    |
      | a text        |
      | a sheet       |
      | a presentation |

  @core @firefox @desktop @app:composes
  Scenario: Closing the preview brings the whole menu back
    Given I am the owner of a text
    And I have opened the print preview
    When I close the print preview
    Then the Insert menu shows Text Box again
    And the Edit, Format and Tools menus have entries again

  @core @app:composes
  Scenario: Print… in the File menu prints from the preview
    Given I am the owner of a text
    And I have opened the print preview
    When I choose File ▸ Print…
    Then the pages go to print

  @extended @app:composes
  Scenario: Escape closes an open menu first, and the preview only after (UX-108)
    Given I am the owner of a text
    And I have opened the print preview
    When I open the Insert menu and press Escape
    Then no menu is open and the preview is still open
    When I press Escape again
    Then the preview is closed

  # -- keys and other ways in -----------------------------------------------------------------------------
  @core @firefox @app:creates
  Scenario: The key of an entry that is gone does nothing, and says why
    Given I am the owner of a presentation with one slide
    And I have opened the print preview
    When I press the key of Insert ▸ Text Box
    Then the slide has no new text box
    And I am told "Not while the print preview is open."

  @core @app:composes
  Scenario: Pasting in the preview does not change the document
    Given I am the owner of a text that says "Hello"
    And I have copied the word "World"
    And I have opened the print preview
    When I paste
    Then the text still says "Hello" when I close the preview

  @extended @app:computes
  Scenario: A context menu in the preview offers nothing that changes the document
    Given I am the owner of a sheet
    And I have opened the print preview
    When I open the context menu on a page
    Then it offers nothing that changes the sheet

  @extended @app:composes
  Scenario: Chat messages can still be written in the preview
    Given I am the owner of a text
    And I have opened the print preview
    When I send the chat message "Looks good"
    Then the chat shows "Looks good"

  # -- the frozen pages ------------------------------------------------------------------------------------
  @core @two-users @app:composes
  Scenario: Another person's change does not reach my preview until I open it again
    Given I am the owner of a text that says "First", and Ben is an editor of it
    And I have opened the print preview
    When Ben adds a paragraph "Second" in his window
    Then my preview still shows only "First"
    And my preview says "The document has changed since you opened this preview. Close and reopen to see it."
    When I close the print preview
    Then my text shows "First" and "Second"
    When I open the print preview again
    Then my preview shows "First" and "Second"

  @core @two-users @app:creates
  Scenario: A text box another person inserts appears only after I reopen the preview
    Given I am the owner of a presentation with one slide, and Ben is an editor of it
    And I have opened the print preview
    When Ben inserts a text box on the slide in his window
    Then my preview shows the slide without it
    When I close the print preview and open it again
    Then my preview shows the slide with the text box

  @core @two-users @app:composes
  Scenario: What I print is what my preview shows
    Given I am the owner of a text that says "First", and Ben is an editor of it
    And I have opened the print preview
    And Ben has added a paragraph "Second" in his window
    When I download the PDF from the preview
    Then the PDF holds "First" and not "Second"

  @extended @two-users @app:computes
  Scenario: Changing the paper in my preview lays out the pages I opened, not Ben's newer cells
    Given I am the owner of a sheet with "1" in A1, and Ben is an editor of it
    And I have opened the print preview
    And Ben has typed "2" in A1 in his window
    When I choose the paper A5 in the preview
    Then my preview shows "1" in A1 on A5 pages
    And the sheet prints on A5 for everybody

  @extended @app:composes
  Scenario: The note that the document has changed is read out
    Given I am the owner of a text, and Ben is an editor of it
    And I have opened the print preview
    When Ben changes the text in his window
    Then the note that the document has changed is announced to a screen reader
