# E17.6 Glasses and glosses in composes, with E17.3 Spelling glasses: architecture

Stories E17.6 and E17.3, built together on branch `e17-6-e17-3-glasses-and-spelling`. Decisions D1840, D1841, D1842,
D1851 and D1857 (the owner's answers before the specs, 2026-12-06); specs `specs/composes/glasses.feature` and
`specs/composes/spelling-glasses.feature`; mock `notes/mockups/e17-glosses-in-composes.svg` (variant A). It stands on
E17.9's packages and E17.2's detector (`LanguageService.read_words`).

## What the code has today (the survey of 2026-12-06)

* **No per-connection push.** The server reaches one window only by the reply to its own request; every event goes
  through `HostedDocument.broadcast` and `audience.EVENT_RULES` (a viewer gets nothing not listed there).
* **No per-paragraph revision.** Composes events (`TextChanged`, `ParagraphSplit`, `ParagraphsJoined`, …) name the
  paragraphs an edit touched; `TextRecorder._hear` (`document_lens.py`) is the example. The one debounce is the render
  desk's (`RENDER_DELAY`, `hub.py`).
* **Offsets:** code points on the server and in `claudia_language`, UTF-16 units in the browser
  (`paragraphs.ts`'s `unitOf`/`pointOf`).
* **The editor** (`TextEditor.vue`) cuts each paragraph into segments (`segmentsOf`) for proposals, search marks,
  presence and fields; the scrapbook flags (`ScrapbookFlags.vue`) are a layer placed beside the paragraphs.
* **The browser's spell checker is on** in `TextEditor.vue`, `ParagraphEditor.vue` and `TableView.vue`.
* **LanguageService** reaches only `/api/languages` and the admin page, not documents.
* **Private notes** (E16.8) are the only per-person store in a document; a viewer has none; the key is handed to the
  window a login opens (`take_private`).

**Built in slice 1 (2026-12-06):** `glasses.py`, `glasses_methods.py`, the desk on every hosted text, the `glosses`
event in `audience.EVENT_RULES`, the language service in the hub. Where it differs from the plan below:

* **No event bookkeeping:** after any command, rebuild, branch switch or redaction the desk waits, then compares each
  paragraph's text with the text it last sent that window glosses of, and reads only what changed (the cache is
  keyed by the text). Simpler than following each kind of composes event, and a new kind of edit cannot be missed.
* **Notes travel as template and parameters** (`{"template": "“{word}” is not a {language} word", "params":
  {"word": "Adress", "language": "de"}}`): the window says them in her language and names the language with the
  browser's `Intl.DisplayNames`, as Help ▸ About does (E17.9).
* **The window asking is in the context** (`Context.window`), so a method can act for that window alone; the desk
  sends with `Connection.deliver` to the wearers it knows, no new push mechanism.
* A paragraph with nothing glossed, before or now, is not sent; one whose last gloss went is sent empty.

**Built in slice 2 (2026-12-06):** `WornGlasses` in the kernel's scrapbook record (the key `glasses`, written only
while she wears any; the format's version is unchanged, so an older record wears none and an older server reading a
newer record keeps its notes), and the methods keeping it: `glasses` answers what she wears, what she dismissed that
still stands, and where it is kept (`document` or `browser`); `glasses_wear` and `gloss_dismiss` write it. Found on
the way: `Scrapbook._kept` (removing a note or a folder) built a new scrapbook from notes and folders alone, which
would have dropped her glasses; it keeps them now.

**Built in slices 3 and 4 (2026-12-06):** `web/app/lib/glasses.ts` (what is drawn, from gloss to gloss, the store of a
window), the `glosses` state and calls of `text-session.ts`, glosses as a cut of `TextEditor.vue`'s segments with a
wavy underline in `--gloss-spelling` (light and dark), `GlossMargin.vue`, `GlossPopover.vue`, Alt+F7 and the context
menu in `TextWorkspace.vue`, `spellcheck="false"` in the text, table cells and text boxes; View ▸ Writing in the menu
definition and the workbook (rows 116–118), German. The menus came with the editor: F7 and Alt+F7 reach the page
through the definition, so the editor could not be tried without them. Found and changed on the way:

* **A word the detector was not sure of** (confidence below 0.9) that another installed dictionary has is not glossed
  (`SpellingGlasses`, version 2). A new document is stated in the language of the browser that made it; a German
  sentence in a text stated as English got "dann" (0.47 English) glossed. Correct words of another language are never
  marked, whatever the detector leaned to.
* **This browser keeps a copy** of what she wears also when her private notes keep it: a window that reconnects without
  logging in again (the server restarted) has no key to her private notes and took her glasses off. The private notes
  stay what counts when the server can read them (D1857).
* **The context menu takes the glossed word under the pointer**, not only the one at the caret: a browser does not
  always move the caret on a right press.
