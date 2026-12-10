# A signing key on this device: Preferences ▸ Signing…, importing or creating a key, the public key in each document (E2.14 #914)
# Decisions: D2201 (the key stays on the device), D2206 (openpgp.js), D2207 (public key in each document), D2208 (the dialog).
# Mock-ups: pgp-preferences-off, pgp-preferences-on (attached to E2.14 in Taiga; screenshots, not agreed SVGs).
# Proposed defaults and open questions: signing-key.review.md.
# Signing itself (#915), the badge (#916) and pairing a browser (#917) have files of their own when they start.
@draft
Feature: I keep a signing key on this device and turn signing on in Preferences ▸ Signing…

  As someone who works on documents with people from other organisations, I want to bring my own PGP key into the
  desktop app or create one there, so that my changes can be signed without my private key ever leaving this device.

  Background:
    Given the desktop app on this device, with no signing key
    And a computes document "budget" in which I am Tobi, an editor

  # --- the menu entry -----------------------------------------------------------------------------------------------

  @core @desktop
  Scenario: Preferences has Signing… in all three apps
    When I open the Preferences menu
    Then it has the entries "App language", "Shortcuts", "AI…" and "Signing…"

  @core @needs-decision
  Scenario: Signing… has a key of its own
    When I press the key of "Signing…"
    Then the dialog "Signing" opens with the focus in it

  # --- off by default -----------------------------------------------------------------------------------------------

  @core @desktop
  Scenario: Signing is off on a new device
    When I open Preferences ▸ Signing…
    Then the switch "Sign my changes with a PGP key" is off
    And I read "Adds a verifiable signature to entries you create. Off by default — most people don't need this."
    And no signing key is shown

  @core
  Scenario: In a browser, the dialog says signing needs the desktop app
    Given I use Claudia in a browser, not in the desktop app
    When I open Preferences ▸ Signing…
    Then the switch "Sign my changes with a PGP key" cannot be turned on
    And I read that my key is kept by the desktop app and a browser signs through it

  # --- getting a key ------------------------------------------------------------------------------------------------

  @core @desktop
  Scenario: Turning signing on asks for a key
    When I open Preferences ▸ Signing… and turn the switch on
    Then I am offered "Import a key…" and "Create a key"
    And the switch stays off until I have a key

  @core @desktop @must-not-break:E2.14
  Scenario: I import my key from a file, and only its public part reaches the server
    When I turn signing on and import "tobi-secret.asc" with its passphrase
    Then the switch "Sign my changes with a PGP key" is on
    And I read the key's fingerprint in groups of four, shortened in the middle, and the day it was created
    And I read "This device can sign your changes in any document you open."
    And nothing the server has received holds my private key

  @core @desktop
  Scenario Outline: Keys as GnuPG makes them are imported
    When I turn signing on and import a <kind> key exported by GnuPG with a passphrase
    Then the switch "Sign my changes with a PGP key" is on

    Examples:
      | kind      |
      | Ed25519   |
      | RSA 3072  |
      | NIST P-256 |

  @extended @desktop
  Scenario: A wrong passphrase leaves everything as it was
    When I turn signing on and import "tobi-secret.asc" with a wrong passphrase
    Then I read "The passphrase does not open this key." beside the passphrase
    And the switch "Sign my changes with a PGP key" is off

  @extended @desktop
  Scenario: A public key alone cannot be imported for signing
    When I turn signing on and import "tobi-public.asc", which holds no private key
    Then I read "This file holds no private key. Signing needs the key you keep secret."
    And the switch "Sign my changes with a PGP key" is off

  @extended @desktop
  Scenario: A key that cannot sign is refused
    When I turn signing on and import a key whose signing key has expired
    Then I read that the key can no longer sign and why
    And the switch "Sign my changes with a PGP key" is off

  @core @desktop
  Scenario: I create a key on this device
    When I turn signing on and choose "Create a key"
    And I give my name "Tobi Berger", my email "tobi@example.org" and a passphrase twice
    Then the switch "Sign my changes with a PGP key" is on
    And I read the new key's fingerprint and today's date
    And I am offered "Save a copy of my key…" to keep a backup

  # --- the key on this device ---------------------------------------------------------------------------------------

  @core @desktop
  Scenario: The key is kept on this device, locked by its passphrase
    Given I imported "tobi-secret.asc"
    When I quit the desktop app and start it again
    Then Preferences ▸ Signing… still shows the switch on and the same fingerprint
    And the first time I change a document, the app asks for the key's passphrase once

  @core @desktop
  Scenario: Turning signing off keeps the key on this device
    Given I imported "tobi-secret.asc"
    When I turn signing off
    Then the fingerprint is no longer shown
    And when I turn signing on again, the same key is used without importing it again

  @extended @desktop
  Scenario: Change… replaces the key on this device
    Given I imported "tobi-secret.asc"
    When I choose Change… and import "tobi-new-secret.asc"
    Then the dialog shows the new key's fingerprint
    And the old key is no longer on this device

  # --- the public key in each document (D2207) ----------------------------------------------------------------------

  @core @desktop @must-not-break:E2.14
  Scenario: Opening a document gives it my public key once
    Given I imported "tobi-secret.asc"
    When I open "budget"
    Then "budget" holds my public key with my name in it
    When I close "budget" and open it again
    Then "budget" still holds the same public key, once

  @core @desktop
  Scenario: With signing off, a document gets no key from me
    When I open "budget"
    Then "budget" holds no public key for me

  @extended @desktop
  Scenario: A copy of a document keeps the public keys
    Given I imported "tobi-secret.asc" and opened "budget"
    When an owner downloads a sealed copy of "budget"
    Then the copy holds my public key

  @extended @desktop
  Scenario: An export holds no public key and no signature
    Given I imported "tobi-secret.asc" and opened "budget"
    When I export "budget" as an xlsx file
    Then the file holds no public key and no signature
