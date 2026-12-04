# Channels of a chart in computes. Approved by the owner 2026-12-04.
Feature: Channels of a chart (E6.33, task #606, slice A, with UX-118)
  As someone with a table of many columns, I want to say which column plays which role in a chart, and to keep that when
  the table changes, so that a chart goes on showing what I meant. The screen is
  `notes/mockups/computes-chart-panel-channels.svg`; the decisions are D1870 to D1875 and D1877. Which kinds there are and
  what the panel does otherwise is in `charts.feature`; changing a chart that exists is in `chart-editing.feature`.

  Background:
    Given a new computes document "sales" in which I am Ann, an owner
    And Sheet1 has "Region", "Manager", "Amount" and "Costs" in A1 to D1
    And below them East, Kim, 300, 200; West, Lee, 120, 90; and North, Kim, 70, 60
    And A1:D4 is the table "Sales"

  # ================================================================ automatic channels

  @core @firefox
  Rule: A channel I leave alone is filled by what is in the columns

    Scenario: The first column gives the categories and the columns of numbers the values
      When I open the chart panel on "Sales"
      Then Category reads "Automatic (Region)" and Value reads "Automatic (Amount, Costs)"
      And the preview has the series Amount and Costs over East, West and North

    Scenario: The panel says which columns it left out
      # today Manager is a series of bars that are 0 high
      When I open the chart panel on "Sales"
      Then the panel says "Not in the chart: Manager"

    @unit:packages/claudia-computes/tests/test_chart_reader.py
    Scenario: A column with some numbers in it still counts as numbers
      Given C3 holds the text "n/a"
      When I open the chart panel on "Sales"
      Then Value reads "Automatic (Amount, Costs)"
      And the bar of West in the series Amount is 0 high

    @unit:packages/claudia-computes/tests/test_chart_binding.py
    Scenario: A column of numbers may give the categories
      # the first column gives the categories whatever it holds, as today (D207)
      Given F1:G3 is the table "Years" with Year and Amount, and 2025 300 and 2026 120 below
      When I open the chart panel on "Years"
      Then the preview has one series, Amount, over 2025 and 2026

    @extended
    @unit:packages/claudia-computes/tests/test_chart_reader.py
    Scenario: An empty column is a series whose numbers are yet to come
      Given the column Costs has only its header
      When I open the chart panel on "Sales"
      Then Value reads "Automatic (Amount, Costs)"

    @extended
    Scenario: Nothing to draw as a value
      Given F1:G3 is the table "People" with two columns of text
      When I open the chart panel on "People"
      Then the panel says that Value needs a column of numbers
      And I cannot insert the chart

    @extended
    @unit:packages/claudia-server/tests/test_server_computes_chart_steps.py
    Scenario Outline: Without names, a column is called by its letter and a row by its number
      When I open the chart panel on <cells> without a header, with series in <way>
      Then the choices of Value are called <names>

      Examples:
        | cells | way     | names                          |
        | B2:D4 | columns | "Column C" and "Column D"      |
        | C2:D4 | rows    | "Row 2", "Row 3" and "Row 4"   |

  # ================================================================ choosing channels

  @core
  Rule: I can choose the column of a channel

    @firefox
    Scenario: Another column for the categories
      Given the chart panel is open on "Sales"
      When I choose "Manager" for Category
      Then the categories of the preview are Kim, Lee and Kim

    @firefox
    Scenario: One value column of several
      Given the chart panel is open on "Sales"
      When I choose only "Costs" for Value
      Then the preview has one series, Costs
      And the panel says "Not in the chart: Manager, Amount"

    Scenario: Back to automatic
      Given the chart panel is open on "Sales" and Value is only "Costs"
      When I choose "Automatic" for Value
      Then the preview has the series Amount and Costs

    Scenario: A column that cannot play a role is not offered for it
      Given the chart panel is open on "Sales"
      Then Value offers Amount and Costs, and not Region or Manager

    Scenario: The values are drawn in the order of the table
      # not in the order I ticked them in
      Given the chart panel is open on "Sales" and Value is only "Costs"
      When I add "Amount" to Value
      Then the first series of the preview is Amount

    Scenario: The inserted chart keeps its channels
      Given the chart panel is open on "Sales" and Value is only "Costs"
      When I insert the chart and load the page again
      Then the chart has one series, Costs

    Scenario: With series in rows I choose rows
      Given the chart panel is open on "Sales" with series in rows
      When I choose only "West" for Value
      Then the preview has one series, West

    @extended
    Scenario: Changing the source returns the channels to automatic
      Given the chart panel is open on "Sales" and Value is only "Costs"
      When I choose another source
      Then all channels are "Automatic"

    @extended
    Scenario: Changing between series in columns and series in rows does too
      Given the chart panel is open on "Sales" and Value is only "Costs"
      When I choose series in rows
      Then all channels are "Automatic"

    @extended
    Scenario: The channels work from the keyboard alone
      Given the chart panel is open on "Sales"
      When I choose only "Costs" for Value using the keyboard alone
      Then the preview has one series, Costs

  # ================================================================ split by

  @core
  Rule: "Split by" makes one series of each value of a column

    Background:
      Given F1:H5 is the table "Long" with Month, Region and Amount
      And below them Jan East 300; Jan West 120; Feb East 70; and Mar West 90
      And the chart panel is open on "Long" with Month for Category and Amount for Value

    @firefox
    Scenario: A series for each region
      When I split by Region
      Then the preview has the series East and West over Jan, Feb and Mar
      And the bars of East are 300, 70 and 0 high
      And the bars of West are 120, 0 and 90 high

    Scenario: Nothing is split unless I ask for it
      Then "Split by" reads "None"

    Scenario: Split by needs exactly one value column
      Given "Long" has a second column of numbers, "Costs"
      And Value is "Amount" and "Costs"
      Then "Split by" is greyed and says that it needs one column for Value

    Scenario: A second value column is not offered while the chart is split
      Given "Long" has a second column of numbers, "Costs"
      When I split by Region
      Then Value takes one column only

    Scenario: A chart does not add up
      # two rows with the same month and region
      Given "Long" has another row, Jan East 50
      When I split by Region
      Then no bar is 350 high
      And the panel says that rows share a Category, that a chart does not add up, and that a pivot table does

    @extended
    @unit:packages/claudia-computes/tests/test_chart_binding.py
    Scenario: An empty cell in the split column
      Given the region of Mar is empty
      When I split by Region
      Then the preview has a series called "(empty)" with the value of Mar

    @extended
    @unit:packages/claudia-computes/tests/test_chart_binding.py
    Scenario: A new value makes a new series
      Given I inserted a chart of "Long" split by Region, and "Long" grows
      When I type Apr, North and 40 in the row below the table
      Then the chart has a series North

    @extended
    @unit:packages/claudia-computes/tests/test_chart_binding.py
    Scenario: A column with too many different values
      # 64 series look different (D1864)
      Given a table with 65 different values in the column "Customer"
      When I split by Customer
      Then the preview says that a chart has at most 64 series
      And I cannot insert the chart

  # ================================================================ dates

  @core
  Rule: A column is a date column when all its numbers are shown as dates

    Background:
      Given F1:G3 is the table "Days" with Day and Amount

    @unit:packages/claudia-computes/tests/test_chart_reader.py
    Scenario: A bar chart shows dates as the sheet does
      Given F2 and F3 are 1 and 2 March 2026, shown as "dd.mm.yyyy"
      When I insert a bar chart of "Days"
      Then its categories read "01.03.2026" and "02.03.2026"

    @unit:packages/claudia-computes/tests/test_chart_reader.py
    Scenario: Changing how the dates are shown changes the chart
      Given F2 and F3 are 1 and 2 March 2026, shown as "dd.mm.yyyy"
      And I inserted a bar chart of "Days"
      When I have F2 and F3 shown as "d mmm"
      Then its categories read "1 Mar" and "2 Mar"

    @unit:packages/claudia-computes/tests/test_chart_reader.py
    Scenario: One number that is not shown as a date makes it a column of numbers
      Given F2 is shown as a date and F3 is the number 12
      When I open the chart panel on "Days"
      Then the categories of the preview are the plain numbers

    @extended
    @unit:packages/claudia-computes/tests/test_chart_reader.py
    Scenario: Empty cells, texts and the header do not decide
      Given F2 is shown as a date and F3 is empty
      When I insert a bar chart of "Days"
      Then its first category reads as F2 does

    @extended
    @unit:packages/claudia-computes/tests/test_chart_reader.py
    Scenario: A time of day is a number
      Given F2 and F3 are shown as "hh:mm"
      When I open the chart panel on "Days"
      Then the column Day counts as numbers

    @extended
    @unit:packages/claudia-computes/tests/test_chart_binding.py
    Scenario: A column of dates is not an automatic value
      # today its bars are some 46000 high
      Given "Days" has a third column, "Paid", with two dates
      When I open the chart panel on "Days"
      Then the panel says "Not in the chart: Paid"

    @extended @two-users
    @unit:packages/claudia-server/tests/test_server_computes_chart_steps.py
    Scenario: Each person reads the dates of a chart as in the cells
      Given F2 and F3 have the number format "Short date"
      And I inserted a bar chart of "Days"
      When Ben, whose claudia is German, looks at the chart
      Then its categories read for him as the cells do for him, and for me as they do for me

  # ================================================================ what a channel points to

  @core
  Rule: A channel keeps meaning the same column of a table

    Background:
      Given I inserted a chart of "Sales" with Manager for Category and only Amount for Value

    @firefox @must-not-break:E6.33
    Scenario: Inserting a column
      When I insert a column between Manager and Amount
      Then the chart shows what it showed before

    @unit:packages/claudia-computes/tests/test_chart_binding.py
    Scenario: Deleting another column
      When I delete the column Region
      Then the chart shows what it showed before

    Scenario: Retyping the header
      When I type "Turnover" over "Amount" in C1
      Then the chart has the same bars, and the series is called "Turnover"

    Scenario: Deleting the column
      When I delete the column Amount
      Then the chart says that the column for Value was deleted
      And no other column took its place

    Scenario: Undo brings the column back into the chart
      When I delete the column Amount
      And I undo
      Then the chart shows what it showed before

    @unit:packages/claudia-computes/tests/test_chart_binding.py
    Scenario: A new column of the same header is not the deleted one
      When I delete the column Amount
      And I insert a column at its place and type "Amount" as its header
      Then the chart says that the column for Value was deleted

    Scenario: One of several value columns is deleted
      Given Value of the chart is "Amount" and "Costs"
      When I delete the column Amount
      Then the chart shows Costs
      And the panel, opened on the chart, says that a column of Value was deleted

    @unit:packages/claudia-computes/tests/test_chart_binding.py
    Scenario: A column deleted while its channel is automatic
      Given all channels of the chart are automatic
      When I delete the column Amount
      Then the chart has one series, Costs, and says nothing is missing

    @extended
    @unit:packages/claudia-computes/tests/test_chart_binding.py
    Scenario: The table is given one more column
      When I change the cells of the table "Sales" to A1:E4
      Then the chart shows what it showed before

    @extended
    @unit:packages/claudia-computes/tests/test_chart_binding.py
    Scenario: The table is pointed at other cells
      When I change the cells of the table "Sales" to F10:I13
      Then the chart says that the columns for Category and Value are gone

    @extended
    @unit:packages/claudia-computes/tests/test_chart_sources.py
    Scenario: Renaming the table
      # today such a chart goes empty (D609)
      When I rename "Sales" to "Deals"
      Then the chart shows what it showed before

    @extended
    @unit:packages/claudia-computes/tests/test_chart_binding.py
    Scenario: Deleting the header row of the table
      # what the table does today: its next row becomes the header
      When I delete row 1
      Then the chart shows the rows West and North

  @core
  Rule: In any other cells a channel keeps meaning the same place

    Background:
      Given the name "Sales" was removed
      And I inserted a chart of the cells Sheet1!A1:D4 with only Costs for Value

    Scenario: Inserting a column before it
      When I insert a column before Costs
      Then the chart shows what it showed before

    @unit:packages/claudia-computes/tests/test_chart_binding.py
    Scenario: Deleting its column
      When I delete the column Costs
      Then the chart says that the column for Value was deleted

  @core
  Rule: With series in rows a channel means the row

    @unit:packages/claudia-computes/tests/test_chart_binding.py
    Scenario: Inserting a row above it, also in a table
      Given I inserted a chart of "Sales" with series in rows and only the row West for Value
      When I insert a row above West
      Then the chart still shows West

  @core
  Rule: A channel of a SQL() result means the column of that name

    Background:
      Given F1 holds =SQL("SELECT Region, SUM(Amount) AS Total, SUM(Costs) AS Spent FROM Sales GROUP BY Region")
      And its result is named "PerRegion"
      And I inserted a chart of "PerRegion" with only Spent for Value

    @unit:packages/claudia-computes/tests/test_chart_binding.py
    Scenario: The columns come in another order
      When I change the query to give Spent before Total
      Then the chart still shows Spent

    Scenario: The name is gone
      When I change the query to call Spent "Outlay"
      Then the chart says that "PerRegion" has no column "Spent"
      And no other column took its place
      And the panel, opened on the chart, suggests AS to give a column of the query that name

    @unit:packages/claudia-computes/tests/test_chart_binding.py
    Scenario: The name comes back
      Given I changed the query to call Spent "Outlay"
      When I change the query to call it "Spent" again
      Then the chart shows Spent

    @unit:packages/claudia-computes/tests/test_chart_binding.py
    Scenario: The query fails for a while
      When I change the query to one with an error
      Then the chart says that "PerRegion" has no result
      And when the query is right again the chart shows Spent

    @extended
    Scenario: Two columns of one name cannot be told apart
      Given I changed the query to one with two columns called "Total"
      When I open the chart panel on "PerRegion"
      Then neither of them can be chosen, and the panel suggests AS

  @extended
  Rule: A chart of a pivot table reads its headings and leaves its totals out

    @unit:packages/claudia-computes/tests/test_chart_binding.py
    Scenario: A pivot table with a column field
      # today the row above the headings is read as the header, and the totals are drawn
      Given a pivot table "ByManager" of "Sales" with Region down, Manager across and the sum of Amount
      When I open the chart panel on "ByManager"
      Then the preview has the series Kim and Lee over the regions, and no "Total"

  # ================================================================ ranges that follow

  @core
  Rule: The cells of a chart follow inserted and deleted rows and columns like a formula

    Background:
      Given the name "Sales" was removed
      And I inserted a chart of the cells Sheet1!A1:D4

    @firefox
    Scenario: A row above
      When I insert a row above row 1
      Then the chart shows what it showed before

    @unit:packages/claudia-computes/tests/test_charts_follow.py
    Scenario: A row inside
      When I insert a row above North and type South, Lee, 90 and 50 into it
      Then the chart has a fourth category, South

    @unit:packages/claudia-computes/tests/test_charts_follow.py
    Scenario: A row right below is not part of it
      When I type South, Lee, 90 and 50 into row 5
      Then the chart has three categories

    @unit:packages/claudia-computes/tests/test_charts_follow.py
    Scenario: A row of it is deleted
      When I delete the row of West
      Then the chart has the categories East and North

    @unit:packages/claudia-computes/tests/test_charts_follow.py
    Scenario: All its cells are deleted
      When I delete the rows 1 to 4
      Then the chart says that its cells were deleted

    @unit:packages/claudia-computes/tests/test_charts_follow.py
    Scenario: Undo restores it exactly
      When I delete the rows 1 to 4
      And I undo
      Then the chart shows what it showed before, and reads Sheet1!A1:D4

    @unit:packages/claudia-computes/tests/test_charts_follow.py
    Scenario: Cells that are emptied are not deleted
      When I empty A1:D4
      Then the chart does not say that its cells were deleted

    @extended
    Scenario: A chart on a slide follows too
      Given I moved the chart to a slide
      When I insert a row above row 1 of Sheet1
      Then the chart on the slide shows what it showed before

    @extended @two-users
    @unit:packages/claudia-computes/tests/test_charts_follow.py
    Scenario: Undoing my change of the chart after a colleague inserted a row
      # today the undo points the chart at the old cells
      Given I changed the cells of the chart from A1:D4 to A1:D3
      And Ben inserted a row above row 1
      When I undo my change
      Then the chart reads Sheet1!A2:D5

    @extended @two-users
    @unit:packages/claudia-computes/tests/test_charts_follow.py
    Scenario: A colleague changed the chart after I deleted one of its rows
      Given I deleted the row of West
      And Ben changed the title of the chart to "Ours"
      When I undo
      Then the row of West is back, and the chart has the title "Ours" and shows East, West and North

    @extended
    @unit:packages/claudia-computes/tests/test_charts.py
    Scenario: The sheet of the cells cannot be removed
      # as today; the refusal names the chart, where today it shows an internal id
      When I remove Sheet1
      Then I am told that the chart "Chart 1" reads this sheet, and Sheet1 is still there

    @extended @two-users
    Scenario: The source in an open panel follows too
      Given the chart panel is open on the cells Sheet1!A1:D4
      When Ben inserts a row above row 1
      Then the source reads Sheet1!A2:D5 and the preview shows what it showed before

  # ================================================================ axis titles (UX-118)

  @core
  Rule: An axis title is automatic, typed, or none

    @firefox
    Scenario: The automatic title is the header, also after I retype it
      Given I inserted a chart of "Sales" with only Amount for Value
      When I type "Turnover" over "Amount" in C1
      Then the title of the Y axis reads "Turnover"

    @unit:packages/claudia-computes/tests/test_chart_binding.py
    Scenario: With "First row is a header" in plain cells too
      Given the name "Sales" was removed
      And I inserted a chart of the cells Sheet1!A1:D4 with only Amount for Value
      When I type "Turnover" over "Amount" in C1
      Then the title of the Y axis reads "Turnover"

    @unit:packages/claudia-computes/tests/test_chart_binding.py
    Scenario: A typed title stays
      Given I inserted a chart of "Sales" with only Amount for Value and the title "Euro" for the Y axis
      When I type "Turnover" over "Amount" in C1
      Then the title of the Y axis reads "Euro"

    Scenario: In the panel the automatic title is a grey placeholder
      When I open the chart panel on "Sales" with only Amount for Value
      Then the field of the Y axis is empty, with the placeholder "Amount"

    Scenario: Clearing a typed title returns to automatic
      Given the chart panel is open on "Sales" with only Amount for Value and the title "Euro" for the Y axis
      When I clear that title
      Then the title of the Y axis in the preview reads "Amount"

    Scenario: No title
      # a tick beside the field says whether the axis has a title
      Given the chart panel is open on "Sales"
      When I say that the X axis has no title
      Then the preview has no title at the X axis
      And after I inserted the chart and retyped A1 it still has none

    @extended
    @unit:packages/claudia-computes/tests/test_chart_binding.py
    Scenario: Several value columns have no automatic title
      # today the title is that of the first; the legend names them all
      When I open the chart panel on "Sales"
      Then the preview has no title at the Y axis

    @extended
    @unit:packages/claudia-computes/tests/test_chart_binding.py
    Scenario: Without a header row there is no automatic title
      When I open the chart panel on Sheet1!A2:D4 without a header
      Then neither axis has a title in the preview

  # ================================================================ files

  @extended
  Rule: A chart a file cannot hold over contiguous cells is a reported loss

    @io:packages/claudia-computes-io/tests/test_chart_channels_in_files.py
    Scenario Outline: What is lost
      Given I inserted a chart of "Sales" <that>
      When I export the workbook to <format>
      Then the export says that this chart is not in the file
      And every other chart is

      Examples:
        | that                     | format |
        | split by Manager         | xlsx   |
        | split by Manager         | ods    |
        | with only Costs for Value | xlsx  |
        | with only Costs for Value | ods   |

    @io:packages/claudia-computes-io/tests/test_chart_channels_in_files.py
    Scenario Outline: A column left out between others
      # Manager, between Region and Amount, is in no series, so each series names its own cells
      Given I inserted a chart of "Sales" with automatic channels
      When I export the workbook to <format>
      Then the chart is in the file, with the series Amount and Costs over East, West and North
      And only claudia cannot read it back from there

      Examples:
        | format |
        | xlsx   |
        | ods    |

    @io:packages/claudia-computes-io/tests/test_chart_channels_in_files.py
    Scenario Outline: What counts is the cells, not whether a channel was chosen
      Given I inserted a chart of Sheet1!C1:D4 with Amount for Category and Costs for Value
      When I export the workbook to <format> and import it again
      Then the chart reads Sheet1!C1:D4 and has the same bars

      Examples:
        | format |
        | xlsx   |
        | ods    |

    @io:packages/claudia-computes-io/tests/test_chart_channels_in_files.py
    Scenario Outline: An automatic axis title is written as its words
      Given I inserted a chart of Sheet1!C1:D4 with automatic axis titles
      When I export the workbook to <format>
      Then the titles of the axes in the file read "Amount" and "Costs"
      And the export says that they no longer follow the headers

      Examples:
        | format |
        | xlsx   |
        | ods    |

  # ================================================================ nothing else changes

  @extended
  Rule: A bar chart draws as it did, except as said here

    @io:packages/claudia-computes-io/tests/test_bar_recordings.py
    Scenario: Empty cells, texts and errors are still 0 in a bar chart
      Given C2 is empty, C3 a text and C4 the number 70, and D2 an error
      When I insert a bar chart of "Sales"
      Then the bars of East and West in the series Amount and of East in the series Costs are 0 high
