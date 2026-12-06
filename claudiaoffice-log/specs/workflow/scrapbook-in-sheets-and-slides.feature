# Pinning and sharing a note in computes and creates (E16.7)
@draft
Feature: My notes are pinned to cells and slides, and shared into them
  In computes a note is pinned to the cells selected, in creates to the object selected or the slide on show
  (D1108). Go takes me there; a place that is gone is shown as lost and kept. Sharing a note puts a copy where I am,
  as my own edit (D1923). The questions this draft raises are in scrapbook-in-sheets-and-slides.review.md.

  # --- computes ----------------------------------------------------------------------------------------------------

  @core @app:computes
  Scenario: I pin a note to the cells I selected
    Given a new computes document in which I am Ann, an owner
    And I have jotted "Tariff rises 3 %/yr: source?"
    And the note is selected in the scrapbook
    When I select B2 to C4 and press Alt+P
    Then the note's card shows its place as "Sheet1!B2:C4"

  @extended @app:computes
  Scenario: Go shows the sheet and selects the cells
    Given a new computes document in which I am Ann, an owner, with two sheets
    And my note "Check the tariffs" is pinned to D2 to D9 of the second sheet
    And the first sheet is on show
    When I open the note and press Go beside its place
    Then the second sheet is on show with D2 to D9 selected

  @extended @app:computes
  Scenario: A place on a sheet that is gone is shown as lost and kept
    Given a new computes document in which I am Ann, an owner, with two sheets
    And my note "Check the tariffs" is pinned to D2 to D9 of the second sheet
    When I remove the second sheet
    And I open the note
    Then its place says it is lost
    And the note is still there

  @core @app:computes
  Scenario: I share a note into the cell I selected
    Given a new computes document in which I am Ann, an owner
    And I have jotted a note of the two lines "2024" and "2025"
    And B2 is selected
    When I open the note and choose Share into document
    Then B2 holds "2024" and B3 holds "2025"
    And the history shows it as my edit

  # --- creates -----------------------------------------------------------------------------------------------------

  @core @app:creates
  Scenario: I pin a note to the object I selected, or to the slide
    Given a new creates document in which I am Ann, an owner, with a text box on the first slide
    And I have jotted "Say it before the chart"
    And the note is selected in the scrapbook
    When I select the text box and press Alt+P
    Then the note's card shows its place as the text box on slide 1
    When I select nothing on the slide and press Alt+P
    Then the note's card shows a second place, slide 1

  @extended @app:creates
  Scenario: Go shows the slide and selects the object
    Given a new creates document in which I am Ann, an owner, with a text box on the second slide
    And my note "Say it before the chart" is pinned to that text box
    And the first slide is on show
    When I open the note and press Go beside its place
    Then the second slide is on show with the text box selected

  @extended @app:creates
  Scenario: A place on an object that is gone is shown as lost and kept
    Given a new creates document in which I am Ann, an owner, with a text box on the first slide
    And my note "Say it before the chart" is pinned to that text box
    When I delete the text box
    And I open the note
    Then its place says it is lost
    And the note is still there

  @core @app:creates
  Scenario: I share a note onto the slide on show
    Given a new creates document in which I am Ann, an owner
    And I have jotted "Say it before the chart"
    When I open the note and choose Share into document
    Then the slide on show has a new text box that says "Say it before the chart"
    And the history shows it as my edit
