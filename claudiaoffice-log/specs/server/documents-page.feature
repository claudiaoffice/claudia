# The Documents page of the server settings, and the AI server's states (E3.15 S8, #711; D1886, D1888, D1896, D1973)
# Mock-ups: notes/mockups/e3-15-s8-documents-1-page.svg and e3-15-s8-documents-2-ai-server-states.svg, agreed by the
# owner on 2026-12-09. One page, two parts: what the server keeps, and what runs now.
@draft
Feature: The administrator sees what the server keeps and what runs now

  Background:
    Given a server whose documents run in processes of their own
    And I am signed in to its settings as Anna, an administrator

  # --- kept on this server ---------------------------------------------------------------------------------------

  @core
  Scenario: The page counts the documents by app, with their size on disk
    Given the server keeps 2 composes documents and 1 computes document
    When I open the Documents page
    Then it says 3 documents, of at most the server's maximum
    And it shows composes with 2 documents and computes with 1, each with its size on disk
    And it shows how much space is free on the disk

  @core
  Scenario: Maximum documents is changed on the Documents page
    When I open the Documents page
    And I set Maximum documents to 500 and save
    Then a request to make a 501st document is refused
    And the Access page no longer shows Maximum documents

  # --- in use now ------------------------------------------------------------------------------------------------

  @core
  Scenario: An open document is listed with the people in it
    Given Ben has the composes document "plan" open
    When I open the Documents page
    Then "plan" is listed as running, with 1 person in it

  @core
  Scenario: A document that died is listed as started again
    Given Ben has the composes document "plan" open
    And the document's process on the server dies once
    And Ben's window connects again
    When I open the Documents page
    Then "plan" is listed as started again, with 1 death in the last 5 minutes

  @core
  Scenario: A document held closed is shown on top and can be opened again
    Given the process of the composes document "plan" died 3 times in 5 minutes
    When I open the Documents page
    Then "plan" is shown on top as held closed, with how its last process ended
    And the Documents item of the sidebar shows 1
    When I open "plan" again and confirm
    Then "plan" is no longer held closed
    And Ben can open "plan"

  @extended
  Scenario: The page follows what runs without being reloaded
    Given the Documents page is open
    When Ben opens the composes document "plan"
    Then "plan" appears on the page within a few seconds

  @extended
  Scenario: The limits of open documents are changed on the page
    When I open the Documents page
    And I set at most open at once to 10 and the memory per document to 2048 MiB and save
    Then the server keeps at most 10 documents open at once
    And a document opened from now on may use at most 2048 MiB

  @extended
  Scenario: A server running its documents in its own process says so
    Given a server whose documents run in its own process
    When I open the Documents page
    Then "In use now" says that documents run in the server's own process
    And the limits are still shown

  # --- the AI server's states on the AI page ---------------------------------------------------------------------

  @core
  Scenario: The AI page says the AI server is ready
    Given the local model is chosen and the AI server has answered a question
    When I open the AI page
    Then it says the AI server is ready

  @core
  Scenario: The AI server held down after three ends is started again from the AI page
    Given the local model is chosen
    And the AI server ended 3 times in 5 minutes
    When I open the AI page
    Then it says the AI server is held down, and why it last ended
    When I press Start again
    Then the next question to @ai is answered

  @extended
  Scenario: The AI page says the AI server stopped and starts with the next question
    Given the local model is chosen
    And the AI server ended once
    When I open the AI page
    Then it says the AI server stopped and starts with the next question
