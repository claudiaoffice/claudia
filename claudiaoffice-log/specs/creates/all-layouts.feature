# All layouts…: the layouts of a deck listed, renamed, ordered, hidden and deleted (E10.26; the design is in
# notes/creates-templates-architecture.md, mocks I and J in notes/mockups/creates-layouts-edit-and-manage.svg).
# Taken out of layouts.feature on 2026-12-05 so that E10.5's scenarios could be approved on their own.
@draft
Feature: All layouts… lists the layouts of a presentation and keeps them tidy

  @extended @app:creates
  Scenario: A layout I named stays when no slide follows it
    Given a layout "Wide list" that I named and that no slide follows
    Then it is still in the list of layouts, and I can hide it or delete it

  @core @app:creates
  Scenario: All layouts… lists, renames, orders, hides and deletes layouts
    Given a presentation with several layouts
    When I choose Format ▸ Layout ▸ All layouts…
    Then I can rename a layout, move it up or down, hide it and delete it
    And a hidden layout is no longer offered when I choose a layout for a slide
    And a layout that comes with Claudia can only be hidden

  @core @app:creates
  Scenario: Deleting a layout that slides follow asks where they go
    Given two slides on "Wide list", the first with text in its left list
    When I delete "Wide list" and choose "Two lists" as the layout for its slides
    Then both slides follow "Two lists", boxes with the same purpose follow it and the others stay as free boxes where they were

  @extended @app:creates
  Scenario: A presentation can have no slides, and I can still work on its layouts
    Given a presentation with one slide
    When I delete the slide
    Then Format ▸ Layout ▸ All layouts… still works
    And Insert ▸ New slide puts a new slide on the first visible layout
