# The language detector (E17.2, D1843, D1848, D1856)
# Architecture: notes/e17-2-architecture.md. The owner's answers to the questions before the specs are D1856.
#
# The detector gives each word of a text a language and a confidence, for the glasses (E17.3 and later) to read; no
# person ever sees it, so every scenario here is checked through the server's language service, without a browser,
# except the switch on the Server settings page. The examples run on the real German and English packages (E17.9) in
# the test bench's CI job, and on the small test packages in every other run. A stated language is the document's
# today (D915); a paragraph's and a few words' come with E17.7, and the detector takes them already.
# Words in the glossary: Glasses, Language.
@draft
Feature: The server knows which language each word of a text is in

  As a writer who mixes languages, I want Claudia to know which language each of my words is in, so that the glasses
  neither flag correct English inside German nor miss a German typo.

  # --- the first detector, on the story's examples ------------------------------------------------------------------

  Scenario: A misspelled German word in a German sentence is German
    Given a server with the German and the English package
    When it reads "meine neue Adress ist in Berlin" stated as German
    Then "Adress" is German
    And every other word is German

  Scenario: A misspelled English word in an English sentence is English
    Given a server with the German and the English package
    When it reads "my adress is in London" stated as English
    Then "adress" is English
    And every other word is English

  Scenario: English words inside a German sentence are English
    Given a server with the German and the English package
    When it reads „Na dann", meinte Klaus, „bye und take care." stated as German
    Then "bye", "take" and "care" are English
    And "Na", "dann", "meinte", "Klaus" and "und" are German

  Scenario Outline: A word that is right in both languages keeps the stated language
    Given a server with the German and the English package
    When it reads "<text>" stated as <stated>
    Then "<word>" is <stated>

    Examples:
      | text                         | stated  | word |
      | Er hob die Hand und winkte   | German  | Hand |
      | Sie kam also doch nicht      | German  | also |
      | She raised her hand also     | English | also |

  Scenario: A word of a script no installed language uses has no language
    Given a server with the German and the English package
    When it reads "Wir fahren nach Москва im Mai" stated as German
    Then "Москва" has no language, with a low confidence
    And the words around it are German

  # --- what the detector takes and gives ----------------------------------------------------------------------------

  Scenario: Every word gets a language and a confidence; numbers and punctuation get none
    Given a server with the German and the English package
    When it reads "Ich habe 3 Äpfel, nicht mehr." stated as German
    Then each of "Ich", "habe", "Äpfel", "nicht" and "mehr" has a language and a confidence between 0 and 1
    And "3", "," and "." have no language

  Scenario: Words stated as "no language" are never given one
    Given a server with the German and the English package
    When it reads "Der Befehl ls -la zeigt alles" stated as German, with "ls -la" stated as no language
    Then "ls" and "la" have no language
    And "Der", "Befehl", "zeigt" and "alles" are German

  Scenario: The most specific stated language is the starting point
    Given a server with the German and the English package
    When it reads "Das Wort gift heißt hier Gift" stated as German, with the first "gift" stated as English
    Then the first "gift" is English
    And the second "Gift" is German

  Scenario: A text with no language stated is read by its words alone
    Given a server with the German and the English package
    When it reads "the house is small" with no language stated
    Then every word is English

  Scenario: A language the server has no package for is not guessed
    Given a server with only the German package
    When it reads "my adress is in London" stated as English
    Then no word is English
    And the answer says the server has no language package for en

  Scenario: The same text gives the same answer every time
    Given a server with the German and the English package
    When it reads the same mixed-language sentence twice
    Then both answers are the same, word for word

  Scenario: Detecting changes nothing in the document
    Given a German text in composes, with its history
    When the server reads its words with the detector
    Then the document, its history and an export of it are as they were

  # --- other detectors and the switch -------------------------------------------------------------------------------

  Scenario: Another detector is a Python file in the server's detectors folder
    Given a file in STATE_DIR/detectors that defines a detector named "everything-german"
    When the server starts
    Then its start-up banner names the detectors "claudia" and "everything-german"

  Scenario: A detector file that cannot be loaded is left out and named
    Given a file in STATE_DIR/detectors that raises an error when it is loaded
    When the server starts
    Then its start-up banner names that file and why it was left out
    And the server starts with its other detectors

  Scenario: The administrator switches the detector on the Server settings page
    Given a server with the detectors "claudia" and "everything-german", using "claudia"
    And an administrator signed in on the Server settings page
    When she picks "everything-german" under Writing tools and applies it
    Then the next text the server reads is read by "everything-german", without a restart
    And the page says who changed it and when

  # --- the test bench -----------------------------------------------------------------------------------------------

  Scenario: The test bench scores every detector with one command
    Given the test bench's mixed-language sentences, each word with its right language
    When "python -m claudia_language bench" runs on a folder with the German and the English package
    Then it reports, per detector, how many words got the right language out of how many
    And it fails when the first detector gets any of E17.2's examples wrong

  Scenario: The German and the English package carry the letter patterns the detector scores with
    Given the German and the English package built from their sources
    Then each has a letters.tsv counted from its dictionary's words
    And a package without letters.tsv is still read, its words scored by dictionary and neighbours alone
