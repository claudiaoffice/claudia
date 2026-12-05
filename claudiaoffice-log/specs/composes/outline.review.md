# outline.feature: questions for the owner

Each question has the default the draft takes. Cross out or change; an answer moves into the feature file or the
decision log, and this file is deleted.

1. **Text before the first heading.** Paragraphs between the title and the first heading belong to no section. They
   cannot be dragged, and nothing can be dropped above them: the first place to drop is just before the first heading.
   *Default: so.*
2. **Where a section may land.** Only just before a heading of the same or a higher level, or at the end of the text,
   so that it never ends up inside a section of a lower level and never takes in headings that belong elsewhere
   (scenario "A section can only be dropped where it keeps its level"). *Default: so.*
3. **Promote and demote (task S3).** Alt+Shift+← gives the heading the heading style one level up (Heading 2 →
   Heading 1), Alt+Shift+→ one level down; only the heading changes, its lower headings keep theirs, so they may now
   sit inside it (the last scenario). A heading in a person's own style gets the built-in heading style of the new
   level. Level 1 cannot be promoted, level 9 cannot be demoted. *Default: so, and the scenario stays
   `@needs-decision` until you agree.*
4. **The words when a drop is refused.** "Ben is writing right here. Drop elsewhere, or wait a moment." *Default:
   these.*
5. **A colleague's place in the outline.** Their initial shows on the heading of the section they are writing in, the
   same initials as in the text. *Default: so; no scenario, it is presence that exists already.*
