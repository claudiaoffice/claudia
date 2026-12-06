# The outline panel of composes: the sections of a text, folded and moved (E9.12; mock-up
# notes/mockups/composes-outline-panel.svg, agreed by the owner 2026-12-05). Reviewed by the owner 2026-12-05, every
# proposed default accepted; decisions D1980–D1984.
Feature: I see the sections of my text in the outline and move them there
  View ▸ Document Outline opens a floating panel that lists the text's headings, by their levels. Dragging a heading there moves
  its whole section: the heading, its paragraphs and its lower headings. The text changes on the drop, for everybody,
  and one undo puts the section back.

  Background:
    Given a new composes text "study" in which I am Ann, an owner, with the title "Field study" and these sections:
      | heading      | level | paragraphs |
      | Introduction | 1     | 2          |
      | Methods      | 1     | 1          |
      | Sites        | 2     | 3          |
      | Interviews   | 2     | 2          |
      | Results      | 1     | 2          |
      | Discussion   | 1     | 1          |

  @core @firefox
  Scenario: The outline lists the headings by level, without the title
    When I choose View ▸ Document Outline
    Then the outline panel shows "Introduction", "Methods", "Sites", "Interviews", "Results" and "Discussion" in this order
    And "Sites" and "Interviews" are indented under "Methods"
    And the outline does not show "Field study"

  # Changed with the owner 2026-12-05: a click left the keyboard in the text, so Alt+Shift+arrows did nothing after it.
  @core
  Scenario: Choosing a heading in the outline shows it in the text and keeps the outline at hand
    Given the outline panel is open
    When I choose "Results" in the outline
    Then the text shows "Results" with the caret at its start, and "Results" is still chosen in the outline
    When I press Alt+Shift+Right
    Then "Results" is a heading of level 2 with the style Heading 2
    When I press Enter
    Then I am typing at the start of "Results"

  @core @firefox @must-not-break:E9.12
  Scenario: Dragging a heading moves its whole section, and one undo puts it back
    # The key risk of E9.12: a move that loses, doubles or splits the text of a section.
    Given the outline panel is open
    When I drag "Methods" in the outline below "Results"
    Then the text reads "Introduction", "Results", "Methods", "Sites", "Interviews", "Discussion", each heading with its own paragraphs
    And the outline shows the same order
    When I undo once
    Then the text reads "Introduction", "Methods", "Sites", "Interviews", "Results", "Discussion" again

  @core @two-users
  Scenario: A colleague sees the moved section at once
    Given Ben, an editor, has "study" open
    And the outline panel is open
    When I drag "Results" in the outline above "Methods"
    Then Ben's text reads "Introduction", "Results", "Methods", "Sites", "Interviews", "Discussion"

  @extended @two-users
  Scenario: A colleague typing inside the section keeps typing in it while it moves
    Given Ben, an editor, has "study" open and is typing in the first paragraph under "Sites"
    And the outline panel is open
    When I drag "Methods" in the outline below "Discussion"
    And Ben types " and gardens"
    Then " and gardens" stands in the first paragraph under "Sites", now at the end of the text, for both of us

  @extended @two-users
  Scenario: A drop right where a colleague is writing is refused, and nothing moves
    Given Ben, an editor, has "study" open and is typing at the start of "Discussion"
    And the outline panel is open
    When I drag "Methods" in the outline above "Discussion"
    Then I am told "Ben is writing right here. Drop elsewhere, or wait a moment."
    And the text and the outline keep their order

  @extended
  Scenario: A section can only be dropped where it keeps its level
    Given the outline panel is open
    When I drag "Results" in the outline between "Sites" and "Interviews"
    Then the drop is not offered there
    And "Results" stays a heading of level 1

  @extended
  Scenario: Folding in the outline folds only the outline
    Given the outline panel is open
    When I fold "Methods" in the outline
    Then the outline hides "Sites" and "Interviews" and says that "Methods" has 2 headings inside
    And the text still shows "Sites" and "Interviews"

  @extended
  Scenario: Moving a section with the keyboard
    Given the outline panel is open and "Methods" is chosen in it
    When I press Alt+Shift+Down
    Then the text reads "Introduction", "Results", "Methods", "Sites", "Interviews", "Discussion"
    And "Methods" is still chosen in the outline

  @extended
  Scenario: The outline marks the section I am writing in
    Given the outline panel is open
    When I put the caret in the second paragraph under "Interviews"
    Then the outline marks "Interviews"

  @extended @two-users
  Scenario: A heading a colleague adds shows in my outline
    Given Ben, an editor, has "study" open
    And the outline panel is open
    When Ben gives the paragraph under "Discussion" the style Heading 2
    Then my outline shows that paragraph indented under "Discussion"

  @extended
  Scenario: Filtering the headings
    Given the outline panel is open
    When I type "view" in the outline's filter
    Then the outline shows "Interviews" under "Methods" and no other heading under it
    And the text still shows every section

  @extended
  Scenario: The outline stays where I left it
    Given the outline panel is open
    When I move the outline panel by its title bar to the lower left
    And I reload the page and open the outline again
    Then the outline panel stands at the lower left

  @extended
  Scenario: Promoting a heading from the outline
    Given the outline panel is open and "Sites" is chosen in it
    When I press Alt+Shift+Left
    Then "Sites" is a heading of level 1 with the style Heading 1
    And "Interviews" is now inside "Sites"

  @extended
  Scenario: The Heading menu moves a section and changes a heading's level, in the text and in the outline
    Given the outline panel is open
    When I open the menu of "Methods" in the outline and choose Move Section Down
    Then the text reads "Introduction", "Results", "Methods", "Sites", "Interviews", "Discussion"
    When I open the menu of the heading "Sites" in the text
    Then Promote and Demote can be chosen, and Promote is not offered for "Introduction"
