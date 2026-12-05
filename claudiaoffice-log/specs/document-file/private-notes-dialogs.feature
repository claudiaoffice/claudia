# What the dialogs say about a person's private notes (E16.8)
@app:composes
Feature: The dialogs tell a person what happens to her private notes
  A person's private notes are her scrapbook (D1110). They open with her own password only: not with the recovery key,
  and not for an owner (D1111). Leaving the document or being removed deletes them (D1112). The dialogs where this
  happens say so in words, before anything is lost, and nobody learns whether another person has any notes. The
  answers of the review are D1922.

  @core
  Scenario: Leaving the document says that my private notes will be deleted
    Given a new composes document in which I am Ann, an owner, and Ben is an editor
    When Ben opens the document and chooses File ▸ Manage ▸ My Role… ▸ Leave the Document…
    Then Ben is told that his private notes in this document are deleted when he leaves
    And Ben is offered to export his private notes first

  @core @must-not-break:E16.8
  Scenario: I export my private notes before I leave, and they are in the file I get
    Given a new composes document in which I am Ann, an owner, and Ben is an editor
    And Ben has jotted "Ask Mara about the figures" into his scrapbook
    When Ben opens the document and chooses File ▸ Manage ▸ My Role… ▸ Leave the Document…
    And Ben presses Export my private notes
    Then Ben gets a file that holds "Ask Mara about the figures"
    And Ben has not left the document yet

  @extended
  Scenario: I leave after exporting, and my private notes are gone with me
    Given a new composes document in which I am Ann, an owner, and Ben is an editor
    And Ben has jotted "Ask Mara about the figures" into his scrapbook
    When Ben exports his private notes and then leaves the document with his password
    Then Ben is back at the list of documents
    And when Ann adds Ben again, Ben's scrapbook is empty

  @extended
  Scenario: A viewer's leave dialog says nothing about private notes
    Given a new composes document in which I am Ann, an owner, and Vera is a viewer
    When Vera opens the document and chooses File ▸ Manage ▸ My Role… ▸ Leave the Document…
    Then Vera is not told anything about private notes

  @core
  Scenario: Using the recovery key tells me first that my private notes cannot come back
    Given a new composes document in which I am Ann, an owner, and Ben is an editor
    When Ben goes to open the document and presses I forgot my password
    Then Ben is told that the recovery key gives him a new password but not his private notes
    And Ben is told that his scrapbook in this document starts empty again

  @extended @unit:packages/claudia-server/tests/test_server_scrapbook.py
  Scenario: After the recovery key my scrapbook is empty, and I can jot into it again
    Given a new composes document in which I am Ann, an owner, and Ben is an editor
    And Ben has jotted "Ask Mara about the figures" into his scrapbook
    When Ben opens the document with the recovery key and a new password
    Then Ben's scrapbook is empty
    And Ben can jot "A fresh start" into his scrapbook

  @extended @unit:packages/claudia-document-file/tests/test_private_notes.py
  Scenario: Changing my password keeps my private notes
    Given a new composes document in which I am Ann, an owner, and Ben is an editor
    And Ben has jotted "Ask Mara about the figures" into his scrapbook
    When Ben changes his password and opens the document with the new one
    Then Ben's scrapbook holds "Ask Mara about the figures"

  @extended @unit:packages/claudia-server/tests/test_server_scrapbook.py
  Scenario: Exporting the document never takes anybody's private notes along
    Given a new composes document in which I am Ann, an owner, and Ben is an editor
    And Ben has jotted "Ask Mara about the figures" into his scrapbook
    When Ann exports the document as an ODF text and Ben exports it as a Word document
    Then neither file holds "Ask Mara about the figures"

  # The owner's remove dialog already says "Any private notes of this person are deleted." without saying whether
  # there are any: keys-and-people.feature, "Ann removes Ben, and Ben is out at once".