* Checked in the browser (Chromium, the real packages): F7 on and off; "Adress" glossed, "dann" and "bye und take
  care" not; Alt+F7 to the gloss with the focus on "Adresse"; Enter takes it as an ordinary step, Ctrl+Z brings the
  gloss back; the right press lists "Adresse" and "Dismiss here" first; Dismiss here by keyboard; F7 off and on brings
  the dismissed gloss back; her glasses on again after she opens the document again. Not checked yet: the hover
  popover with a real pointer, Firefox, the Linux client, a screen reader.

**Built in slice 5 (2026-12-06):** both specs bound (`tests/e2e/specs/glasses_steps.py`, `test_glasses.py`,
`test_spelling_glasses.py`), on a server with the German and English test packages and the words the scenarios write;
a German text is made in a browser whose language is German, then read in English. Five scenarios need no browser and
name their tests (`@unit:`): nothing keeps a gloss, a late reading, the browser's spell checker, the desktop entries,
a language with no package.

* **Measured** on the real packages (de, en; this laptop): a 152-word paragraph is glossed 0.36 s after the edit,
  the 0.25 s pause included, so within the half second of D1841. The first `glasses_wear` after the server starts takes
  2.1 s: the dictionaries are loaded on first use (D1855); every later one is as quick as an edit.
* **Checked:** all 18 browser scenarios in Chromium and in Firefox; the Linux client (WebKitGTK under xvfb): the
  native View ▸ Writing ▸ Spelling puts them on and the tick follows, the page's F7 takes them off. Playwright's
  Firefox sends no `contextmenu` for Shift+F10 (Firefox itself does), so the step sends the one a keyboard sends.
  Not checked: a screen reader; the hover popover is checked with Playwright's pointer only.
* **Found and changed:**
  * **A language stated over a text with no package of it** gave every word to the one installed language that
    writes its script: an English text on a server with only German had all its words glossed as German. The
    detector (`claudia`, version 2) now has a state for each stated language with no package, scored by the stated
    bonus alone; its words get no language, and spelling glasses leave them alone. A German clause in it is still
    German, on its dictionary's words. The bench on the real packages is the same, word for word.
  * **F7 twice in quick succession** took the glasses off twice: a toggle read what she wore before the first was
    answered. Toggles now run one after the other.
* The screen reader's words for a tick do not count the alternatives ("1 alternative"): they are worked out only
  when the gloss opens (D1841), so the tick cannot know them; the scenario says so now.

## Where the code lives

| Where | What |
|---|---|
| `claudia_server/glasses.py` | the contract: `Gloss`, the `Glasses` protocol, `SpellingGlasses`; `GlassesDesk`, one per hosted document |
| `claudia_server/glasses_methods.py` | the protocol methods `glasses`, `glasses_wear`, `gloss_alternatives`, `gloss_dismiss`, `gloss_undismiss_all` |
| `claudia_server/hub.py` | `HostedDocument.glasses` (a `GlassesDesk`); `Connection.push(event, data)` for one window; the language service handed down from the hub |
| `claudia_server/audience.py` | the event `glosses`: to the window it is pushed to, viewers included |
| `claudia_core/scrapbook.py` (or a record beside it) | the private notes gain `glasses`: which are on, and the dismissals |
| `web/app/lib/glasses.ts` | the client's state: which glasses she wears, the glosses per paragraph (UTF-16), next/previous, where on/off is kept |
| `web/app/components/TextEditor.vue` | glosses as one more cut of a paragraph's segments (`gloss-spelling`), `spellcheck="false"` |
| `web/app/components/GlossMargin.vue` | the ticks in the left margin, one focusable stop per gloss, placed like `ScrapbookFlags.vue` |
| `web/app/components/GlossPopover.vue` | the gloss on hover or focus: every gloss at the spot, alternatives, Dismiss here |
| `clients/contract/src/claudia_menus/manifest.py` | View ▸ Writing ▸ Spelling (F7, checkable), Next gloss (Alt+F7), Previous gloss (Alt+Shift+F7) |
| `web/app/assets/tokens.css` | `--gloss-spelling` light `#c01c28`, dark `#ff7b72` (D1850) |

## The contract (D1841)

```python
@dataclass(frozen=True)
class Gloss:
    glasses: str                 # "spelling"
    paragraph: str               # the paragraph's id
    start: int; end: int         # code points in the paragraph's text
    words: str                   # the text it covers, so a gloss that no longer fits is dropped (D1842: lapses)
    kind: str                    # "misspelled"
    note: Message                # translatable: msg("“{word}” is not a {language} word", …)
    language: str | None         # the word's language, for "Spelling · German"
    degree: float | None = None  # readability's (D1849); None for spelling
    alternatives: bool = False   # whether alternatives can be asked for (gloss_alternatives), worked out on request

class Glasses(Protocol):
    name: str                    # "spelling"
    version: str                 # rises when the same text may get other glosses
    def read(self, paragraph: Paragraph, words: Detection, languages: Languages) -> list[Gloss]: ...
```

