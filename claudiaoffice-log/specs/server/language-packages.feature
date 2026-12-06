# German and English language packages (E17.9, D1846, D1852, D1853, D1855)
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

  @core @must-not-break:E17.9 @unit:packages/claudia-language/tests/test_language_build.py::test_one_command_builds_german_and_english_from_their_pinned_sources
  Scenario: One command builds the German and the English package from their pinned sources
    Given the pinned sources of German and English are in a folder on this computer
    When I run the command that builds the language packages
    Then there is a package for "de" and a package for "en"
    And each holds a spelling dictionary, a thesaurus, word frequencies, word lists and a notice for every source

  @core @unit:packages/claudia-language/tests/test_language_build.py::test_the_german_thesaurus_is_openthesaurus_converted_when_the_package_is_built @unit:packages/claudia-language/tests/test_language_build.py::test_a_conversion_wn_cannot_load_is_not_built
  Scenario: The German thesaurus is OpenThesaurus, converted when the package is built
    Given the German package was built
    Then its thesaurus loads without error as a WordNet thesaurus
    And it gives "Auto" in a sense with "Wagen"

  @extended @unit:packages/claudia-language/tests/test_language_build.py::test_a_source_pinned_when_built_is_fetched_afresh_and_its_pin_written_into_the_package
  Scenario: OpenThesaurus is taken as it is on the day the package is built, and the package says which file it was
    # OpenThesaurus' export changes every night, so it is pinned when the package is built, not in the lock (D1853)
    Given OpenThesaurus has a new export since the last build
    When I run the command that builds the language packages
    Then the German thesaurus is made from the new export
    And the German package names the new export's SHA-256 and says it was pinned when built

  @extended @unit:packages/claudia-language/tests/test_language_build.py::test_a_source_that_differs_from_its_pin_is_not_built_into_a_package
  Scenario: A source whose file differs from the one pinned is not built into a package
    Given the pinned sources are in a folder, and the English word frequencies differ from the pinned file
    When I run the command that builds the language packages
    Then the command fails and names the English word frequencies
    And no English package is written

  @extended @unit:packages/claudia-language/tests/test_language_build.py::test_claudias_additions_are_built_into_the_package
  Scenario: Claudia's additions file adds words the base dictionary lacks
    Given the German additions file has the word "Chatbot", which igerman98 lacks
    When the German package is built
    Then the German dictionary takes "Chatbot" and "Chatbots" as right

  @extended @unit:packages/claudia-language/tests/test_language_build.py::test_the_forbidden_list_takes_a_word_out_of_the_built_dictionary
  Scenario: The forbidden list takes a word out of the dictionary
    Given the base English dictionary has the word "alright" and the English forbidden list names it
    When the English package is built
    Then the English dictionary does not take "alright" as right

  # --- a server with packages ---------------------------------------------------------------------------------------

  @core @unit:packages/claudia-language/tests/test_language_package.py::test_a_server_with_both_packages_answers_spelling_questions
  Scenario: A server with both packages answers spelling questions without the internet
    Given a server with the German and the English package and no network
    Then the German dictionary takes "Adresse" as right and not "Adress"
    And it offers "Adresse" for "Adress"
    And the English dictionary takes "address" as right and not "adress"

  @core @unit:packages/claudia-language/tests/test_language_package.py::test_thesaurus_and_frequencies_answer_offline
  Scenario: A server with both packages answers thesaurus and frequency questions without the internet
    Given a server with the German and the English package and no network
    Then the English thesaurus gives "car" in a sense with "automobile"
    And "Haus" is a more frequent German word than "Hausflur"

  @core @unit:packages/claudia-server/tests/test_server_languages.py::test_the_server_says_at_start_which_languages_it_has
  Scenario: The server says at start which languages it has
    Given a server with the German and the English package
    When it starts
    Then its start-up banner names German and English as languages for the writing tools

  @core @unit:packages/claudia-language/tests/test_language_package.py::test_taking_a_package_away_leaves_out_its_language_and_nothing_else
  Scenario: Taking a package away leaves out its language and nothing else
    Given a server with the German and the English package
    When the English package is removed and the server starts again
    Then the server has German as its only language for the writing tools
    And it answers German spelling questions as before
    And a question about an English word is answered with "no language package for en", not with an error

  @extended @unit:packages/claudia-server/tests/test_server_languages.py::test_a_broken_package_is_left_out_and_named
  Scenario: A broken package is left out and named
    Given a server with the German package and an English package whose dictionary file is missing
    When it starts
    Then its start-up banner says the English package could not be read, and why
    And the server has German as its only language for the writing tools

  @core @unit:packages/claudia-language/tests/test_language_package.py::test_a_server_reads_a_packages_data_the_first_time_it_is_asked
  Scenario: The server reads a package's data the first time it is asked, not at start
    Given a server with the German and the English package
    When it starts
    Then it has not read the German dictionary yet
    When it is asked whether "Adresse" is right
    Then it reads the German dictionary, and answers that it is
    And it does not read the dictionary again for the next question

  @extended @unit:packages/claudia-server/tests/test_server_languages.py::test_the_server_reads_a_dictionary_when_first_asked_and_names_a_damaged_one_then
  Scenario: A damaged dictionary is named the first time it is asked
    Given a server with the German package and an English package whose dictionary file is damaged
    When it starts
    Then it has German and English as languages for the writing tools
    When it is asked whether "colour" is right in British English
    Then the answer is an error that says the English dictionary could not be read
    And German spelling questions are answered as before

  @core @unit:packages/claudia-server/tests/test_server_languages.py::test_an_installation_names_its_packages_in_the_environment @unit:tests/test_windows_packaging.py::test_the_installation_brings_the_german_and_english_language_packages_and_not_their_sources
  Scenario: An installed server has the German and the English package
    Given Claudia installed from its Docker image, its Debian package or its Windows installer
    When its server starts
    Then its start-up banner names German and English as languages for the writing tools, from the installation
    And a folder given with --languages is read instead

  @extended @unit:packages/claudia-language/tests/test_language_package.py::test_a_third_language_is_a_folder_not_code
  Scenario: A third language is a folder, not code
    Given a server with the German and the English package
    When the administrator adds a package for "nl" built the same way
    And the server starts again
    Then the server has German, English and Dutch as languages for the writing tools
    And no file of Claudia's code was changed

  @extended @unit:packages/claudia-language/tests/test_language_package.py::test_the_dictionary_knows_a_regional_english_and_plain_en_is_british
  Scenario: The dictionary knows a regional English
    Given a server with the English package
    Then the "en-GB" dictionary takes "colour" as right
    And the "en-US" dictionary takes "color" as right
    And a text whose language is "en" is checked with the "en-GB" dictionary

  @extended @unit:packages/claudia-language/tests/test_language_package.py::test_words_are_split_by_the_unicode_word_rules
  Scenario: Words are split by the Unicode word rules of their language
    Given a server with the German package
    When the German splitter reads "Die Straßenbahn fährt 1.000 m, schick's per E-Mail."
    Then it gives the words "Die", "Straßenbahn", "fährt", "m", "schick's", "E" and "Mail"
    And it gives "1.000" as a number
    And the words, numbers and everything between them together are the whole text

  # --- data and licences --------------------------------------------------------------------------------------------

  @core @unit:packages/claudia-server/tests/test_server_languages.py::test_the_server_lists_its_languages_and_where_their_data_comes_from @unit:web/tests/language-data.test.ts
  Scenario: Help > About lists every source of the language data with its licence
    Given a server with the German and the English package
    And I have a document open
    When I choose Help > About and open "Data and licences"
    # Wiktionary's word lists come with E17.5, which uses them (the owner, 2026-12-06)
    Then I see igerman98, SCOWL, OpenThesaurus, Open English WordNet and wordfreq, each with its licence
    And each names where it comes from

  @extended @unit:packages/claudia-server/tests/test_server_languages.py::test_the_server_lists_its_languages_and_where_their_data_comes_from @unit:web/tests/language-data.test.ts
  Scenario: Data and licences follows the packages installed
    Given a server with the German package only
    And I have a document open
    When I choose Help > About and open "Data and licences"
    Then I see igerman98 and OpenThesaurus
    And I do not see SCOWL or Open English WordNet

  @extended @unit:web/tests/language-data.test.ts
  Scenario: Data and licences is in German for a German reader
    Given a server with the German and the English package
    And my language is German
    When I choose Hilfe > Info and open "Daten und Lizenzen"
    Then the headings and the words around the sources are in German

  @core @unit:tests/test_language_sources.py @unit:packages/claudia-language/tests/test_language_build.py::test_data_that_forbids_commercial_use_is_refused
  Scenario: No language data that forbids commercial use is shipped
    Given the list of sources of every language package
    Then none of them has a licence that forbids commercial use
    And none of them is DeReWo, SUBTLEX-DE or the Leipzig Wortschatz
