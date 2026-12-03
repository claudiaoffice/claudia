# Changing a chart in computes. Draft of 2026-12-03, waiting for the owner's review (chart-editing.review.md).
@draft
Feature: Changing a chart that exists (E6.33, task #606, slice A)
  As someone whose chart is nearly right, I want to change it in the panel I made it in, so that I need not delete it and
  start again. The screen is `notes/mockups/computes-chart-panel-channels.svg`; the decision is D1876.
  # "Q…" names a question of the review file; the scenario says the proposed default.

  Background:
    Given a new computes document "sales" in which I am Ann, an owner
    And Sheet1 has "Region" and "Amount" in A1 and B1, and East 300, West 120 and North 70 below them
    And a bar chart "Chart 1" of A1:B4 with the title "Sales" floats on Sheet1

  # ================================================================ opening

  @core @firefox
  Rule: "Chart…" in the context menu of a chart opens the panel with what the chart is

    Scenario: On a sheet
      When I choose "Chart…" in the context menu of the chart
      Then the panel "Change chart" is open, with the source Sheet1!A1:B4 and the title "Sales"
      And the preview shows what the chart shows
      And it has "Update" in the place of "Insert", and no "Show as"

    Scenario: On a slide
      Given I moved the chart to a slide
      When I choose "Chart…" in the context menu of the chart
      Then the panel "Change chart" is open, with the source Sheet1!A1:B4 and the title "Sales"

    Scenario: From the keyboard
      When I select the chart and choose "Chart…" using the keyboard alone
      Then the panel is open, and the focus is in it

    @extended
    Scenario: Only a chart has the entry
      When I open the context menu of a picture
      Then it does not offer "Chart…"

    @extended
    Scenario: A viewer cannot change a chart
      Given I am a viewer of "sales"
      Then the context menu of the chart does not offer "Chart…"

    @extended
    Scenario: The name is in the panel too
      # Q1
      When I choose "Chart…" in the context menu of the chart
      Then the name of the chart reads "Chart 1"

  # ================================================================ updating

  @core
  Rule: Nothing changes until Update, and Update is one undo step

    @firefox
    Scenario: The preview changes and the chart does not
      Given the panel is open on the chart
      When I type the title "Sales by region"
      Then the preview has the title "Sales by region"
      And the chart still has the title "Sales", and the history has no new entry

    @firefox @must-not-break:E6.33
    Scenario: Update makes the chart what the preview showed
      Given the panel is open on the chart
      When I type the title "Sales by region", switch the gridlines off and update the chart
      Then the panel is closed
      And the chart shows what the preview showed, at the place and in the size it had
      And the history has one new entry

    Scenario: One undo
      Given I changed the title, the source and the gridlines of the chart in one Update
      When I undo
      Then the chart shows what it showed before

    Scenario: Esc discards what I changed
      Given the panel is open on the chart and I typed the title "Sales by region"
      When I press Esc
      Then the panel is closed and the chart has the title "Sales"

    Scenario: Update without a change is not possible
      # Q2
      Given the panel is open on the chart
      Then "Update" is greyed
      And when I type another title it is not

    Scenario: The name changes in the same step
      # Q1
      Given the panel is open on the chart
      When I type the name "Regions" and the title "Sales by region", update the chart and undo
      Then the chart is called "Chart 1" and has the title "Sales"

    Scenario: Another source
      Given the panel is open on the chart
      When I select A1:B3, choose "Use selection" and update the chart
      Then the chart has the categories East and West

    Scenario: A chart whose cells are gone can be given others
      Given D1:E4 is the table "Costs", and the columns A and B were deleted
      When I choose "Chart…" in the context menu of the chart
      Then the panel says that the cells of the chart were deleted
      And when I choose the source "Costs" I can update the chart

    @extended
    Scenario: A chart on a slide keeps reading its cells
      # a slide has no selection; the cells the chart has stay its source
      Given I moved the chart to a slide and the panel is open on it
      When I type the title "Sales by region" and update the chart
      Then the chart still reads Sheet1!A1:B4

  # ================================================================ one panel

  @extended
  Rule: There is one chart panel

    Scenario: The panel of another chart, when I changed nothing
      # Q3
      Given a chart "Chart 2" of A1:B3 is on Sheet1 and the panel is open on "Chart 1"
      When I choose "Chart…" in the context menu of "Chart 2"
      Then the panel shows "Chart 2"

    Scenario: The panel of another chart, when I changed something
      # Q3
      Given a chart "Chart 2" of A1:B3 is on Sheet1
      And the panel is open on "Chart 1" and I typed the title "Sales by region"
      When I choose "Chart…" in the context menu of "Chart 2"
      Then the panel still shows "Chart 1" with the title "Sales by region"
      And it says that I have to update or cancel it first

    Scenario: Insert ▸ Chart… while I change a chart
      # Q3
      Given the panel is open on the chart and I typed the title "Sales by region"
      When I choose Insert ▸ Chart…
      Then the panel still shows "Chart 1", and says that I have to update or cancel it first

  # ================================================================ with others

  @core @two-users
  Rule: A change by someone else is never overwritten without my choosing it

    Background:
      Given Ben, an editor, has the document open
      And I opened the panel on the chart and typed the title "Mine"

    Scenario: The panel says so
      When Ben gives the chart the title "Theirs"
      Then the panel says that Ben changed this chart, and offers "Load theirs" and "Keep mine"
      And "Update" is greyed until I choose

    Scenario: Load theirs
      Given Ben gave the chart the title "Theirs"
      When I choose "Load theirs"
      Then the title in the panel is "Theirs" and nothing of mine is left
      And I can change it and update the chart

    Scenario: Keep mine
      # Q11
      Given Ben gave the chart the title "Theirs" and no legend
      When I choose "Keep mine" and update the chart
      Then the chart has the title "Mine" and the legend it had when I opened the panel

    Scenario: Undoing after "Keep mine" brings back what Ben made
      Given Ben gave the chart the title "Theirs"
      When I choose "Keep mine", update the chart and undo
      Then the chart has the title "Theirs"

    Scenario: A change that arrives as I press Update
      Given Ben's change of the title to "Theirs" has not reached my window
      When I update the chart
      Then the chart has the title "Theirs"
      And the panel offers "Load theirs" and "Keep mine"

    Scenario: The chart is deleted
      When Ben deletes the chart
      Then the panel says that the chart was deleted, and "Update" is greyed

    @extended
    Scenario: The chart comes back
      # Q4
      Given Ben deleted the chart
      When Ben undoes that
      Then I can update the chart, and the title in the panel is still "Mine"

    @extended
    Scenario: When I changed nothing I am asked nothing
      # Q5
      Given I opened the panel anew and changed nothing
      When Ben gives the chart the title "Theirs"
      Then the title in the panel is "Theirs", and I am not asked to choose

    @extended
    Scenario: A row inserted by Ben is not a change of the chart
      # Q6
      When Ben inserts a row above row 1
      Then the source in the panel reads Sheet1!A2:B5 and the title is still "Mine"
      And I am not asked to choose

    @extended
    Scenario: A cell typed by Ben is not a change of the chart
      When Ben types 150 into B2
      Then the preview shows East 150, and I am not asked to choose

    @extended
    Scenario: Moving the chart is not a change of it
      When Ben moves the chart and makes it wider
      Then I am not asked to choose
      And when I update the chart it stays where Ben put it

    @extended
    Scenario: My own undo while the panel is open
      # Q7
      Given the last step I made in the document was to give the chart the title "Sales"
      When I undo that step while the panel is open
      Then the panel says that this chart was changed, and offers "Load theirs" and "Keep mine"

    @extended
    Scenario: I become a viewer
      When another owner makes me a viewer
      Then "Update" is greyed
