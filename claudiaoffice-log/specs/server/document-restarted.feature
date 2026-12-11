# A document whose process on the server died (E3.15, D1886; the owner's Q6 and Q8 of #708)
Feature: A document that crashes on the server comes back by itself

  @core @app:composes
  Scenario: When the document's process dies, the window connects again and keeps what was saved
    Given a new composes document "plan" in which I am Ann, an owner
    And I have written "kept" and it is saved
    When the document's process on the server dies
    Then I am told that the document was restarted
    And the window connects again by itself and shows "kept"
