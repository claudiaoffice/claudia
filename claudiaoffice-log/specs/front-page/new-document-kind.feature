# The kind of a new document on the front page of a server of all three apps, when the address names an app (owner,
# 2026-11-29: `./start.sh composes` opens `?app=composes`, and a person who asked for composes should not have to say
# so again). D443 has the page ask for the kind every time; D1681 lets the address answer it in advance.
# Written together with the change, for the owner's review. Tested in the page's own code: the address is read by
# `appOfAddress`; the radio that shows the kind is the page's `newApp`, and the browser scripts open each app by its
# address and create a document without choosing a kind (web/e2e/*.cjs).
Feature: A browser tab opened for one app starts new documents of that app

  @core @must-not-break:E3.12 @unit:web/tests/open.test.ts @e2e:composes.cjs
  Scenario Outline: I open the page for one app and start a new document
    Given a server runs claudia composes, claudia computes and claudia creates
    And I open its address for claudia <app>
    When I fill in a name, my name and a password, and choose Create document
    Then the new document is a <kind>

    Examples:
      | app      | kind         |
      | composes | text         |
      | computes | spreadsheet  |
      | creates  | presentation |

  @extended @unit:web/tests/open.test.ts
  Scenario: I can still choose another kind
    Given I opened the address for claudia composes
    When I choose the kind Slides before Create document
    Then the new document is a presentation

  @extended @unit:web/tests/open.test.ts
  Scenario: An address with an app that does not exist is the page for every app
    Given I open the address of a server with ?app=writes
    Then the page lists the documents of every app, and a new document asks for its kind