`SpellingGlasses.read` checks every word that has a language with that language's dictionary (`is_right`); a word
with no language (none stated, none detected, none installed) is left alone. Alternatives are not worked out here
(D1841's "slow"): `gloss_alternatives` asks `Dictionary.alternatives` when she opens the gloss, and a viewer gets none.

## Reading after an edit pauses (D1841)

`GlassesDesk` belongs to one hosted document and keeps:

* **who wears what:** per connection, the set of glasses on; a connection with none costs nothing.
* **the cache:** per (glasses name and version, paragraph id, paragraph text) the glosses: a paragraph revision is
  read once per pair of glasses, whoever wears them (D1841).
* **the queue:** the paragraphs an event touched (`TextChanged`, `ParagraphSplit`, `ParagraphsJoined`, `StyleChanged`,
  `ItemChanged`; everything on `Rebuilt`, `BranchSwitched`, `Redacted`, `LanguageChanged`), read again after
  `GLASSES_DELAY` (0.25 s, like the render desk's debounce) when no further edit came.

Reading runs in a thread (`asyncio.to_thread`): spelling is a dictionary look-up per word, and the dictionaries are
loaded once per server process (E17.9, D1855), which the worker pool cannot share. When a paragraph's text changed
while it was read, the result is dropped and the paragraph queued again (late results dropped). Then each wearer gets
`glosses` for that paragraph through `Connection.push`, filtered by her dismissals; the event carries the paragraph's
text, so a client whose text has moved on drops it (the client holds unsent words up to 700 ms). Table cells and text
boxes are not read in this build.

## Where on/off and dismissals are kept (D1857)

* An owner or editor with private notes: `glasses_wear` and `gloss_dismiss` change the `glasses` part of her private
  notes (`{on: ["spelling"], dismissed: [{glasses, paragraph, start, end, words}]}`); `glasses` reads it when her window
  opens. A dismissal whose words no longer stand there is dropped when read (it lapses, D1842). Taking a pair off
  drops its dismissals.
* A viewer, or a server without private notes: the client keeps the same record in the browser
  (`claudia.glasses.[host,doc]`, like `ai-mode.ts`) and tells the server with `glasses_wear(on, dismissed)` when it
  opens; the server keeps nothing of hers.

## The editor (D1851)

* **Marks:** a gloss is one more cut in `segmentsOf`; its segment gets `class="gloss gloss-spelling"` (wavy underline
  in `--gloss-spelling`) and `data-gloss`. Offsets arrive in code points and are turned into UTF-16 on arrival.
* **Margin:** `GlossMargin.vue` puts a tick at the left of the line of each gloss (a Range's rectangle), as a button
  with `aria-label` "Spelling gloss: “Adress” is not a German word, 1 alternative"; it is a stop for Alt+F7.
* **The gloss:** `GlossPopover.vue` (on `Popover.vue`) opens on hover of a mark, on focus of a tick and when Alt+F7
  reaches a word; it lists every gloss at the spot, word first, then the paragraph's; alternatives as buttons (Enter
  takes), "Dismiss here", Esc closes. Taking an alternative is her ordinary edit (`edit_text`), so it is in the history.
* **Context menu:** on a glossed word, the page puts the alternatives and "Dismiss here" first, then the text menu.
* **Spell checker:** `spellcheck="false"` in `TextEditor.vue`, `ParagraphEditor.vue` and `TableView.vue` (D1857).

## Menus (D1851, D1857)

`_view_menu` of composes gains a Submenu "Writing": Spelling (`view.writing.spelling`, F7, checkable, fits everyone),
Next gloss (`view.writing.next-gloss`, Alt+F7), Previous gloss (`view.writing.previous-gloss`, Alt+Shift+F7). The rows
go into `notes/claudia-menus.xlsx`; their macOS keys (F7, Option+F7, Option+Shift+F7 proposed) are marked to be
checked on a Mac. Then `generate_menus.py`, the Neutralino menus and the catalogs are made again.

## Slices

1. **The glasses on the server:** `glasses.py`, `GlassesDesk`, `Connection.push`, the `glosses` event, the methods,
   the language service in the hub; tests with two connections and the test packages.
2. **Kept in the private notes, or the browser:** the `glasses` record, dismissals and their lapsing, viewers.
3. **The editor:** marks, margin, popover, Alt+F7, context menu, taking an alternative, `spellcheck="false"`, tokens.
4. **Menus and words:** the manifest, the workbook rows, the generated menus, German.
5. **Measured and checked:** the half-second target on the real packages, Firefox, the Linux client.

## Not in this build

Readability, prose and thesaurus glasses (E17.1, E17.5, E17.4); the paragraph gloss and "Set its language" (E17.7);
the document-specific dictionary and "Ignore in this document" (E17.8); glosses in table cells and text boxes; the
server's theme file (E17.11); computes and creates.
