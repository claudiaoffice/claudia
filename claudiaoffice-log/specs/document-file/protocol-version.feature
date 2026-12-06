# A page and its server that speak different protocol versions (D2162, D2163, E3.2). There is no backward
# compatibility yet: a server lets in only a client that names its own version.
@draft
Feature: A page that does not speak its server's protocol version is told to reload

  @extended @unit:web/tests/protocol-version.test.ts @unit:packages/claudia-server/tests/test_server_protocol_version.py
  Scenario: A page whose protocol version the server does not speak is not let in
    Given the server has been updated to a newer protocol version than my page speaks
    When my page tries to open the document
    Then I am told "This page is too old or too new for the server. Reload it."
    And the page stops trying to connect
    And my password was not looked at, and the try does not count as a wrong one

  @extended @unit:web/tests/protocol-version.test.ts
  Scenario: A page kept open across an update of its server is told to reload when it connects again
    Given I have a document open
    And the server has been updated to a newer protocol version
    When my page loses its connection and connects again
    Then I am told "This page is too old or too new for the server. Reload it."
    And the page stops trying to connect

  @extended @unit:packages/claudia-server/tests/test_server_protocol_version.py
  Scenario: A client that does not say its protocol version is not let in
    Given a client that sends no protocol version in its hello
    When it opens the document with the right password
    Then it is refused as a client of another protocol version
