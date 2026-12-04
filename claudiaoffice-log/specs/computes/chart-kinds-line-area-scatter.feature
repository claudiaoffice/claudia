# Line, area and scatter charts in computes. Draft of 2026-12-04, waiting for the owner's review.
@draft
Feature: Line, area and scatter charts (E6.33, task #606, slice B)
  As someone with numbers over time, or with two measures of the same things, I want a line, an area or a scatter chart
  as easily as a bar chart, so that a chart shows a change or a relation and not only a comparison. The screen is
  `notes/mockups/computes-line-area-scatter.svg`; the questions are in `chart-kinds-line-area-scatter.review.md`, the
  decision D1880 (draft). Channels, Split by and dates as such are in `chart-channels.feature`; the colours of series in
  D1878.

  Background:
    Given a new computes document "sales" in which I am Ann, an owner
    And Sheet1 has "Region", "Manager", "Amount" and "Costs" in A1 to D1
    And below them East, Kim, 300, 200; West, Lee, 120, 90; and North, Kim, 70, 60
    And A1:D4 is the table "Sales"
    And F1:H5 is the table "Monthly" with Month, East and West
    And below them Jan 300 100; Feb 120 200; Mar, nothing, 180; and Apr 90 150

  # ================================================================ the catalogue

  @core @firefox
  Rule: The panel offers line, area and scatter beside bar

    Scenario: The kinds by what they are for
      When I open the chart panel on "Monthly"
      Then the kinds show "Bar" under "Compare categories"
      And "Line" and "Area" under "Show change over time"
      And "Scatter" under "Show how two measures relate"

    Scenario: Another kind keeps the channels it also has
      Given the chart panel is open on "Monthly" with only West for Value
      When I choose "Line"
      Then the preview has one line, West, over Jan, Feb, Mar and Apr

    @extended
    Scenario Outline: The options of each kind
      When I open the chart panel on "Monthly" and choose <kind>
      Then the options are <options>

      Examples:
        | kind      | options                                                        |
        | "Line"    | Gridlines (on), Markers (off), Names at the ends of lines (on) |
        | "Area"    | Gridlines (on), Stacked (on)                                   |
        | "Scatter" | Gridlines (on), Lines (off)                                    |

  # ================================================================ line

  @core
  Rule: A line chart leaves a gap where a value is missing

    @firefox @must-not-break:E6.33
    Scenario: An empty cell is a gap, not a fall to 0
      When I insert a line chart of "Monthly"
      Then the line East goes from Jan to Feb, stops, and goes on at Apr
      And no point of East is at 0

    @unit:packages/claudia-computes/tests/test_chart_kinds_line.py
    Scenario Outline: What else is missing
      Given G4 holds <what>
      When I insert a line chart of "Monthly"
      Then East has a gap at Mar

      Examples:
        | what         |
        | the text "–" |
        | =1/0         |

    @unit:packages/claudia-computes/tests/test_chart_kinds_line.py
    Scenario: A truth value is 1 or 0, as in a bar chart
      Given G4 holds TRUE
      When I insert a line chart of "Monthly"
      Then East is at 1 at Mar

    @unit:packages/claudia-computes/tests/test_chart_kinds_line.py
    Scenario: A point between two gaps is still seen
      # without a marker Plotly draws nothing for it
      Given G3 and G5 are empty
      When I insert a line chart of "Monthly"
      Then East shows a dot at Jan

    @extended
    @unit:packages/claudia-computes/tests/test_chart_kinds_line.py
    Scenario: A line chart of one row is a dot for each series
      When I insert a line chart of F1:H2
      Then the preview has a dot for East at 300 and one for West at 100

    @extended
    Scenario: Markers on every point
      Given the chart panel is open on "Monthly" with the kind "Line"
      When I tick "Markers"
      Then every value of East and West has a dot

  @core
  Rule: From two lines on, each line is named at its end

    @firefox
    Scenario: Two lines are named where they end, and the legend goes
      When I insert a line chart of "Monthly"
      Then "East" is written beside the end of East at Apr, and "West" beside the end of West at Apr
      And the chart has no legend

    Scenario: One line needs no name at its end
      Given the chart panel is open on "Monthly" with only East for Value and the kind "Line"
      Then nothing is written at the end of the line
      And "Names at the ends of lines" is off

    Scenario: Turning the names off brings the legend back
      Given the chart panel is open on "Monthly" with the kind "Line"
      When I untick "Names at the ends of lines"
      Then the legend names East and West

    @unit:packages/claudia-computes/tests/test_chart_kinds_line.py
    Scenario: A line that ends in a gap is named at its last value
      Given H5 is empty
      When I insert a line chart of "Monthly"
      Then "West" is written beside West at Mar

    @extended
    @unit:packages/claudia-computes/tests/test_chart_kinds_line.py
    Scenario: Names that would lie on each other are moved apart
      Given G5 is 150
      When I insert a line chart of "Monthly"
      Then "East" and "West" can both be read, one above the other

    @extended
    @unit:packages/claudia-computes/tests/test_chart_kinds_line.py
    Scenario: A long name is shortened at the end of its line
      Given G1 is "East and all the islands"
      When I insert a line chart of "Monthly"
      Then the end of East reads "East and all th…"
      And pointing at the line shows the whole name

    @extended
    @unit:packages/claudia-computes/tests/test_chart_kinds_line.py
    Scenario: A second series added later turns the names on
      Given I inserted a line chart of "Monthly" with only East for Value
      When I add West to Value
      Then both lines are named at their ends

  @core
  Rule: Along dates a line is spaced by time and labelled as the sheet shows the dates

    Background:
      Given J1:K4 is the table "Days" with Day and Amount
      And J2 to J4 are 2, 3 and 9 March 2026, shown as "d mmm", with 300, 120 and 90 beside them

    @unit:packages/claudia-computes/tests/test_chart_kinds_line.py
    Scenario: Six days lie between the second and the third point
      When I insert a line chart of "Days"
      Then the step from 3 Mar to 9 Mar is six times as long as the one from 2 Mar to 3 Mar
      And the dates under the axis read as the cells do

    @unit:packages/claudia-computes/tests/test_chart_kinds_line.py
    Scenario: A line is drawn in the order of the rows
      Given J3 is 12 March 2026
      When I insert a line chart of "Days"
      Then the line goes from 2 Mar to 12 Mar and back to 9 Mar
      And the panel says that the days are not in order, and that sorting the table helps

    @extended
    @unit:packages/claudia-computes/tests/test_chart_kinds_line.py
    Scenario: Months as texts are one step each
      When I insert a line chart of "Monthly"
      Then Jan, Feb, Mar and Apr are equally far apart

    @extended
    @unit:packages/claudia-computes/tests/test_chart_kinds_line.py
    Scenario: Years as numbers are one step each, as in a bar chart
      Given F2 to F5 are 2022, 2023, 2025 and 2026
      When I insert a line chart of "Monthly"
      Then the four years are equally far apart

  @core
  Rule: Split by makes one line of each value, with gaps where a value has no row

    @unit:packages/claudia-computes/tests/test_chart_kinds_line.py
    Scenario: A line for each region
      Given M1:O5 is the table "Long" with Month, Region and Amount
      And below them Jan East 300; Jan West 120; Feb East 70; and Mar West 90
      When I insert a line chart of "Long" with Month for Category, Amount for Value, split by Region
      Then East goes from 300 at Jan to 70 at Feb and has no value at Mar
      And West has 120 at Jan, no value at Feb, and 90 at Mar
      And the ends of the lines read "East" and "West"

  # ================================================================ area

  @core
  Rule: An area chart stacks its series unless I say otherwise

    @firefox
    Scenario: Stacked, the top is the sum
      Given G4 is 100
      When I insert an area chart of "Monthly"
      Then the area of West lies on top of East
      And the top edge is at 400, 320, 280 and 240

    @unit:packages/claudia-computes/tests/test_chart_kinds_area.py
    Scenario: In a stack a missing value is 0
      # a hole would cut through the series above it as well
      When I insert an area chart of "Monthly"
      Then the band of East is 0 thick at Mar, and West lies on the floor there at 180
      And the panel says that an empty cell counts as 0 in a stacked area

    @unit:packages/claudia-computes/tests/test_chart_kinds_area.py
    Scenario: Overlapping areas leave a gap
      Given the chart panel is open on "Monthly" with the kind "Area"
      When I untick "Stacked"
      Then the area of East stops after Feb and starts again at Apr
      And nothing of East is filled across Mar

    @extended
    Scenario: Overlapping areas are see-through
      Given the chart panel is open on "Monthly" with the kind "Area" and "Stacked" off
      Then the area of East can be seen behind West

    @extended
    @unit:packages/claudia-computes/tests/test_chart_kinds_area.py
    Scenario: An area of one row is a dot
      When I insert an area chart of F1:H2
      Then the preview has a dot for East and one for West

  # ================================================================ scatter

  @core
  Rule: A scatter chart sets one measure against another

    @firefox
    Scenario: The first column of numbers is X, the others are Y
      When I insert a scatter chart of "Sales"
      Then the preview has the points (300, 200), (120, 90) and (70, 60) of the series Costs
      And the panel says "Not in the chart: Region, Manager"
      And the axes are titled "Amount" and "Costs"

    Scenario: A column of texts is not offered for X
      Given the chart panel is open on "Sales" with the kind "Scatter"
      Then X offers Amount and Costs, and not Region or Manager

    @unit:packages/claudia-computes/tests/test_chart_kinds_scatter.py
    Scenario: Several Y columns are several series over the same X
      Given "Sales" has a fifth column, "Staff", with 4, 2 and 1
      When I insert a scatter chart of "Sales"
      Then the preview has the series Costs and Staff, each over Amount

    @unit:packages/claudia-computes/tests/test_chart_kinds_scatter.py
    Scenario: A row without a number in X or Y has no point
      Given C3 holds the text "n/a"
      When I insert a scatter chart of "Sales"
      Then the preview has the points (300, 200) and (70, 60)
      And the panel says that one row has no point

    @unit:packages/claudia-computes/tests/test_chart_kinds_scatter.py
    Scenario: Two points with the same X are nothing to warn about
      Given C3 is 300
      When I insert a scatter chart of "Sales"
      Then the preview has the points (300, 200) and (300, 90)
      And the panel says nothing about rows that share a value

    @unit:packages/claudia-computes/tests/test_chart_kinds_scatter.py
    Scenario: Split by makes a series of each manager, each with only its own rows
      When I insert a scatter chart of "Sales" split by Manager
      Then the series Kim has the points (300, 200) and (70, 60)
      And the series Lee has the point (120, 90) and nothing else

    @extended
    Scenario: Lines join the points in the order of the rows
      Given the chart panel is open on "Sales" with the kind "Scatter"
      When I tick "Lines"
      Then a line goes from (300, 200) to (120, 90) to (70, 60)

    @extended
    @unit:packages/claudia-computes/tests/test_chart_kinds_scatter.py
    Scenario: Dates as X are spaced by time
      Given J1:K4 is the table "Days" with Day and Amount
      And J2 to J4 are 2, 3 and 9 March 2026, shown as "d mmm", with 300, 120 and 90 beside them
      When I insert a scatter chart of "Days"
      Then the points lie at 2 Mar, 3 Mar and 9 Mar, as far apart as the days are
      And the dates under the axis read as the cells do

    @extended
    Scenario: Gridlines in both directions
      When I insert a scatter chart of "Sales"
      Then the chart has gridlines across and up

  # ================================================================ files

  @extended
  Rule: Each kind is a chart of its own in xlsx and ods

    @io:packages/claudia-computes-io/tests/test_chart_kinds_in_files.py
    Scenario Outline: A chart goes to a file and comes back as it went
      Given I inserted a <kind> chart of <table> with a title and axis titles
      When I export the workbook to <format> and import it again
      Then the chart is a <kind> chart that reads the same cells, with the same titles and options

      Examples:
        | kind    | table     | format |
        | line    | "Monthly" | xlsx   |
        | line    | "Monthly" | ods    |
        | area    | "Monthly" | xlsx   |
        | area    | "Monthly" | ods    |
        | scatter | "Sales"   | xlsx   |
        | scatter | "Sales"   | ods    |

    @io:packages/claudia-computes-io/tests/test_line_area_scatter_in_files.py
    Scenario Outline: A gap stays a gap
      Given I inserted a line chart of "Monthly"
      When I export the workbook to <format>
      Then the file says that empty cells leave a gap
      And LibreOffice draws East with a gap at Mar

      Examples:
        | format |
        | xlsx   |
        | ods    |

    @io:packages/claudia-computes-io/tests/test_line_area_scatter_in_files.py
    Scenario Outline: The names at the ends of lines go along
      Given I inserted a line chart of "Monthly"
      When I export the workbook to <format> and import it again
      Then the last point of each line is labelled with its name in the file
      And the chart that comes back has names at the ends of its lines

      Examples:
        | format |
        | xlsx   |
        | ods    |

    @io:packages/claudia-computes-io/tests/test_line_area_scatter_in_files.py
    Scenario Outline: Stacked or not goes along
      Given I inserted an area chart of "Monthly" with "Stacked" off
      When I export the workbook to <format> and import it again
      Then the area chart that comes back is not stacked

      Examples:
        | format |
        | xlsx   |
        | ods    |

    @io:packages/claudia-computes-io/tests/test_line_area_scatter_in_files.py
    Scenario Outline: A line along dates is along dates in the file
      Given J1:K4 is the table "Days" with Day and Amount, the days shown as "d mmm"
      And I inserted a line chart of "Days"
      When I export the workbook to <format>
      Then LibreOffice spaces the days by time and writes them as the cells do

      Examples:
        | format |
        | xlsx   |
        | ods    |

    @io:packages/claudia-computes-io/tests/test_line_area_scatter_in_files.py
    Scenario Outline: A chart of a file that claudia does not draw stays as it is
      Given an xlsx file with a <chart> of its first sheet
      When I import it, change a cell elsewhere and export it again
      Then that chart is in the file unchanged, and the import said that it was kept as it is

      Examples:
        | chart                             |
        | line chart with smoothed lines    |
        | area chart stacked to 100 percent |
        | scatter chart with smoothed lines |
        | 3D line chart                     |

    @io:packages/claudia-computes-io/tests/test_line_area_scatter_in_files.py
    Scenario Outline: A chart split by a column is still a loss
      Given I inserted a <kind> chart of "Sales" split by Manager
      When I export the workbook to xlsx
      Then the export says that this chart is not in the file

      Examples:
        | kind    |
        | line    |
        | scatter |

  @extended
  Rule: A bar chart along dates is one bar for each row in a file too

    @io:packages/claudia-computes-io/tests/test_bar_recordings.py
    Scenario Outline: Dates do not space bars by time
      # today LibreOffice reads the xlsx with a time axis and writes the dates as plain numbers
      Given J1:K4 is the table "Days" with Day and Amount, the days 2, 3 and 9 March 2026 shown as "d mmm"
      And I inserted a bar chart of "Days"
      When I export the workbook to <format>
      Then LibreOffice draws three bars side by side, under "2 Mar", "3 Mar" and "9 Mar"

      Examples:
        | format |
        | xlsx   |
        | ods    |

  # ================================================================ printing and the rest

  @extended
  Rule: The new kinds do what every chart kind does

    @unit:packages/claudia-computes/tests/test_chart_kinds_conform.py
    Scenario Outline: Every kind passes the same checks
      # D1866: complete and translated, sample data, preview equals the inserted chart, odd cells, undo, reload, files
      Then the kind <kind> passes the checks every chart kind passes

      Examples:
        | kind    |
        | line    |
        | area    |
        | scatter |

    Scenario Outline: It prints as the screen shows it
      Given I inserted a <kind> chart of <table>
      When I open the print preview
      Then the chart on the page shows what the chart on the sheet shows

      Examples:
        | kind    | table     |
        | line    | "Monthly" |
        | area    | "Monthly" |
        | scatter | "Sales"   |

    @unit:packages/claudia-computes/tests/test_chart_kinds_line.py
    Scenario: Two lines of the same colour are told apart by a dash
      # D1878: two styles with the same background
      Given G1 and H1 have two styles a person added, each with a light green background
      When I insert a line chart of "Monthly"
      Then West is dashed and East is not
      And the panel says that East and West have the same colour
