# "Move to Sheet", the way back from a slide. Draft of 2026-12-03, waiting for the owner's review.
@draft
Feature: "Move to Sheet" in computes (E6.33, task #606 slice D, UX-119)
  As someone who builds charts in a workbook, I want to put a chart that is on a slide back beside its cells, so that
  I can try it on a slide without being stuck there. It is the counterpart of "Move to Slide" in `slides.feature`; the
  decisions are D1867 and D1868. A scenario tagged `@needs-decision` shows a proposal: its `Q<n>` is the question in
  `move-to-sheet.review.md`.

  Background:
    Given a new computes document "sales" in which I am Ann, an owner
    And Sheet1 has "Region" and "Amount" in A1 and B1, and East 300, West 120 and North 70 below them

  # ================================================================ the way back

  @core @firefox
  Rule: "Move to Sheet" puts a chart on a slide beside its source

    Background:
      Given I inserted a bar chart "Sales" of A1:B4 as a slide

    Scenario: The object menu of a chart on a slide offers it
      When I open the object menu of the chart
      Then it offers "Move to Sheet" and not "Move to Slide"

    # The key risk of UX-119: the way back loses the chart, its name or what it reads, or leaves an empty slide.
    @must-not-break:E6.33
    Scenario: The chart is beside its cells and is the chart it was
      When I choose "Move to Sheet" in the object menu of the chart
      Then Sheet1 is shown
      And the chart "Sales" floats on Sheet1 with its top left corner at D1, 480 wide and 300 high
      And the tabs read "Sheet1"
      When I change B2 to 150
      Then the bar of East in the chart "Sales" is 150 high

    Scenario: One undo puts the chart back on its slide
      Given there is a second sheet "Costs"
      And I made the chart half as wide on the slide
      When I choose "Move to Sheet" in the object menu of the chart
      And I undo
      Then the tabs read "Sheet1", "Slide 1", "Costs"
      And the slide "Slide 1" shows the chart at the place and in the size it had
      And Sheet1 has no chart

    @needs-decision
    Scenario: After the move the chart is selected
      # Q6
      When I choose "Move to Sheet" in the object menu of the chart
      Then the chart is in view and selected
      When I press Delete
      Then Sheet1 has no chart

    @extended
    Scenario: The history has one line for it
      # Q9: the words
      When I choose "Move to Sheet" in the object menu of the chart
      Then the history shows one entry more, "Move to sheet"

    @extended
    Scenario: Redo moves it again
      When I choose "Move to Sheet" in the object menu of the chart
      And I undo and redo
      Then the chart "Sales" floats on Sheet1 with its top left corner at D1, 480 wide and 300 high
      And the tabs read "Sheet1"

    @extended
    Scenario: The description and the style of the chart stay
      Given the chart has the description "Sales by region" and a style I chose
      When I choose "Move to Sheet" in the object menu of the chart
      Then the chart still has that description and that style

    @extended
    Scenario: A reference in the chat still leads to the chart
      Given I referenced the chart in the chat
      When I choose "Move to Sheet" in the object menu of the chart
      And I follow the reference
      Then Sheet1 is shown and the chart is pointed at

    @extended
    Scenario: It is still there after the page is loaded again
      When I choose "Move to Sheet" in the object menu of the chart
      And I load the page again
      Then the chart "Sales" floats on Sheet1 with its top left corner at D1, 480 wide and 300 high

    @extended
    Scenario: There and back again does not remember the old place
      Given a bar chart "Costs" of A1:B4 floats on Sheet1 at F10, 200 wide and 150 high
      When I choose "Move to Slide" and then "Move to Sheet" in the object menu of the chart "Costs"
      Then the chart "Costs" floats on Sheet1 with its top left corner at D1, 480 wide and 300 high

  # ================================================================ which sheet, which place

  @core
  Rule: The sheet is the one its source is on

    Scenario: The slide stands elsewhere among the tabs
      Given there is a second sheet "Costs"
      And I inserted a bar chart "Sales" of A1:B4 of Sheet1 as a slide after "Costs"
      When I choose "Move to Sheet" in the object menu of the chart
      Then Sheet1 is shown, with the chart "Sales" at D1

    Scenario: It is level with the first row of the source
      Given Sheet1 also has numbers in C6:E9
      And I inserted a bar chart "Plan" of C6:E9 as a slide
      When I choose "Move to Sheet" in the object menu of the chart
      Then the chart "Plan" floats on Sheet1 with its top left corner at G6

    Scenario: The source is a table that has grown
      Given A1:B4 is the table "Regions", which grows
      And I inserted a bar chart "Sales" of "Regions" as a slide
      And I typed South and 90 in the row below the table
      When I choose "Move to Sheet" in the object menu of the chart
      Then the chart "Sales" floats on Sheet1 with its top left corner at D1
      And the chart shows a bar for South

    Scenario: The source is the result of a query
      Given there is a second sheet "Costs" with the result "Top" of a SQL query in B3:D8
      And I inserted a bar chart "Best" of "Top" as a slide
      When I choose "Move to Sheet" in the object menu of the chart
      Then "Costs" is shown, with the chart "Best" at F3

    @extended @needs-decision
    Scenario: The query has no result at the moment
      # Q3: the cell the query is in stands for its result
      Given there is a second sheet "Costs" with the result "Top" of a SQL query in B3:D8
      And I inserted a bar chart "Best" of "Top" as a slide
      And the query in B3 now fails
      When I choose "Move to Sheet" in the object menu of the chart
      Then "Costs" is shown, with the chart "Best" at D3

    @extended
    Scenario: The chart once floated on a sheet other than that of its source
      Given there is a second sheet "Costs"
      And a bar chart "Plan" of A1:B4 of Sheet1 floats on "Costs"
      When I choose "Move to Slide" and then "Move to Sheet" in the object menu of the chart
      Then Sheet1 is shown, with the chart "Plan" at D1

  @extended
  Rule: When its source is gone, the sheet is the nearest to the left of the slide

    Background:
      Given A1:B4 is the table "Regions"
      And there is a second sheet "Costs" with numbers in A1:C5

    Scenario: The name the chart reads was deleted
      Given I inserted a bar chart "Sales" of "Regions" as a slide after "Costs"
      And I deleted the name "Regions"
      When I choose "Move to Sheet" in the object menu of the chart
      Then "Costs" is shown, with the chart "Sales" on it, 480 wide and 300 high
      And the chart is empty, as it was on the slide

    Scenario: Slides in between do not count
      Given I inserted a bar chart "Sales" of "Regions" as a slide after "Costs"
      And I inserted a bar chart "Other" of A1:B4 as a slide after "Costs"
      And I deleted the name "Regions"
      When I choose "Move to Sheet" in the object menu of the chart "Sales"
      Then "Costs" is shown, with the chart "Sales" on it

    @needs-decision
    Scenario: The sheet has cells
      # Q2: one empty column to the right of what is written there, in the first row
      Given I inserted a bar chart "Sales" of "Regions" as a slide after "Costs"
      And I deleted the name "Regions"
      When I choose "Move to Sheet" in the object menu of the chart
      Then the chart "Sales" floats on "Costs" with its top left corner at E1

    @needs-decision
    Scenario: The sheet is empty
      # Q2
      Given there is a third sheet "Notes" with nothing on it
      And I inserted a bar chart "Sales" of "Regions" as a slide after "Notes"
      And I deleted the name "Regions"
      When I choose "Move to Sheet" in the object menu of the chart
      Then "Notes" is shown, with the chart "Sales" at A1

    @needs-decision
    Scenario: No sheet stands to the left
      # Q1: the nearest to the right
      Given the tabs read "Slide 1", "Sheet1", and the name that the chart on "Slide 1" reads is gone
      When I choose "Move to Sheet" in the object menu of the chart
      Then Sheet1 is shown, with the chart on it

    @needs-decision
    Scenario: The workbook has no sheet
      # Q1
      Given the only tab is a slide with a chart whose source is gone
      When I open the object menu of the chart
      Then "Move to Sheet" is greyed and says "This workbook has no sheet."

  @extended @needs-decision
  Rule: The chart can be seen where it lands

    Scenario: No room to the right of the source
      # Q4: below the source, one empty row down, as far to the left as the whole chart needs
      Given Sheet1 also has numbers in ZX1:ZZ4, its last three columns
      And I inserted a bar chart "Edge" of ZX1:ZZ4 as a slide
      When I choose "Move to Sheet" in the object menu of the chart
      Then the chart "Edge" floats on Sheet1 with its top left corner at ZV6, and all of it can be seen

    Scenario: Cells are written where it lands
      # Q5: it floats over them, as an inserted chart does
      Given D1:H3 of Sheet1 has numbers
      And I inserted a bar chart "Sales" of A1:B4 as a slide
      When I choose "Move to Sheet" in the object menu of the chart
      Then the chart "Sales" floats on Sheet1 with its top left corner at D1, over the cells
      And D1:H3 still has its numbers

    Scenario: A second chart of the same cells does not hide the first
      # Q5: an object at exactly that cell is stepped past, one row down and one column to the right
      Given I inserted the bar charts "Sales" and "More sales" of A1:B4, each as a slide
      When I choose "Move to Sheet" for "Sales", then for "More sales"
      Then "Sales" is at D1 and "More sales" is at E2, in front of it

  # ================================================================ the slide it leaves

  @core
  Rule: A slide that is left empty goes; another one stays

    Scenario: A slide with a text box stays
      Given I inserted a bar chart "Sales" of A1:B4 as a slide
      And I added a text box saying "East leads" to the slide
      When I choose "Move to Sheet" in the object menu of the chart
      Then Sheet1 is shown, with the chart "Sales" at D1
      And the tabs read "Sheet1", "Slide 1"
      And the slide "Slide 1" shows only the text box "East leads"

    @extended
    Scenario: A slide with a second chart stays
      Given the slide "Slide 1" has the charts "Sales" and "More sales" of A1:B4
      When I choose "Move to Sheet" in the object menu of "Sales"
      Then the slide "Slide 1" shows only "More sales"

    @extended
    Scenario: Undo puts the chart back between what lies over and under it
      Given on the slide "Slide 1" the chart "Sales" lies over a rectangle and under a text box
      When I choose "Move to Sheet" in the object menu of the chart
      And I undo
      Then the chart lies over the rectangle and under the text box

  # ================================================================ where it fits

  @extended
  Rule: The menu shows it only where it fits

    Scenario: A chart on a sheet
      Given a bar chart "Sales" of A1:B4 floats on Sheet1
      When I open the object menu of the chart
      Then it offers "Move to Slide" and not "Move to Sheet"

    Scenario: A text box, a shape and a picture on a slide
      Given I inserted a bar chart "Sales" of A1:B4 as a slide
      And I added a text box, a rectangle and a picture to the slide
      Then the object menu of none of the three offers "Move to Sheet"

    Scenario: From the keyboard
      Given I inserted a bar chart "Sales" of A1:B4 as a slide
      When I select the chart, open its menu and choose "Move to Sheet", using the keyboard alone
      Then Sheet1 is shown, with the chart "Sales" at D1

    @two-users
    Scenario: A viewer cannot move a chart
      Given I inserted a bar chart "Sales" of A1:B4 as a slide
      And Vera, a viewer, has the document open
      When Vera opens the object menu of the chart
      Then it holds only the greyed line "You can only look at this document."

  # ================================================================ with colleagues

  @extended @two-users
  Rule: Colleagues see it, and undo never takes their work away

    Background:
      Given I inserted a bar chart "Sales" of A1:B4 as a slide
      And Ben, an editor, has the document open

    Scenario: A colleague on the slide sees the tab before it
      Given Ben has the slide "Slide 1" shown
      When I choose "Move to Sheet" in the object menu of the chart
      Then Ben's tabs read "Sheet1", and Sheet1 is shown to him with the chart

    Scenario: A colleague on another tab stays there
      Given there is a second sheet "Costs", and Ben has it shown
      When I choose "Move to Sheet" in the object menu of the chart
      Then "Costs" is still shown to Ben

    Scenario: A colleague holds the chart
      Given Ben has selected the chart
      When I choose "Move to Sheet" in the object menu of the chart
      Then I am told that Ben holds it, and the chart is still on the slide

    Scenario: A colleague has since moved the chart
      When I choose "Move to Sheet" in the object menu of the chart
      And Ben drags the chart to F10 and lets it go
      And I undo
      Then I am told that Ben changed it after me, and the chart is at F10

    @needs-decision
    Scenario: A colleague has since made a slide of the same name
      # Q7
      When I choose "Move to Sheet" in the object menu of the chart
      And Ben inserts a chart "Other" as a slide, which is called "Slide 1"
      And I undo
      Then I am told that there is already a slide called "Slide 1", and the chart is still on Sheet1

    @needs-decision
    Scenario: A colleague has since emptied the slide that stayed
      # Q7
      Given I added a text box saying "Note" to the slide
      When I choose "Move to Sheet" in the object menu of the chart
      And Ben deletes the text box "Note", and "Slide 1" goes
      And I undo
      Then I am told in words that the slide is gone, and the chart is still on Sheet1
