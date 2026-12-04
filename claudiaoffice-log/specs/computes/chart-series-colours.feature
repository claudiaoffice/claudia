# The colours of a chart's series, taken from the cells that name them. Accepted by the owner on 2026-12-04 (D1878, D1879, D1886 to D1888).
Feature: Series colours from name cells (E6.33, task #606, slice C)
  As someone who colours the header of a column, I want a chart of that column to draw it in the same colour, so that
  the sheet is the legend of its charts and nothing about colours is stored anywhere else. The cases are drawn in
  `notes/mockups/computes-name-cell-colours.svg` and `computes-ten-series.svg`; the rule is D1878 with D1879, the marks
  D1888, the screen, the files and the panel D1886, the menu D1887. The eight colours by position are D1864's:
  teal #13917F, iris #5B4BC4, rose #D6477A, apricot #C97A33, then brick, blue, olive and plum.

  Background:
    Given a new computes document "sales" in which I am Ann, an owner
    And Sheet1 has "Region", "Revenue", "Cost" and "Profit" in A1 to D1
    And below them East, 300, 200, 100 and West, 180, 120, 60
    And A1:D3 is the table "Sales", and A1:D1 have the built-in style "Header"
    And I added the style "Money in" with the background green #2E7D32
    And I added the style "Money out" with the background red #C62828

  # ================================================================ the rule

  @core
  Rule: A series takes the background of its name cell when that style is its own

    @firefox @must-not-break:E6.33
    Scenario: Two names with styles of their own
      Given B1 has "Money in" and C1 has "Money out"
      When I insert a bar chart of "Sales"
      Then Revenue is green #2E7D32, Cost is red #C62828 and Profit is teal
      And the legend shows the same three colours

    Scenario: An ordinary header row colours nothing
      When I insert a bar chart of "Sales"
      Then Revenue is teal, Cost is iris and Profit is rose
      And the panel says nothing about colours

    @unit:packages/claudia-computes/tests/test_chart_series_colours.py
    Scenario: A style I added on the whole header row colours nothing
      # every name shares it, so it tells nothing apart
      Given I added the style "My header" with the background apricot #C97A33
      And row 1 has "My header"
      When I insert a bar chart of "Sales"
      Then Revenue is teal, Cost is iris and Profit is rose

    @unit:packages/claudia-computes/tests/test_chart_series_colours.py
    Scenario: Two names that share a style get colours by position
      Given B1 and D1 have "Money in", and C1 has "Money out"
      When I insert a bar chart of "Sales"
      Then Revenue is teal, Cost is red #C62828 and Profit is iris

    @unit:packages/claudia-computes/tests/test_chart_series_colours.py
    Scenario: A name's colour that is one of the eight is not given to another series
      Given I added the style "Ours" with the background teal #13917F
      And C1 has "Ours"
      When I insert a bar chart of "Sales"
      Then Revenue is iris, Cost is teal and Profit is rose

    @extended
    @unit:packages/claudia-computes/tests/test_chart_series_colours.py
    Scenario: A colour near one of the eight takes nothing away
      Given I added the style "Almost teal" with the background #13917E
      And C1 has "Almost teal"
      When I insert a bar chart of "Sales"
      Then Revenue is teal, Cost is #13917E and Profit is iris

    @unit:packages/claudia-computes/tests/test_chart_series_colours.py
    Scenario: Only the name cell decides
      Given B2 and B3 have "Money out", and B1 has only the built-in "Header"
      When I insert a bar chart of "Sales"
      Then Revenue is teal

    @extended
    @unit:packages/claudia-computes/tests/test_chart_series_colours.py
    Scenario: A style without a background colours nothing
      Given I added the style "Bold name", which is bold and sets no background
      And B1 has "Bold name"
      When I insert a bar chart of "Sales"
      Then Revenue is teal, Cost is iris and Profit is rose

    @unit:packages/claudia-computes/tests/test_chart_series_colours.py
    Scenario: A built-in style never counts, not even alone
      # Input has the background highlight at 14 percent
      Given B1 has the built-in style "Input"
      When I insert a bar chart of "Sales"
      Then Revenue is teal, Cost is iris and Profit is rose

    @extended
    @unit:packages/claudia-computes/tests/test_chart_series_colours.py
    Scenario: A name taken out of the chart shares its style no more
      Given B1 and D1 have "Money in"
      And I inserted a bar chart of "Sales"
      When I take Profit out of the chart's Value
      Then Revenue is green #2E7D32 and Cost is teal

  # ================================================================ which backgrounds count

  @core
  Rule: Every style a person, a template or a file brought counts, with the background the cell shows

    Scenario: A fill I give by hand counts
      # the cell gets a style to name, based on Header
      When I give C1 the background red #C62828 by hand
      And I insert a bar chart of "Sales"
      Then Cost is red #C62828

    @unit:packages/claudia-computes/tests/test_chart_series_colours.py
    Scenario: A background the style takes from its parent counts
      Given I added the style "Money in, bold", based on "Money in", which sets only bold
      And B1 has "Money in, bold"
      When I insert a bar chart of "Sales"
      Then Revenue is green #2E7D32

    @unit:packages/claudia-computes/tests/test_chart_series_colours.py
    Scenario: A palette colour counts at full strength
      # accent is iris #5B4BC4 in a new document, so iris is taken
      Given I added the style "Ours" with the background of the palette colour accent at 14 percent
      And B1 has "Ours"
      When I insert a bar chart of "Sales"
      Then Revenue is iris #5B4BC4 at full strength, Cost is teal and Profit is rose

    Scenario: A changed palette colour recolours the chart
      Given B1 has a style I added with the background of the palette colour accent
      And I inserted a bar chart of "Sales"
      When I change the palette colour accent to blue #2A78D6
      Then Revenue is blue #2A78D6, Cost is teal and Profit is iris

    @extended
    @unit:packages/claudia-computes/tests/test_chart_series_colours.py
    Scenario: A template's style counts
      Given the workbook has the template style "Target" with the background green #2E7D32
      And B1 has "Target"
      When I insert a bar chart of "Sales"
      Then Revenue is green #2E7D32

    @extended
    @unit:packages/claudia-computes/tests/test_chart_series_colours.py
    Scenario: A background that cannot be seen colours nothing
      Given I added the style "Clear" whose background is transparent
      And B1 has "Clear"
      When I insert a bar chart of "Sales"
      Then Revenue is teal

    @extended
    @unit:packages/claudia-computes/tests/test_chart_series_colours.py
    Scenario: A white background colours nothing
      Given I added the style "White" with the background white #FFFFFF
      And B1 has "White"
      When I insert a bar chart of "Sales"
      Then Revenue is teal and the panel says nothing about colours

    @extended
    @io:packages/claudia-computes-io/tests/test_chart_series_colours_in_files.py
    Scenario Outline: The fills of an opened file count as styles
      Given a <format> file whose B1 is filled green #2E7D32 and C1 red #C62828, and whose A1 and D1 are not filled
      When I open it and insert a bar chart of A1:D3
      Then Revenue is green #2E7D32, Cost is red #C62828 and Profit is teal

      Examples:
        | format |
        | xlsx   |
        | ods    |

    @extended
    @io:packages/claudia-computes-io/tests/test_chart_series_colours_in_files.py
    Scenario: A file's header row filled all in one colour colours nothing
      Given an xlsx file whose A1:D1 are all filled grey #D9D9D9
      When I open it and insert a bar chart of A1:D3
      Then Revenue is teal, Cost is iris and Profit is rose

  # ================================================================ where the name cell is

  @extended
  Rule: The name cell is the header of a column, or the first cell of a row

    @unit:packages/claudia-computes/tests/test_chart_series_colours.py
    Scenario: With series in rows, the first cell of the row
      Given A2 has "Money in"
      When I insert a bar chart of "Sales" with series in rows
      Then East is green #2E7D32 and West is teal

    @unit:packages/claudia-computes/tests/test_chart_series_colours.py
    Scenario: Without a header row there is no name cell
      Given B1 has "Money in"
      When I insert a bar chart of B2:D3 without a header row
      Then the first series is teal

    @unit:packages/claudia-computes/tests/test_chart_series_colours.py
    Scenario: In a SQL() result it is the cell at that place, as seen
      Given F1 holds =SQL("SELECT Region, Revenue, Cost FROM Sales") and G1 has "Money in"
      And I inserted a bar chart of the result in F1
      When I change the query to "SELECT Region, Cost, Revenue FROM Sales"
      Then Cost is green #2E7D32 and Revenue is teal

    @unit:packages/claudia-computes/tests/test_chart_series_colours.py
    Scenario: The series of Split by are coloured by position
      Given F1:H5 is the table "Orders" with Month, Region and Amount
      And below them Jan East 300; Jan West 100; Feb East 120; and Feb West 200
      And G2 has "Money in"
      When I insert a line chart of "Orders" with Value Amount, split by Region
      Then East is teal and West is iris

  # ================================================================ two styles with one background

  @core
  Rule: The later of two series with the same background is marked, and the panel says so

    @unit:packages/claudia-computes/tests/test_chart_series_colours.py
    Scenario Outline: What each kind draws
      # scatter's series are Cost and Profit over Revenue; slice B's "two lines of the same colour" is this outline
      Given I added the style "Income" with the background green #2E7D32
      And C1 has "Money in" and D1 has "Income"
      When I insert a <kind> chart of "Sales"
      Then Cost and Profit are green #2E7D32
      And Profit is <marked> and Cost is not
      And the panel says "Profit has the same colour as Cost and is <marked>."

      Examples:
        | kind    | marked                 |
        | bar     | hatched                |
        | line    | dashed                 |
        | area    | hatched                |
        | scatter | drawn in another shape |

    @extended
    @unit:packages/claudia-computes/tests/test_chart_series_colours.py
    Scenario: Three series with one background are told apart from each other too
      Given B1, C1 and D1 have three styles I added, each with the background green #2E7D32
      When I insert a line chart of "Sales"
      Then Revenue is solid, Cost is dashed and Profit is dotted

    @unit:packages/claudia-computes/tests/test_chart_series_colours.py
    Scenario: A style that changes away from the same background ends the mark
      Given C1 has "Money in", D1 has "Income", both green, and I inserted a bar chart of "Sales"
      When I change the background of "Income" to red #C62828
      Then Profit is red #C62828 and not hatched
      And the panel says nothing about colours

  # ================================================================ hard to see

  @core
  Rule: A colour with a contrast under 3 to white is drawn as chosen, with a dark outline, and the panel says so

    @unit:packages/claudia-computes/tests/test_chart_series_colours.py
    Scenario Outline: What each kind draws
      Given I added the style "Sunny" with the background light yellow #FFF59D
      And C1 has "Sunny"
      When I insert a <kind> chart of "Sales"
      Then Cost is light yellow #FFF59D and <outlined>
      And the panel says "Cost is hard to see on white."

      Examples:
        | kind    | outlined                           |
        | bar     | its bars have a dark outline       |
        | line    | its line has a dark edge each side |
        | area    | its area has a dark top edge       |
        | scatter | its points have a dark outline     |

    @extended
    @unit:packages/claudia-computes/tests/test_chart_series_colours.py
    Scenario: A palette colour can be hard to see as well
      # highlight is #F2A057 in a new document, contrast 2.1
      Given C1 has a style I added with the background of the palette colour highlight
      When I insert a bar chart of "Sales"
      Then Cost is #F2A057 with a dark outline
      And the panel says "Cost is hard to see on white."

    @extended
    @unit:packages/claudia-computes/tests/test_chart_series_colours.py
    Scenario: A contrast of 3 or more needs nothing
      # apricot's contrast is 3.3
      Given C1 has a style I added with the background apricot #C97A33
      When I insert a bar chart of "Sales"
      Then Cost has no outline and the panel says nothing about colours

    @extended
    Scenario: The style stays as it is in dark mode
      Given C1 has "Sunny" and I inserted a bar chart of "Sales"
      When I switch the app to dark mode
      Then the chart is drawn as in light mode, on white
      And "Sunny" still has the background #FFF59D

  # ================================================================ more than eight series

  @extended
  Rule: Patterns begin when the eight colours run out

    @unit:packages/claudia-computes/tests/test_chart_series_colours.py
    Scenario: Two names of ten have colours of their own
      Given a table of ten series whose third and fifth names have "Money in" and "Money out"
      When I insert a bar chart of it
      Then the third is green #2E7D32 and the fifth is red #C62828
      And the other eight have the eight colours, none of them hatched

    @unit:packages/claudia-computes/tests/test_chart_series_colours.py
    Scenario Outline: The ninth series by position is marked as each kind marks
      # the same marks as two series of one background (D1888)
      Given a table of nine series and no name with a style of its own
      When I insert a <kind> chart of it
      Then the ninth is teal and <marked>

      Examples:
        | kind    | marked                 |
        | bar     | hatched                |
        | line    | dashed                 |
        | area    | hatched                |
        | scatter | drawn in another shape |

  # ================================================================ at once, everywhere

  @core
  Rule: A change of a style or of a name cell's style recolours every chart at once, in every window

    @firefox
    Scenario: Changing a style's background
      Given B1 has "Money in" and I inserted a bar chart of "Sales"
      When I change the background of "Money in" to blue #1565C0
      Then Revenue is blue #1565C0 without my doing anything else

    @two-users
    Scenario: Another person gives a name cell a style
      Given Bob has "sales" open as an editor, and I inserted a bar chart of "Sales"
      When Bob gives C1 the style "Money out"
      Then in my window Cost is red #C62828 at once

   
    Scenario: The preview in the open panel follows too
      Given the chart panel is open on "Sales"
      When I give B1 the style "Money in"
      Then the preview shows Revenue green #2E7D32

    Scenario: Undo gives the colour back
      Given I inserted a bar chart of "Sales"
      And I gave B1 the style "Money in"
      When I undo
      Then Revenue is teal again

    @extended
    @unit:packages/claudia-server/tests/test_server_chart_series_colours.py
    Scenario Outline: A style deleted while a name cell has it
      Given B1 has "Money in" and I inserted a bar chart of "Sales"
      When I delete "Money in" and choose to <how>
      Then Revenue is <colour>

      Examples:
        | how                                       | colour                                             |
        | assign "Body text" in its place           | teal, as a built-in style colours nothing          |
        | assign "Money out" in its place           | red #C62828                                        |
        | build it on "Body text" and keep its look | green #2E7D32, from the stand-in "Money in (kept)"  |

    @extended
    Scenario: A chart on a slide follows its name cells as well
      Given I inserted a bar chart of "Sales" on a new slide
      When I give B1 the style "Money in"
      Then on the slide Revenue is green #2E7D32

  # ================================================================ apply the style a header names

  @core
  Rule: While a cell's text is the name of a style a person added, its menu offers to apply that style first

    Scenario: A header named like a style
      Given I added the style "Revenue" with the background green #2E7D32
      When I right-click B1
      Then the first entry of the menu is "Apply style “Revenue”"
      When I choose it
      Then B1 has the style "Revenue" and the history says "Apply style “Revenue”"

    Scenario: The chart takes the colour
      Given I added the style "Revenue" with the background green #2E7D32
      And I inserted a bar chart of "Sales"
      When I right-click B1 and choose "Apply style “Revenue”"
      Then Revenue is green #2E7D32

    @extended
    Scenario: Not for a built-in style
      Given E1 says "Header"
      When I right-click E1
      Then the menu has no entry "Apply style “Header”"

    @extended
    Scenario: Not when the cell has the style already
      Given I added the style "Revenue" and B1 has it
      When I right-click B1
      Then the menu has no entry "Apply style “Revenue”"

    @extended
    Scenario: Case and spaces are compared as for style names
      Given I added the style "Revenue"
      And E1 says "  revenue "
      When I right-click E1
      Then the first entry of the menu is "Apply style “Revenue”"

    @extended
    Scenario: A viewer is not offered it
      Given I added the style "Revenue"
      And I am a viewer of "sales"
      When I right-click B1
      Then the menu has no entry "Apply style “Revenue”"

    @extended
    Scenario: In German
      Given the app speaks German, and I added the style "Umsatz"
      And E1 says "Umsatz"
      When I right-click E1
      Then the first entry of the menu is "Stil „Umsatz“ anwenden"

    @extended
    Scenario: A cell of a SQL() result
      Given I added the style "Revenue"
      And F1 holds =SQL("SELECT Region, Revenue FROM Sales")
      When I right-click G1
      Then the first entry of the menu is "Apply style “Revenue”"

  # ================================================================ files and print

  @extended
  Rule: A file gets the colours as drawn; read back, they come from the cells again

    @io:packages/claudia-computes-io/tests/test_chart_series_colours_in_files.py
    Scenario Outline: The colours go into the file
      Given B1 has "Money in", C1 has "Money out" and I inserted a bar chart of "Sales"
      When I export to <format>
      Then the file's series are green #2E7D32, red #C62828 and teal

      Examples:
        | format |
        | xlsx   |
        | ods    |

    @io:packages/claudia-computes-io/tests/test_chart_series_colours_in_files.py
    Scenario Outline: The marks and outlines go into the file
      Given <cells> and I inserted a <kind> chart of "Sales"
      When I export to <format>
      Then in the file <what>

      Examples:
        | cells                                         | kind | format | what                            |
        | C1 has "Money in" and D1 "Income", both green | bar  | xlsx   | Profit is hatched               |
        | C1 has "Money in" and D1 "Income", both green | line | ods    | Profit is dashed                |
        | C1 has "Sunny"                                | bar  | ods    | Cost's bars have a dark outline |
        | C1 has "Sunny"                                | line | xlsx   | Cost's line has a dark edge     |

    @io:packages/claudia-computes-io/tests/test_chart_series_colours_in_files.py
    Scenario Outline: Read back, the cells decide and the file's colours are no loss
      Given a <format> file with a chart claudia wrote, whose series were saved purple
      And its B1 is filled green #2E7D32
      When I open it
      Then Revenue is green #2E7D32, Cost is teal and Profit is iris
      And nothing is reported lost

      Examples:
        | format |
        | xlsx   |
        | ods    |

   
    Scenario: Printed as on the screen
      Given C1 has "Sunny", D1 has "Money in", and I inserted a bar chart of "Sales"
      When I open the print preview
      Then Cost is light yellow with a dark outline and Profit is green #2E7D32
