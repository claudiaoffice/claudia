# Charts in computes. Approved by the owner 2026-12-02.
Feature: Charts in computes (E6.33, task #605)
  As someone with numbers in a workbook, I want to see my chart while I describe it, so that I need not insert it to
  find out whether it shows what I mean. The screen is `notes/mockups/computes-chart-panel.svg`; the decisions are D1860
  to D1866. What a chart does as a slide is in `slides.feature`, whose "dialog" is the panel here.

  Background:
    Given a new computes document "sales" in which I am Ann, an owner
    And Sheet1 has "Region" and "Amount" in A1 and B1, and East 300, West 120 and North 70 below them

  # ================================================================ the panel

  @core @firefox
  Rule: Insert ▸ Chart… opens a panel beside the sheet

    Scenario: I see the chart before I insert it
      When I select A1:B4 and choose Insert ▸ Chart…
      Then the chart panel is open and the sheet can still be edited
      And the preview shows bars for East 300, West 120 and North 70
      And the history has no entry for a chart

    @must-not-break:E6.33
    Scenario: The inserted chart is the one I saw
      When I select A1:B4 and choose Insert ▸ Chart…
      And I type the title "Sales by region"
      And I insert the chart
      Then the panel is closed
      And the chart shows what the preview showed

    Scenario: The preview follows the cells
      When I select A1:B4 and choose Insert ▸ Chart…
      And I change B2 to 150
      Then the bar of East in the preview is 150 high

    Scenario: Esc discards the draft
      When I select A1:B4, choose Insert ▸ Chart… and type the title "Sales by region"
      And I press Esc
      Then the panel is closed and the workbook has no chart
      And when I choose Insert ▸ Chart… again the title is empty

    Scenario: The whole panel works from the keyboard
      When I select A1:B4 and insert a chart using the keyboard alone
      Then the workbook has a chart

  @extended
  Rule: The source stays until I change it

    Scenario: Selecting other cells does not change the source
      Given the panel is open on A1:B4
      When I select A1:B2
      Then the preview still shows three bars

    Scenario: "Use selection" does
      Given the panel is open on A1:B4
      When I select A1:B2 and choose "Use selection"
      Then the preview shows one bar

    Scenario: A chart of a table follows the table
      Given A1:B4 is the table "Sales", which grows
      And the panel is open on "Sales"
      When I type South and 90 in the row below the table
      Then the preview shows a bar for South

    @two-users
    Scenario: The source goes while the panel is open
      Given A1:B4 is the table "Sales" and the panel is open on it
      When Ben deletes the name "Sales"
      Then the panel says that "Sales" is gone
      And I cannot insert the chart

    Scenario: With nothing to draw, the preview shows sample data
      Given a slide is shown and the workbook has no table and no query result
      When I choose Insert ▸ Chart…
      Then the preview shows a bar chart marked "Sample data"
      And I cannot insert the chart

  @extended
  Rule: The panel offers what the chart kind has

    Scenario: Bar
      Given the panel is open on A1:B4
      Then the kinds show "Bar" under "Compare categories", and no kind that is not built yet
      And the channels Category and Value are "Automatic"
      And the options include Gridlines

  @extended
  Rule: The panel lives beside other panels

    Scenario: Search & Replace closes a panel I did not change
      Given the panel is open on A1:B4
      When I open Search & Replace
      Then the chart panel is closed

    Scenario: It leaves one that I changed open
      Given the panel is open on A1:B4 and I typed the title "Sales by region"
      When I open Search & Replace
      Then both panels are open and the title is still "Sales by region"

    Scenario: In a narrow window it is a sheet at the bottom
      Given a window as narrow as a phone
      When I choose Insert ▸ Chart…
      Then the panel is at the bottom of the window and can be scrolled

    Scenario: A viewer cannot insert a chart
      Given I am a viewer of "sales"
      Then Insert ▸ Chart… is not offered

  # ================================================================ colours

  @extended
  Rule: No two series of a chart look alike

    @io:packages/claudia-computes-io/tests/test_chart_colours_in_files.py
    Scenario Outline: Many series
      Given a table of <series> series over three regions
      When I insert a bar chart of it
      Then no two series have the same colour and pattern
      And exported to <format> and opened again, no two series have the same colour and pattern

      Examples:
        | series | format |
        | 4      | xlsx   |
        | 5      | xlsx   |
        | 9      | xlsx   |
        | 5      | ods    |
        | 9      | ods    |

  # ================================================================ nothing else changes

  @extended
  Rule: A bar chart is what it was

    @io:packages/claudia-computes-io/tests/test_bar_recordings.py
    Scenario Outline: Files
      Given a bar chart "Sales" of A1:B4 with a title, axis titles and gridlines
      When I export the workbook to <format> and import it again
      Then the chart "Sales" reads the same cells and has the same titles and gridlines

      Examples:
        | format |
        | xlsx   |
        | ods    |

    Scenario: Cells that are not numbers do not break a chart
      Given B3 holds a text and B4 an error
      When I insert a bar chart of A1:B4
      Then the chart is drawn, and the bars of West and North are 0 high
