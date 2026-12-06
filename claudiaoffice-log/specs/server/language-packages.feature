# German and English language packages (E17.9, D1846, D1852, D1853)
# Architecture: notes/e17-9-architecture.md. Approved by the owner on 2026-12-06; the review's answers are D1852.
#
# A language package is a folder on the server that holds everything the glasses need for one language. Nothing in
# Claudia's code is specific to a language: code reaches a package only through its dictionary, thesaurus, splitter,
# frequencies and word lists. No person sees a package directly before the glasses (E17.3 and later) use it, so most
# scenarios here are checked through the server, without a browser; Help > About is the one place a person sees them.
# No scenario makes a call to the internet: the build reads its sources from a folder of pinned copies made for the
# tests, and the server under test has no network.
# Words in the glossary: Glasses, Language.
Feature: A server has German and English language packages, built from open sources and used offline

  As the administrator of a server, I want German and English language packages I can install, and a clear way to add
  another language later, so that the glasses work offline and nothing in Claudia is tied to one language.

  # --- building the packages ----------------------------------------------------------------------------------------

  @core @must-not-break:E17.9
  Scenario: One command builds the German and the English package from their pinned sources
    Given the pinned sources of German and English are in a folder on this computer
    When I run the command that builds the language packages
    Then there is a package for "de" and a package for "en"
    And each holds a spelling dictionary, a thesaurus, word frequencies, word lists and a notice for every source

  @core
  Scenario: The German thesaurus is OpenThesaurus, converted when the package is built
    Given the German package was built
    Then its thesaurus loads without error as a WordNet thesaurus
    And it gives "Auto" in a sense with "Wagen"

  @extended
  Scenario: OpenThesaurus is taken as it is on the day the package is built, and the package says which file it was
    # OpenThesaurus' export changes every night, so it is pinned when the package is built, not in the lock (D1853)
    Given OpenThesaurus has a new export since the last build
    When I run the command that builds the language packages
    Then the German thesaurus is made from the new export
    And the German package names the new export's SHA-256 and says it was pinned when built

  @extended
  Scenario: A source whose file differs from the one pinned is not built into a package
    Given the pinned sources are in a folder, and the English word frequencies differ from the pinned file
    When I run the command that builds the language packages
    Then the command fails and names the English word frequencies
    And no English package is written

  @extended
  Scenario: Claudia's additions file adds words the base dictionary lacks
    Given the German additions file has the word "Chatbot", which igerman98 lacks
    When the German package is built
    Then the German dictionary takes "Chatbot" and "Chatbots" as right

  @extended
  Scenario: The forbidden list takes a word out of the dictionary
    Given the base English dictionary has the word "alright" and the English forbidden list names it
    When the English package is built
    Then the English dictionary does not take "alright" as right

  # --- a server with packages ---------------------------------------------------------------------------------------

  @core
  Scenario: A server with both packages answers spelling questions without the internet
    Given a server with the German and the English package and no network
    Then the German dictionary takes "Adresse" as right and not "Adress"
    And it offers "Adresse" for "Adress"
    And the English dictionary takes "address" as right and not "adress"

  @core
  Scenario: A server with both packages answers thesaurus and frequency questions without the internet
    Given a server with the German and the English package and no network
    Then the English thesaurus gives "car" in a sense with "automobile"
    And "Haus" is a more frequent German word than "Hausflur"

  @core
  Scenario: The server says at start which languages it has
    Given a server with the German and the English package
    When it starts
    Then its start-up banner names German and English as languages for the writing tools

  @core
  Scenario: Taking a package away leaves out its language and nothing else
    Given a server with the German and the English package
    When the English package is removed and the server starts again
    Then the server has German as its only language for the writing tools
    And it answers German spelling questions as before
    And a question about an English word is answered with "no language package for en", not with an error

  @extended
  Scenario: A broken package is left out and named
    Given a server with the German package and an English package whose dictionary file is damaged
    When it starts
    Then its start-up banner says the English package could not be read, and why
    And the server has German as its only language for the writing tools

  @extended
  Scenario: A third language is a folder, not code
    Given a server with the German and the English package
    When the administrator adds a package for "nl" built the same way
    And the server starts again
    Then the server has German, English and Dutch as languages for the writing tools
    And no file of Claudia's code was changed

  @extended
  Scenario: The dictionary knows a regional English
    Given a server with the English package
    Then the "en-GB" dictionary takes "colour" as right
    And the "en-US" dictionary takes "color" as right
    And a text whose language is "en" is checked with the "en-GB" dictionary

  @extended
  Scenario: Words are split by the Unicode word rules of their language
    Given a server with the German package
    When the German splitter reads "Die Straßenbahn fährt 1.000 m, schick's per E-Mail."
    Then it gives the words "Die", "Straßenbahn", "fährt", "m", "schick's", "E" and "Mail"
    And it gives "1.000" as a number
    And the words, numbers and everything between them together are the whole text

  # --- data and licences --------------------------------------------------------------------------------------------

  @core
  Scenario: Help > About lists every source of the language data with its licence
    Given a server with the German and the English package
    And I have a document open
    When I choose Help > About and open "Data and licences"
    Then I see igerman98, SCOWL, OpenThesaurus, Open English WordNet, wordfreq and Wiktionary, each with its licence
    And each names where it comes from

  @extended
  Scenario: Data and licences follows the packages installed
    Given a server with the German package only
    And I have a document open
    When I choose Help > About and open "Data and licences"
    Then I see igerman98 and OpenThesaurus
    And I do not see SCOWL or Open English WordNet

  @extended
  Scenario: Data and licences is in German for a German reader
    Given a server with the German and the English package
    And my language is German
    When I choose Hilfe > Info and open "Daten und Lizenzen"
    Then the headings and the words around the sources are in German

  @core
  Scenario: No language data that forbids commercial use is shipped
    Given the list of sources of every language package
    Then none of them has a licence that forbids commercial use
    And none of them is DeReWo, SUBTLEX-DE or the Leipzig Wortschatz
