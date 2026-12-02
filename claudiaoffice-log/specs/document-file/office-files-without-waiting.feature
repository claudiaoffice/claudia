# Files of other programs are made and read without stopping anybody, and say the same about what they do not hold
# (E3.17; CODE-107, CODE-109, CODE-149, CODE-150, PERF-15, PERF-16; the progress bar is UX-113, not this story).
# Approved by the owner on 2026-12-01; @draft comes off in the commit that binds the file to its step code.
@draft
Feature: Exporting to and importing from other office formats does not stop anybody else, and every export says what it does not hold

  # -- nobody waits for somebody else's file ---------------------------------------------------------------------------

  @core @two-users @app:composes @must-not-break:E3.17
  Scenario: Ben keeps typing while Ann exports a long text to Word
    Given a composes document "report" of 5,000 paragraphs in which Ann and Ben are editors
    And Ann and Ben both have it open
    When Ann exports it as "Word document (.docx)"
    And Ben types "still here" while Ann's file is being made
    Then Ben's words appear in his text at once
    And Ann sees Ben's words in her text before her file is saved
    And Ann's file ending in ".docx" is saved

  @extended @two-users @app:computes
  Scenario: Ben keeps working while Ann exports a large kept Excel workbook
    Given I opened an Excel file "model.xlsx" of 10,000 formulas in computes and kept the file
    And Ben has the workbook open too
    When I export it as "Excel workbook (.xlsx)"
    And Ben types 42 in a cell while my file is being made
    Then Ben's cell shows 42 at once
    And my file ending in ".xlsx" is saved

  @extended @two-users @app:computes
  Scenario: Ben keeps working while Ann imports a large workbook
    Given Ben has a computes document open
    When Ann gives a large Excel file to the Open page
    And Ben types 42 in a cell while Ann's file is being read
    Then Ben's cell shows 42 at once

  @extended @unit:packages/claudia-server/tests/test_server_export_offload.py
  Scenario Outline: Another person's request is answered within 50 ms while a large file is made
    Given a server with the worker pool
    And <document>
    When an export to <format> is asked for
    Then another document's ping is answered within 50 ms while the file is made

    Examples:
      | document                                     | format |
      | a text of 5,000 paragraphs                   | docx   |
      | a kept Excel workbook of 10,000 formulas      | xlsx   |
      | a kept OpenDocument workbook of 10,000 formulas | ods  |

  # -- what the file holds -------------------------------------------------------------------------------------------

  @core @app:composes
  Scenario: The words I typed just before I exported are in the file
    Given a new composes document "plan" in which I am Ann, an owner
    When I type "last words" and at once choose File ▸ Manage ▸ Export… and the format "Word document (.docx)"
    And I press Export
    Then the saved file ending in ".docx" holds "last words"

  @extended @unit:packages/claudia-server/tests/test_server_export_offload.py
  Scenario: A change made while the file is being made is not in it, and the answer says which state it shows
    Given a composes document with the paragraph "before"
    When an export to docx is asked for
    And "after" is typed while the file is made
    Then the file holds "before" and not "after"
    And the answer names the revision the file was made of

  @extended @io:packages/claudia-server/tests/test_office_formats.py
  Scenario Outline: A kept file and a file written anew are dated and authored alike
    Given a document imported from a <format> file and kept, changed since by Ann
    When Ann exports it as <format>, once changed in place and once written anew
    Then both files say the same creator, last changer and dates
    And a viewer's file of either kind says no creator, changer or date from the history

    Examples:
      | format |
      | docx   |
      | odt    |
      | xlsx   |
      | ods    |
      | pptx   |
      | odp    |

  # -- every export says what the file does not hold -----------------------------------------------------------------

  @core @app:computes
  Scenario: A kept Excel file says when a formula was written as its value
    Given I opened an Excel file "budget.xlsx" in computes and kept the file
    And I typed a formula in a cell that Excel has no formula for
    When I export it as "Excel workbook (.xlsx)"
    Then the dialog says "The file does not hold:" with the line "Formulas written as their values"
    And under it "The format has no formula for them, so the file holds what they show now."

  @extended @app:composes
  Scenario: A kept OpenDocument text says what went with a paragraph I deleted
    Given I opened an OpenDocument text "notes.odt" in composes and kept the file
    And I deleted a paragraph that had a footnote in the file
    When I export it as "OpenDocument text (.odt)"
    Then the dialog says the line "Went with what you deleted: footnotes"

  @extended @io:packages/claudia-server/tests/test_office_formats.py
  Scenario Outline: A file changed in place and a file written anew say the same about the document as a whole
    Given a document with <thing>, imported from a <format> file and kept
    When it is exported as <format>, once changed in place and once written anew
    Then both answers name the loss "<loss>"

    Examples:
      | format | thing                              | loss                 |
      | docx   | words typed by two people           | authorship           |
      | odt    | words typed by two people           | authorship           |
      | xlsx   | a slide whose text box two people typed in | authorship    |
      | ods    | a slide whose text box two people typed in | authorship    |
      | pptx   | a slide with an agenda              | agenda               |
      | odp    | a slide with an agenda              | agenda               |

  @extended @io:packages/claudia-server/tests/test_office_formats.py
  Scenario: A cell nobody changed keeps the original's own formula and is not counted as lost
    Given a workbook imported from an Excel file and kept, with a formula Excel has and claudia shows differently
    And nobody changed that cell
    When it is exported as xlsx
    Then the cell has the original's formula
    And no "formula" loss is named for it

  # -- making the file takes as long as it takes ---------------------------------------------------------------------

  @core @app:composes
  Scenario: The Export dialog says the file will be saved even if I close it
    Given a composes document "report" of 5,000 paragraphs in which I am Ann, an owner
    When I export it as "Word document (.docx)"
    Then while the file is being made the dialog says "The file is being made. It will be saved when it is ready, even if you close this window."

  @extended @app:composes
  Scenario: Closing the dialog does not stop the export, and the export is recorded
    Given a composes document "report" of 5,000 paragraphs in which I am Ann, an owner
    When I export it as "Word document (.docx)"
    And I close the dialog while the file is being made
    Then a file ending in ".docx" is saved
    And the History & Chat panel has a muted line about the export

  @extended @app:composes
  Scenario: A second export of the same document waits for the first
    Given a composes document "report" of 5,000 paragraphs in which I am Ann, an owner
    When I export it as "Word document (.docx)"
    And I close the dialog and export it again as "OpenDocument text (.odt)" while the first file is being made
    Then I am told "Your export is still being made."
    And the first file ending in ".docx" is saved

  @extended @unit:packages/claudia-server/tests/test_server_export_offload.py
  Scenario: An export whose window is gone is not recorded
    Given an export to docx was asked for
    When the window closes before the file is made
    Then nothing is sent and the exit record has no entry for it
    And the person may export again at once

  @extended @unit:packages/claudia-server/tests/test_server_export_offload.py
  Scenario: A full server says so instead of making the file on its own time
    Given every worker of the server is busy
    When an export to docx is asked for
    Then it is refused with "The server is busy, try again in a moment."
    And nothing is made on the server's event loop

  @extended @unit:packages/claudia-server/tests/test_server_export_offload.py
  Scenario: A worker that dies takes only its own export with it
    Given an export to docx is being made
    When its worker process dies
    Then the person is told the file could not be made
    And the next export is made by a new worker
