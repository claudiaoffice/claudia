# An edit the server could not write to its disk (PERF-02, D2010, D2013)
Feature: Nothing is called saved before it is on the server's disk

  @core @app:composes
  Scenario: When the disk write fails, I am told my edit was not saved
    Given a new composes document "plan" in which I am Ann, an owner
    And I have written "kept" and it is saved
    When the server cannot write my next words to its disk
    And I type " lost"
    Then I am told that my last edit was not saved
    And the window connects again by itself and shows "kept" without " lost"
