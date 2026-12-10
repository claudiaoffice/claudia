# The order of the slides, and taking a slide away (E10.1; decisions D2221, D2222, and D1536 for removing).
# Written 2026-12-10, with the entries and keys agreed with the owner. The steps: tests/e2e/specs/test_slide_order.py.
Feature: I put a slide at another place in the presentation, or take it away
  The slides are tabs in a row under the stage. I drag a tab to another place, or move the slide I am on one place
  left or right, or to the start or the end, from the Edit menu or its keys. Delete Slide takes the slide away with
  everything on it. Each is one step: one undo brings it back, everybody sees it at once, and it survives a reload.

  Background:
    Given a new creates presentation "pitch" in which I am Ann, an owner
    And it has the slides "Opening", "Problem", "Plan" and "Ask", in that order

  # ---------------------------------------------------------------- moving

  @core @must-not-break:E10.1
  Scenario: Move Slide Right puts the slide one place on, for good, and undo takes it back
    Given I am on "Problem"
    When I choose Edit ▸ Move Slide Right
    Then the slides are "Opening", "Plan", "Problem", "Ask"
    And I am still on "Problem"
    And the history has one entry, "Moved a slide"
    When I reload the page
    Then the slides are "Opening", "Plan", "Problem", "Ask"
    When I undo
    Then the slides are "Opening", "Problem", "Plan", "Ask"

  @core
  Scenario: I drag a slide tab to another place
    When I drag the tab of "Ask" and drop it between "Opening" and "Problem"
    Then the slides are "Opening", "Ask", "Problem", "Plan"

  @extended
  Scenario Outline: The keys move the slide I am on
    Given I am on "Problem"
    When I press <keys>
    Then the slides are <order>

    Examples:
      | keys                 | order                                  |
      | Ctrl+Alt+Shift+Left  | "Problem", "Opening", "Plan", "Ask"    |
      | Ctrl+Alt+Shift+Right | "Opening", "Plan", "Problem", "Ask"    |
      | Ctrl+Alt+Shift+Home  | "Problem", "Opening", "Plan", "Ask"    |
      | Ctrl+Alt+Shift+End   | "Opening", "Plan", "Ask", "Problem"    |

  @extended
  Scenario Outline: A move that would change nothing is not shown
    Given I am on "<slide>"
    When I open the Edit menu
    Then "<shown>" is there, and "<not shown>" is not

    Examples:
      | slide   | shown            | not shown           |
      | Opening | Move Slide Right | Move Slide Left     |
      | Opening | Move Slide to End | Move Slide to Start |
      | Ask     | Move Slide Left  | Move Slide Right    |
      | Ask     | Move Slide to Start | Move Slide to End |

  @core @two-users
  Scenario: A colleague sees the new order at once
    Given Ben, an editor, has "pitch" open
    When I move "Ask" to the start
    Then Ben sees the slides "Ask", "Opening", "Problem", "Plan"

  @extended @unit:packages/claudia-server/tests/test_server_structure_methods.py
  Scenario: Numbered slide titles and an agenda follow a move
    Given the slide titles are numbered and "Opening" has an agenda
    When I move "Plan" to the start
    Then the title of "Plan" is numbered 1 and the agenda lists "Plan" first

  @extended
  Scenario: A viewer cannot move a slide
    Given Cleo, a viewer, has "pitch" open
    Then Cleo's Edit menu has no Move Slide entries
    And Cleo cannot drag a slide tab

  # ---------------------------------------------------------------- taking away

  @core @must-not-break:E10.1
  Scenario: Delete Slide takes a slide away with what is on it, and undo brings it all back
    Given "Problem" has a text box "Costs are too high" and speaker notes
    And I am on "Problem"
    When I choose Edit ▸ Delete Slide
    Then the slides are "Opening", "Plan", "Ask"
    And I am on "Plan"
    When I undo
    Then the slides are "Opening", "Problem", "Plan", "Ask"
    And "Problem" has its text box "Costs are too high" and its speaker notes

  @extended
  Scenario: The last slide stays
    Given a presentation with one slide
    Then its Edit menu has no Delete Slide
