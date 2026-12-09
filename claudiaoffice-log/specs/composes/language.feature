# Language of a paragraph and of a few words (E17.7, D915, D1843, D1844, D1858)
# Architecture: notes/e17-7-architecture.md. The owner's answers before the specs are D1858.
#
# A language is stated apart from style, for the document, a paragraph or a few words; the most specific wins.
# "No language" means never checked; it is not "no language stated". The language the detector finds is used by the
# glasses only and is never stored; a stated language is the writer's own, an ordinary step in the history.
# Words in the glossary: Language, Gloss, Alternative.
Feature: A writer says which language a paragraph or a few words are in

  As a writer quoting another language, I want to say which language a paragraph or a few words are in, or that they
  are never to be checked, so that hyphenation, exports and the glasses all treat them right.

  # --- stating a language --------------------------------------------------------------------------------------------

  @core @unit:packages/claudia-composes/tests/test_stated_languages.py @unit:web/tests/text-session-languages.test.ts @unit:web/tests/language-menu.test.ts
  Scenario: A writer states the language of a paragraph
    Given Ann edits a German text with a paragraph in English
    When she chooses English in Format ▸ Language ▸ This Paragraph… with the caret in it
    Then the paragraph is stated English and the rest of the text stays German
    And English is marked as chosen when she opens This Paragraph… there again

  @core @unit:packages/claudia-composes/tests/test_stated_languages.py @unit:web/tests/text-session-languages.test.ts
  Scenario: A writer states the language of a few words
    Given Ann edits a German text with the sentence "Sie sagte nur: take care"
    When she selects "take care" and chooses English in Format ▸ Language ▸ These Words…
    Then "take care" is stated English and the rest of the sentence stays German

  @extended @unit:tests/test_menu_workbook.py @unit:web/tests/language-menu.test.ts
  Scenario: The context menu states the language of the words selected
    Given Ann has selected "take care" in a German text
    When she opens the context menu
    Then it has "Language of These Words…", which lists English, German and No Language

  @core @unit:packages/claudia-composes/tests/test_stated_languages.py
  Scenario: Stating a language is one step in the history, and undo takes it back
    Given Ann stated a paragraph of her German text English
    When she undoes
    Then the paragraph is German again, as the text is
    And the history has one step for it

  @extended @unit:web/tests/language-menu.test.ts
  Scenario: The menus list the languages the server has a package for, and No Language
    Given a server with the German and the English language package
    Then Format ▸ Language ▸ This Paragraph… lists English, German and No Language
    And Format ▸ Language ▸ Document… offers every language the print preview offers

  @extended @unit:packages/claudia-composes/tests/test_stated_languages.py
  Scenario: Words typed inside stated words are in their language
    Given "take care" in Ann's German text is stated English
    When she types "good " before "care"
    Then "take good care" is stated English

  @extended @unit:packages/claudia-composes/tests/test_stated_languages.py
  Scenario: A new paragraph starts in the language of the one it was split from
    Given a paragraph of Ann's German text is stated English
    When she presses Enter at its end and types a sentence
    Then the new paragraph is stated English too

  @extended @unit:packages/claudia-composes/tests/test_stated_languages.py
  Scenario: Joining two paragraphs keeps the language of each one's words
    Given Ann's German text has an English paragraph followed by a German one
    When she joins them
    Then the joined paragraph is stated English and the words that were German are stated German

  @extended @unit:packages/claudia-server/tests/test_server_stated_languages.py @unit:web/tests/text-session-languages.test.ts
  Scenario: A viewer cannot state a language
    Given Vera may only view a document
    Then Format ▸ Language's entries are greyed out for her and say why

  # --- what follows it -----------------------------------------------------------------------------------------------

  @core @unit:layout/tests/composes-languages.test.ts
  Scenario: A paragraph is hyphenated by its own language
    Given a German text whose narrow column has an English paragraph with the word "unbelievable"
    Then the print preview breaks "unbelievable" where English patterns allow it, not where German ones would

  @extended @unit:layout/tests/composes-languages.test.ts @unit:layout/tests/paragraph.test.ts
  Scenario: Words stated in another language than their paragraph's are not hyphenated
    Given a German paragraph in a narrow column with a long English word stated English
    Then the print preview does not break that word

  @extended @unit:layout/tests/composes-languages.test.ts
  Scenario: The PDF says the document's language
    Given a German text with an English paragraph
    Then its PDF says it is in German

  @core @unit:packages/claudia-server/tests/test_server_glasses_languages.py
  Scenario: Words of no language are never glossed
    Given Ann wears spelling glasses in a German text
    When she types "Adress", selects it and chooses Format ▸ Language ▸ No Language
    Then "Adress" has no gloss

  @extended @unit:packages/claudia-server/tests/test_server_glasses_languages.py
  Scenario: The spelling glasses read a stated paragraph in its language
    Given Ann wears spelling glasses in a German text with a paragraph stated English
    When she types "my adress" into that paragraph
    Then "adress" is glossed as not an English word, with the alternative "address"

  # --- the paragraph gloss -------------------------------------------------------------------------------------------

  @core @unit:packages/claudia-server/tests/test_server_glasses_languages.py @unit:web/tests/glasses.test.ts
  Scenario: A paragraph that seems to be in another language gets one gloss that sets its language
    Given Ann wears spelling glasses in a German text
    When she pastes the paragraph "Thank you for the lovely afternoon, we will come again soon"
    Then the paragraph gets one gloss "This paragraph seems to be English" with "Set its language to English"
    And none of its words is glossed as German

  @core @unit:packages/claudia-server/tests/test_server_glasses_languages.py @unit:web/tests/text-session-languages.test.ts
  Scenario: Taking the paragraph gloss states the paragraph's language in one step
    Given a paragraph of Ann's German text has the gloss "This paragraph seems to be English"
    When she chooses "Set its language to English"
    Then the paragraph is stated English and the gloss is gone
    And one undo takes it back

  @extended @unit:packages/claudia-server/tests/test_server_glasses_languages.py
  Scenario: A paragraph with only a few words of another language gets no paragraph gloss
    Given Ann wears spelling glasses in a German text
    When she types „Na dann“, meinte Klaus, „bye und take care.“
    Then the paragraph has no paragraph gloss

  @extended @unit:packages/claudia-server/tests/test_server_glasses_languages.py
  Scenario: A paragraph gloss can be dismissed like any other
    Given a paragraph of Ann's German text has the gloss "This paragraph seems to be English"
    When she chooses "Dismiss here" on it
    Then the paragraph has no paragraph gloss and is still stated German

  # --- files (D1844) -------------------------------------------------------------------------------------------------

  @core @io:packages/claudia-composes-io/tests/test_docx_languages.py @io:packages/claudia-composes-io/tests/test_odt_languages.py
  Scenario: Stated languages are written to docx and odt
    Given a German text with an English paragraph and the words "take care" stated English
    When it is exported to docx and to odt
    Then both files say the paragraph and the words are English and the rest German

  @extended @io:packages/claudia-composes-io/tests/test_docx_languages.py @io:packages/claudia-composes-io/tests/test_odt_languages.py
  Scenario: Words of no language are written as not to be checked
    Given a German text with the words "Claudia Office" stated as no language
    When it is exported to docx and to odt
    Then the docx marks them not to be checked and the odt says they are in no language

  @extended @io:packages/claudia-composes-io/tests/test_docx_languages.py
  Scenario: Word's slot for the language is chosen by the text's script
    Given a German text with a paragraph in Japanese stated Japanese
    When it is exported to docx
    Then the docx states Japanese as the East Asian language of that paragraph's words

  @core @io:packages/claudia-composes-io/tests/test_docx_languages.py @io:packages/claudia-composes-io/tests/test_odt_languages.py
  Scenario: A style's language from a docx is stated on its paragraphs, and the report says so
    Given a docx whose "Quote" style is English
    When it is imported
    Then its quote paragraphs are stated English
    And the import report says the style's language was stated on its paragraphs

  @extended @io:packages/claudia-composes-io/tests/test_docx_languages.py @io:packages/claudia-composes-io/tests/test_odt_languages.py
  Scenario: Languages of runs and paragraphs in a docx or odt are read as stated languages
    Given a German docx and odt with an English paragraph, two English words and a run not to be checked
    When each is imported
    Then the paragraph is stated English, the two words English and the run as no language

  @extended @io:packages/claudia-composes-io/tests/test_docx_languages.py @io:packages/claudia-composes-io/tests/test_odt_languages.py
  Scenario: A round trip through docx and odt keeps every stated language
    Given a German text with a paragraph, a few words and a name stated in other languages or none
    When it is exported to docx and odt and each is imported again
    Then every stated language is as it was
