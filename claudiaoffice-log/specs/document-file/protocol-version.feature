# A page and its server that speak different protocol versions (D1961, E3.2)
@draft
Feature: A page that does not match its server says so, and asks to be reloaded

  @extended @unit:web/tests/protocol-version.test.ts
  Scenario: A page kept open across an update of its server is told once to reload
    Given I have a document open
    And the server has been updated to a newer protocol version that still lets my page in
    When my page connects again
    Then I am told "This page does not match its server. Reload it to keep working."
    And I can go on working in the document
    When my page loses its connection and connects again
    Then I am not told a second time

  @extended @unit:web/tests/protocol-version.test.ts @unit:packages/claudia-server/tests/test_server_protocol_version.py
  Scenario: A page whose protocol version the server no longer speaks is let in no more
    Given the server no longer speaks the protocol version of my page
    When my page tries to open the document
    Then I am told "This page is too old or too new for the server. Reload it."
    And the page stops trying to connect
    And my password was not looked at, and the try does not count as a wrong one

  @extended @unit:packages/claudia-server/tests/test_server_protocol_version.py
  Scenario: A client that does not say its protocol version is let in as a current one
    Given a client that sends no protocol version in its hello
    When it opens the document with the right password
    Then the document is open
