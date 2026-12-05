# Pie, histogram, box and heatmap charts in computes. Settled by the owner on 2026-12-05 (D1940 to D1944).
Feature: Pie, histogram, box and heatmap charts (E6.33, task #607)
  As someone who wants to see parts of a whole, how values spread, or a table of numbers at a glance, I want a pie, a
  histogram, a box or a heatmap chart as easily as a bar chart, and I want each to reach Excel and LibreOffice as well as
  those programs can show it. The decisions are D1940 to D1944. Channels and Split by as such are in
  `chart-channels.feature`; the colours of series in `chart-series-colours.feature`. The scenarios that need no page
  carry the tag of the test that checks them.

  Background:
    Given a new computes document "survey" in which I am Ann, an owner
    And A1:C9 is the table "Visits" with Region, Minutes and Age
    And below them East 12 34; East 15 41; East 40 29; West 8 52; West 9 47; West 11 38; North 22 61; and North 25 33
    And E1:G5 is the table "Share" with Product, Sales and Costs
    And below them Tea 500 300; Coffee 300 200; Juice 150 90; and Water 50 20
    And I1:L4 is the table "Hours" with Day, Morning, Noon and Evening
    And below them Mon 3 8 5; Tue 4 nothing 6; and Wed 2 9 7

  # ================================================================ the catalogue

  @core @firefox
  Rule: The panel offers the four kinds by what they are for

    Scenario: The kinds under their purposes
      When I open the chart panel on "Share"
      Then the kinds show "Pie" under "Show parts of a whole"
      And "Histogram" and "Box" under "See a distribution"
      And "Heatmap" under "Compare categories", beside "Bar"

    Scenario: Each kind is an icon, the chosen one named under them
      When I open the chart panel on "Share" and choose "Pie"
      Then under the icons the panel says "Pie · Show parts of a whole"

    @extended
    Scenario Outline: The options of each kind
      When I open the chart panel on <table> and choose <kind>
      Then the options are <options>

      Examples:
        | table    | kind        | options                                                |
        | "Share"  | "Pie"       | Hole (off)                                             |
        | "Visits" | "Histogram" | Gridlines (on), Bin width (automatic), Show as (Count) |
        | "Visits" | "Box"       | Gridlines (on)                                         |
        | "Hours"  | "Heatmap"   | Values in the cells (on)                               |

  # ================================================================ pie

  @core
  Rule: A pie takes one column of values, the categories name its slices

    @firefox
    Scenario: A pie of one column
      When I insert a pie chart of "Share" with Sales for Value
      Then the pie has the slices Tea, Coffee, Juice and Water, clockwise from the top, in the order of the rows
      And Tea is half of the pie

    Scenario: A second value column is refused in words
      Given the chart panel is open on "Share" with the kind "Pie"
      When I add Costs to Value
      Then the panel says "A pie shows one column of values: choose Sales or Costs"
      And "Insert" is not available

    @unit:packages/claudia-computes/tests/test_chart_kinds_pie.py
    Scenario Outline: What gives no slice
      Given F4 holds <what>
      When I insert a pie chart of "Share" with Sales for Value
      Then the pie has no slice Juice
      And the panel says "Rows without a slice, since a slice needs a positive number: 1"

      Examples:
        | what    |
        | -150    |
        | 0       |
        | nothing |
        | "n/a"   |

    @unit:packages/claudia-computes/tests/test_chart_kinds_pie.py
    Scenario: Names and percentages on the large slices only
      When I insert a pie chart of "Share" with Sales for Value
      Then Tea, Coffee and Juice show their name and percent on the slice
      And Water, 5 %, is named in the legend only

    @unit:packages/claudia-computes/tests/test_chart_kinds_pie.py
    Scenario: Split by is not offered for a pie
      When I open the chart panel on "Share" and choose "Pie"
      Then the panel has no "Split by"

    @unit:packages/claudia-computes/tests/test_chart_kinds_pie.py
    Scenario: A hole makes a donut
      Given a pie chart of "Share"
      When I turn on "Hole" in its panel
      Then the chart is a ring, with the same slices

  @core
  Rule: A slice takes the colour of its category's name cell, and the smallest go into "Other" after eight

    @unit:packages/claudia-computes/tests/test_chart_kinds_pie.py
    Scenario: A styled category colours its slice
      Given E3 "Coffee" has the style "Coffee" with the background #6F4E37
      When I insert a pie chart of "Share"
      Then the slice Coffee is #6F4E37
      And the other slices take the first free of the eight colours, by position

    @unit:packages/claudia-computes/tests/test_chart_kinds_pie.py
    Scenario: Ten categories give eight slices, the last one "Other"
      Given "Share" has ten products, each with a different value
      When I insert a pie chart of "Share"
      Then the pie has the seven largest products and one slice "Other" holding the three smallest
      And "Other" is grey
      And its tooltip names the three products and their sum

  # ================================================================ histogram

  @core
  Rule: A histogram counts the values of a column in bins of one width

    @firefox
    Scenario: Automatic bins
      When I insert a histogram of "Visits" with Minutes for Value
      Then the bars stand side by side, with no gap between them
      And the axis shows the edges of the bins
      And the bars count 8 values in all

    Scenario: A bin width of my own
      Given a histogram of "Visits" with Minutes for Value
      When I set "Bin width" to 10 in its panel
      Then the bins are 0 to 10, 10 to 20, 20 to 30, 30 to 40 and 40 to 50
      And they count 2, 3, 2, 0 and 1

    @unit:packages/claudia-computes/tests/test_chart_kinds_histogram.py
    Scenario Outline: Count, percent or density
      Given a histogram of "Visits" with Minutes for Value and a bin width of 10
      When I set "Show as" to <show> in its panel
      Then the bar 0 to 10 is <height>
      And the value axis says <axis>

      Examples:
        | show      | height | axis      |
        | "Count"   | 2      | "Count"   |
        | "Percent" | 25 %   | "Percent" |
        | "Density" | 0.025  | "Density" |

    @unit:packages/claudia-computes/tests/test_chart_kinds_histogram.py
    Scenario: Two columns share the bins
      When I insert a histogram of "Visits" with Minutes and Age for Value
      Then each bin has two bars side by side, Minutes and Age, over the same edges

    @unit:packages/claudia-computes/tests/test_chart_kinds_histogram.py
    Scenario: Dates are counted in bins of time
      Given B2:B9 hold dates over three months
      When I insert a histogram of "Visits" with Minutes for Value
      Then the bins are weeks, and the axis shows their first days

    @unit:packages/claudia-computes/tests/test_chart_kinds_histogram.py
    Scenario: Values that are not numbers are left out, and said
      Given B5 holds "n/a"
      When I insert a histogram of "Visits" with Minutes for Value
      Then the bars count 7 values
      And the panel says "Cells without a number are not counted: 1"

  # ================================================================ box

  @core
  Rule: A box shows how the values of each group spread

    @firefox
    Scenario: One box per group
      When I insert a box chart of "Visits" with Age for Value and Region for Group
      Then there are three boxes, East, West and North, in the order of the rows
      And each shows the median, the quartiles and the whiskers

    @unit:packages/claudia-computes/tests/test_chart_kinds_box_heatmap.py
    Scenario: The whiskers and quartiles are Excel's
      When I insert a box chart of "Visits" with Age for Value and Region for Group
      Then the quartiles are those of Excel's inclusive method
      And the whiskers reach the last values within 1.5 times the box's height

    @unit:packages/claudia-computes/tests/test_chart_kinds_box_heatmap.py
    Scenario: Two columns give two boxes per group
      When I insert a box chart of "Visits" with Minutes and Age for Value and Region for Group
      Then each group has two boxes side by side, Minutes and Age

    @unit:packages/claudia-computes/tests/test_chart_kinds_box_heatmap.py
    Scenario: A value far out is a dot
      Given C9 holds 120
      When I insert a box chart of "Visits" with Age for Value and Region for Group
      Then the box North has a dot at 120 beyond its whisker

    @unit:packages/claudia-computes/tests/test_chart_kinds_box_heatmap.py
    Scenario: Split by makes one box per value, as it makes a series in every kind
      When I insert a box chart of "Visits" with Age for Value and Split by Region
      Then there are three boxes, East, West and North, each in a colour of its own

  # ================================================================ heatmap

  @core
  Rule: A heatmap colours the cells of a table by their value, in one colour from light to dark

    @firefox
    Scenario: A table of numbers
      When I insert a heatmap of "Hours"
      Then it has the rows Mon, Tue and Wed and the columns Morning, Noon and Evening
      And 9 is the darkest cell and 2 the lightest
      And a colour bar beside it goes from 2 to 9
      And each cell shows its value

    @unit:packages/claudia-computes/tests/test_chart_kinds_box_heatmap.py
    Scenario: More than 100 cells show no values
      Given "Hours" has 12 rows and 10 columns of values
      When I insert a heatmap of "Hours"
      Then the cells show no values
      And "Values in the cells" is off in the panel

    @unit:packages/claudia-computes/tests/test_chart_kinds_box_heatmap.py
    Scenario: A missing value is no colour, not 0
      When I insert a heatmap of "Hours"
      Then the cell Tue, Noon has no colour and no value

    @unit:packages/claudia-computes/tests/test_chart_kinds_box_heatmap.py
    Scenario: Values of both signs meet at grey
      Given J2:L4 hold -4 to 5
      When I insert a heatmap of "Hours"
      Then the negative cells are one colour, the positive ones another, and 0 is grey

  # ================================================================ files

  @core @unit:packages/claudia-computes-io/tests/test_kind_recordings.py
  Rule: Each kind reaches a file as that format best shows it

    Scenario Outline: What each format gets
      Given a <kind> chart of <table>
      When I export the document as <format>
      Then the file has <what>

      Examples:
        | kind        | table    | format | what                                                     |
        | "pie"       | "Share"  | xlsx   | a pie chart of its own                                   |
        | "pie"       | "Share"  | ods    | a pie chart of its own                                   |
        | "histogram" | "Visits" | xlsx   | Excel's histogram, with the bin width written into it    |
        | "histogram" | "Visits" | ods    | a bar chart of the counted bins, with no gap between bars |
        | "box"       | "Visits" | xlsx   | Excel's box and whisker chart                            |
        | "box"       | "Visits" | ods    | a picture of the chart                                   |
        | "heatmap"   | "Hours"  | xlsx   | a picture of the chart                                   |
        | "heatmap"   | "Hours"  | ods    | a picture of the chart                                   |

    Scenario: A donut stays a donut
      Given a pie chart of "Share" with a hole
      When I export the document as xlsx and as ods
      Then both files have a doughnut chart

    Scenario: A program that cannot draw Excel's histogram is shown its picture
      Given a histogram of "Visits"
      When I export the document as xlsx
      Then the histogram's fallback in the file is the picture of the chart, not Excel's sentence

    @unit:web/tests/export-losses.test.ts
    Scenario: The export says that LibreOffice draws Excel's histogram and box chart as lines
      Given a histogram of "Visits" and a box chart of "Visits"
      When I export the document as xlsx
      Then the export says under "Parts of charts" that LibreOffice draws a histogram and a box chart of this file as lines

    Scenario: The bins Excel draws are claudia's
      Given a histogram of "Visits" with automatic bins
      When I export the document as xlsx
      Then the file holds the bin width claudia drew with

  @core
  Rule: A picture is the chart as the window draws it in light mode, at twice its size

    Scenario: The picture is sent by the window
      Given a heatmap of "Hours" and the app in dark mode
      When I export the document as ods
      Then the file holds a PNG of the heatmap at twice its size on the screen
      And the PNG has the light colours

    @unit:web/tests/export-losses.test.ts
    Scenario: The export says which charts became pictures
      Given a heatmap of "Hours" and a box chart of "Visits"
      When I export the document as ods
      Then the export says under "Parts of charts (2)" that a heatmap and a box chart are pictures in the file, and come back as pictures

    @unit:packages/claudia-server/tests/test_server_chart_pictures.py
    Scenario: A chart nobody looked at is drawn out of sight
      Given a heatmap of "Hours" on Sheet2, which this window has not shown
      When I export the document as ods
      Then the file holds its picture
      And Sheet2 was not shown

    Scenario: A chart on a slide goes in as a picture too
      Given a heatmap of "Hours" on a slide of the document
      When I export the document as ods
      Then the file holds its picture

    @unit:web/tests/export-losses.test.ts
    Scenario: The ods histogram does not follow the sheet
      Given a histogram of "Visits"
      When I export the document as ods
      Then the export says under "Parts of charts" that a histogram holds its own numbers in the file

    Scenario: An export with no window has no picture
      Given a heatmap of "Hours"
      When the document is exported as ods with no window open
      Then the file has no heatmap
      And the export reports it as a loss

  @core @unit:packages/claudia-computes-io/tests/test_kind_recordings.py
  Rule: Reading a file back gives the same kinds; a picture stays a picture

    @unit:packages/claudia-computes-io/tests/test_chart_pictures_in_files.py
    Scenario Outline: Read back
      Given a <kind> chart of <table> exported as <format>
      When I import the file
      Then the sheet has <what>

      Examples:
        | kind        | table    | format | what                                            |
        | "pie"       | "Share"  | xlsx   | a pie chart of "Share", Sales for Value         |
        | "pie"       | "Share"  | ods    | a pie chart of "Share", Sales for Value         |
        | "histogram" | "Visits" | xlsx   | a histogram of Minutes with the same bin width  |
        | "histogram" | "Visits" | ods    | no chart, and the import says so                |
        | "box"       | "Visits" | xlsx   | a box chart of Age by Region                    |
        | "box"       | "Visits" | ods    | a picture                                       |
        | "heatmap"   | "Hours"  | xlsx   | a picture                                       |
