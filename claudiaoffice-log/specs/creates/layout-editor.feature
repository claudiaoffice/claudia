# A layout opens as a slide and is edited with the tools I know, and a new layout starts as a copy of the current one
# (E10.27; the design is in notes/creates-layout-editor-architecture.md, the mocks A–G in
# notes/mockups/creates-layouts-editor.svg, decisions D1542 to D1547)
Feature: I edit the layout of a slide in one place, and every slide that follows it changes with it

  # -- opening and leaving the editor --------------------------------------------------------------------------
  @core @app:creates
  Scenario: Edit this layout… opens the layout of the current slide
    Given a presentation with 12 slides on the layout "Two lists", and I am on the fifth
    When I choose Format ▸ Layout ▸ Edit this layout…
    Then I see the layout "Two lists" on the canvas, with the same tools as on a slide
    And a band says "Editing layout “Two lists” · 12 slides follow it. Changes apply to all of them." with a button "Done"
    And the strip on the left shows the layouts instead of the slides, with "Two lists" chosen
    And under the band the field "What is it for?" says "Compare two things"

  @core @app:creates
  Scenario Outline: Done and Escape return to the slide I came from
    Given I opened the layout "Two lists" from the fifth slide
    When I <leave>
    Then I am back on the fifth slide, and the strip shows the slides again
    Examples:
      | leave            |
      | choose "Done"    |
      | press Escape     |

  @core @app:creates
  Scenario: Choosing another layout in the strip edits that one
    Given I am editing the layout "Two lists"
    When I choose "Title and content" in the strip
    Then I am editing "Title and content", and the band says how many slides follow it

  @extended @app:creates
  Scenario: What a layout is for can be changed under the band
    Given I am editing the layout "Two lists"
    When I change "What is it for?" to "Compare two options side by side"
    Then the layout "Two lists" says it is for "Compare two options side by side" wherever layouts are offered

  # -- changes apply to every slide at once ---------------------------------------------------------------------
  @core @app:creates
  Scenario: Moving a placeholder in the editor moves it on every slide that follows the layout, without an offer
    Given three slides on "Two lists", the first with text in its left list
    When I edit the layout "Two lists" and move the placeholder "Left list"
    Then I am not offered anything
    And on all three slides the left list is in the new place, and the first still holds its text

  @core @app:creates
  Scenario: Moving the logo in the editor moves it on every slide
    Given three slides on a layout with a logo
    When I edit the layout and move the logo
    Then all three slides show the logo in the new place at once

  @core @app:creates
  Scenario: One undo takes back one change of the layout on every slide
    Given I am editing "Two lists", which three slides follow, and I moved the placeholder "Left list"
    When I choose Edit ▸ Undo once
    Then the left list is back in its old place on the layout and on all three slides

  # -- adding and removing placeholders -------------------------------------------------------------------------
  @core @app:creates @must-not-break:E10.27
  Scenario Outline: Adding a placeholder gives every slide that follows the layout an empty box in that place
    Given three slides on "Two lists"
    When I edit the layout and choose "Add placeholder" ▸ "<kind>" in the panel
    Then the layout has a new <kind> placeholder with a purpose label of its own
    And each of the three slides has an empty box in that place, which shows nothing in the slide show
    And one undo takes the placeholder and the three boxes away
    Examples:
      | kind    |
      | Text    |
      | List    |
      | Picture |

  @core @app:creates
  Scenario: Deleting a placeholder leaves what a slide holds there as a free box, and takes the empty boxes away
    Given three slides on "Two lists": the first has text in its right list, the other two have an empty right list
    When I edit the layout and delete the placeholder "Right list"
    Then the first slide keeps its text in a free box where the right list was
    And the other two slides have no right list any more
    And one undo makes "Right list" a placeholder again, with all three boxes bound to it

  @extended @app:creates
  Scenario: A picture placeholder fills its frame and keeps the picture's proportions
    Given a layout "Content and picture" with the picture placeholder "Picture" and a slide that follows it
    When I put a tall picture into the picture box of the slide
    Then the picture fills the frame, cut to fill and never stretched

  # -- making a free object a placeholder -------------------------------------------------------------------------
  @core @app:creates
  Scenario: Make placeholder turns a free text box into a text placeholder, and its words become the hint
    Given I am editing "Two lists", and I pasted a free text box "Please quote the source of the claim" on it
    When I select the text box and choose "Make placeholder" in the panel
    Then the box keeps its frame and its look and is drawn as a placeholder with a purpose label
    And a sentence says that "Please quote the source of the claim" is its hint now
    And every slide that follows "Two lists" has an empty box in that place
    And one undo makes it a free text box with its words again

  @core @app:creates
  Scenario: Make placeholder is in the context menu of a free object too
    Given I am editing "Two lists", and I pasted a free text box on it
    When I open the context menu of the text box
    Then it offers "Make placeholder"

  @core @app:creates
  Scenario: Make placeholder on a picture drops the picture and keeps its frame
    Given I am editing "Content and picture", and I pasted a free picture on it
    When I choose "Make placeholder" for the picture
    Then the picture is gone and its frame stays as a picture placeholder with the hint "Picture"
    And a sentence says that the picture was dropped
    And one undo brings the picture back as a free picture

  # -- the panel of a placeholder ----------------------------------------------------------------------------------
  @core @app:creates
  Scenario: The panel edits a text placeholder's purpose label, styles and hint
    Given I am editing "Two lists" and the placeholder "Right list" is selected
    Then the panel shows "Text placeholder" with the fields "Purpose label", "Words take the style", "Box takes the style" and "Hint text"
    When I set the purpose label to "Second list", "Words take the style" to "Body text" and the hint to "Add the second list"
    Then the placeholder shows "Second list · Body text" and the hint "Add the second list" on the layout
    And the slides that follow "Two lists" have their box take "Body text"

  @core @app:creates
  Scenario: A picture placeholder has no hint field and takes no words style
    Given I am editing "Content and picture" and its picture placeholder is selected
    Then the panel shows "Picture placeholder" with "Purpose label" and "Box takes the style"
    And it has no field "Hint text" and no field "Words take the style"
    And it says that the picture fills the frame and keeps its proportions

  @core @app:creates
  Scenario: A purpose label that is taken in the layout is refused in words, and Escape puts the old one back
    Given I am editing "Two lists" and the placeholder "Right list" is selected
    When I type "Left list" as its purpose label
    Then the field says in words that a layout has one placeholder for each purpose, and "Left list" is taken
    And nothing on the layout or on the slides has changed
    When I press Escape
    Then the field says "Right list" again

  @extended @app:creates
  Scenario: Chart and Table placeholders are not offered yet
    Given I am editing "Two lists"
    When I open "Add placeholder" in the panel
    Then I am offered "Text", "List" and "Picture", and no "Chart" or "Table"

  # -- what shows where --------------------------------------------------------------------------------------------
  @core @app:creates
  Scenario: The hint shows in the editor and on empty boxes while I edit, never in the show, print or an export
    Given a slide on "Two lists" whose right list is empty
    Then in the editor of "Two lists" the right list shows "Click to add text"
    And on the slide, while I edit, its empty right list shows the hint
    But in the slide show, in print and in an export there is nothing where the right list is

  @core @app:creates
  Scenario: An empty picture placeholder draws nothing in the show, in print or in an export
    Given a slide on "Content and picture" with no picture put in
    Then while I edit, the slide shows the dashed frame with the hint "Picture"
    But in the slide show, in print and in an export there is no frame, no hint and no box there

  @core @app:creates
  Scenario Outline: Layout objects show under the slide
    Given a layout "Two lists" with a logo, the footer line "Quarterly review · confidential" and the slide number
    And a slide that follows it with a picture lying over the corner of the logo
    When I look at the slide in <place>
    Then I see the logo, the footer line and the slide's own number
    And the picture of the slide lies over the logo
    Examples:
      | place           |
      | the canvas      |
      | the slide show  |
      | print           |

  @extended @app:creates
  Scenario: Layout objects show in an export too
    Given a layout "Two lists" with a logo, a footer line and the slide number, and a slide that follows it
    When I export the presentation
    Then the slide in the export shows the logo, the footer line and its number

  # -- built-in layouts ----------------------------------------------------------------------------------------------
  @core @app:creates
  Scenario: A built-in layout cannot be edited, and I am offered to make my own from it
    Given a slide on the layout "Basic"
    When I choose Format ▸ Layout ▸ Edit this layout…
    Then I am told in words that "Basic" is built in and cannot be changed, and that I can make a layout of my own from it
    And I am offered "New layout…" and "Cancel"
    When I choose "New layout…" and make "My basic"
    Then I am editing "My basic", and the slide still follows "Basic"

  @extended @app:creates
  Scenario: The strip says in words which layouts are built in
    Given I am editing the layout "Two lists"
    Then the strip shows "Basic · built in"
    When I choose "Basic" in the strip
    Then I am told that it is built in and cannot be changed, and offered "New layout…"

  # -- a new layout ----------------------------------------------------------------------------------------------------
  @core @app:creates
  Scenario: New layout… copies the layout of the current slide and opens the copy
    Given a slide on "Two lists", which has a logo and the placeholders "Title", "Left list" and "Right list"
    When I choose Format ▸ Layout ▸ New layout…
    Then I am asked for a name and for what it is for, and told that it starts as a copy of "Two lists"
    When I name it "Two lists with picture", say it is for "Compare two things, with a picture below" and choose "Make and edit"
    Then I am editing "Two lists with picture", with the same placeholders and the logo
    And the slide still follows "Two lists", and no slide follows the new layout

  @core @app:creates
  Scenario: A name that is taken is refused in words
    Given a presentation with the layouts "Two lists" and "Basic"
    When I choose New layout… and name it "two lists"
    Then I am told in words that the name is taken, and no layout is made

  @core @app:creates
  Scenario: Cancel makes nothing
    Given a slide on "Two lists"
    When I choose New layout…, type a name and choose "Cancel"
    Then no new layout is made, and I am still on the slide

  # -- several people ----------------------------------------------------------------------------------------------------
  @core @two-users @app:creates
  Scenario: Nobody locks a layout: a colleague edits a slide while I edit its layout
    Given a colleague and I have the same presentation open, with three slides on "Two lists"
    When I edit the layout "Two lists" and my colleague types in the left list of the second slide
    Then neither of us is stopped, and when I move the placeholder "Left list" my colleague's text moves with it
    And the slide shows that text in the new place for both of us

  @core @two-users @app:creates
  Scenario: The band counts the others editing the same layout
    Given a colleague and I have the same presentation open
    When we both edit the layout "Two lists"
    Then my band says "1 other here"
    When my colleague chooses "Done"
    Then my band no longer counts anybody else

  # -- for everybody ---------------------------------------------------------------------------------------------------
  @core @app:creates
  Scenario: The editor can be used without a mouse
    Given I opened Format ▸ Layout ▸ Edit this layout… with the keyboard
    Then I can reach "Done", the layouts of the strip, "What is it for?" and every field and button of the panel with the keyboard
    And I can select a placeholder, move it and choose "Make placeholder" with the keyboard alone

  @core @app:creates
  Scenario: A placeholder says its kind and purpose in words, not only by dashes or colour
    Given I am editing "Two lists" with a screen reader
    When I move to the placeholder "Left list"
    Then I hear that it is a text placeholder with the purpose "Left list" and the hint "Click to add text"
    And on screen its label "Left list · Body text" says the same in words

  @extended @desktop @app:creates @unit:clients/linux/tests/test_e2e_layout_editor.py
  Scenario: The same editor in the desktop clients
    Given the Linux, macOS or Windows client
    When I do what the scenarios above do
    Then I get the same editor, with the same words, the same menus and the same keys
