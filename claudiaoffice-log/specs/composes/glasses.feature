# Glasses and glosses in composes (E17.6, D1840, D1841, D1842, D1851, D1857)
# Architecture: notes/e17-6-e17-3-architecture.md. The owner's answers before the specs are D1857. Built together with
# the spelling glasses (E17.3, specs/composes/spelling-glasses.feature), which are the first glasses through this
# layer; the scenarios here use them because they are the only glasses yet.
#
# Glasses are a person's own: she puts them on, only she sees their glosses, and nothing they find is ever stored.
# Mock: notes/mockups/e17-glosses-in-composes.svg (variant A, "quiet").
# Words in the glossary: Glasses, Gloss, Alternative.
Feature: A writer puts on glasses and sees their glosses quietly in her text

  As a writer, I want to put on and take off writing glasses with one click or key and see their glosses quietly in
  my text, so that help is there when I want it and gone when I don't.

  # --- putting glasses on and off -----------------------------------------------------------------------------------

  @core
  Scenario: A writer puts on spelling glasses with F7 and takes them off again
    Given Ann edits a German text that has "Adress" in it, with no glasses on
    When she presses F7
    Then View ▸ Writing ▸ Spelling is ticked
    And "Adress" gets a wavy underline and a tick in the margin
    When she presses F7 again
    Then Spelling is not ticked and the text has no glosses

  @extended
  Scenario: All glasses are off in a document she opens for the first time
    Given Ann wears spelling glasses in one document
    When she opens another document for the first time
    Then no glasses are on in it

  @extended
  Scenario: Her glasses stay on when she opens the document again, on another client
    Given Ann, an editor, puts on spelling glasses in a document
    When she opens the document again in another browser
    Then spelling glasses are still on there

  @extended
  Scenario: A viewer can put glasses on, and they stay on in her browser
    Given Vera may only view a document
    When she puts on spelling glasses and reloads the page
    Then spelling glasses are still on
    And her glosses offer no alternative to take

  # --- only she sees them, and nothing keeps them --------------------------------------------------------------------

  @core
  Scenario: Only the person wearing the glasses sees their glosses
    Given Ann and Ben edit the same German text, and Ann wears spelling glasses
    When Ben types "Adress" into Ann's paragraph
    Then Ann sees "Adress" glossed within about half a second after Ben pauses
    And Ben sees no gloss

  @unit:packages/claudia-server/tests/test_server_glasses.py::test_glasses_leave_nothing_in_the_document_or_its_history @unit:web/tests/glasses.test.ts
  Scenario: Nothing anywhere keeps a gloss
    Given Ann wears spelling glasses and "Adress" is glossed
    Then the document's history and chat say nothing of glosses
    And its export to docx, its print and its preview show no gloss

  @unit:packages/claudia-server/tests/test_server_glasses.py::test_a_reading_whose_paragraph_changed_meanwhile_is_not_used @unit:web/tests/glasses.test.ts
  Scenario: A gloss on words that changed meanwhile is not shown
    Given Ann wears spelling glasses
    When she types "Adress" and corrects it to "Adresse" before the server has read it
    Then no gloss appears on "Adresse"

  # --- reaching a gloss ----------------------------------------------------------------------------------------------

  @core
  Scenario: A gloss opens on hover and on keyboard focus and lists every gloss at the spot
    Given Ann wears spelling glasses and "Adress" is glossed
    When she points at "Adress"
    Then a gloss says "Spelling · German" and why, with its alternatives and "Dismiss here"
    And the same gloss opens when the caret reaches the word with Alt+F7

  @extended
  Scenario: Alt+F7 and Alt+Shift+F7 go from gloss to gloss, and a screen reader reads each
    Given Ann wears spelling glasses and three words are glossed
    When she presses Alt+F7 three times
    Then the caret goes to each glossed word in order of the text and its gloss opens
    And a screen reader says "Spelling gloss: “Adress” is not a German word"
    When she presses Alt+Shift+F7
    Then the caret goes back to the gloss before

  @extended
  Scenario: Dismissed here stays away until she takes the glasses off and on
    Given Ann wears spelling glasses and "Adress" is glossed
    When she chooses "Dismiss here" on it
    Then "Adress" has no gloss, also after she reloads the page
    When she takes spelling glasses off and puts them on again
    Then "Adress" is glossed again

  @extended
  Scenario: A dismissal lapses when the words change
    Given Ann dismissed the gloss on "Adress"
    When she changes the word to "Adreess"
    Then "Adreess" is glossed

  # --- the shells, the browser, the words ----------------------------------------------------------------------------

  @unit:web/tests/glasses.test.ts
  Scenario: The browser's own spell checker is off in the document's text
    Given a composes document with a paragraph, a table and a text box
    Then none of their text is checked by the browser's own spell checker, with glasses on or off

  @unit:clients/linux/tests/test_manifest.py
  Scenario: The desktop clients have the same entries and keys
    Given Claudia Composes in the Linux client
    Then View ▸ Writing has Spelling (F7), Next gloss (Alt+F7) and Previous gloss (Alt+Shift+F7)
    And F7 there puts spelling glasses on as in the browser

  @extended
  Scenario: The menu entries and the gloss notes are in her language
    Given Ann reads Claudia in German and wears spelling glasses
    Then the menu says Ansicht ▸ Schreiben ▸ Rechtschreibung
    And the gloss on "Adress" says why in German
