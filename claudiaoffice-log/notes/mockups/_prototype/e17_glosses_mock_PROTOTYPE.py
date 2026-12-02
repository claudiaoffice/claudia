"""PROTOTYPE, throwaway: generates the SVG mock for the E17 ticket "How glosses look in composes"."""
import sys
from xml.sax.saxutils import escape

W, H = 1464, 1620
INK, MUTED, LINE, PAPER, CARD = "#1f1a33", "#6e6880", "#e3dfee", "#f3f1ea", "#fbfaf8"
ROSE = "#d6477a"
SPELL, PROSE = "#c0392b", "#9a6700"          # proposed colour roles gloss-spelling, gloss-prose
TINT = ["#dbe7f6", "#eef0f2", "#f7ded9"]     # proposed readability gradient: easy, middle, hard
SANS = "Inter, 'Segoe UI', system-ui, sans-serif"
SERIF = "Fraunces, Georgia, serif"
MONO = "'JetBrains Mono', monospace"
out = []


def t(x, y, s, size=13, fill=INK, weight=400, family=SANS, anchor="start", italic=False):
    st = ' font-style="italic"' if italic else ""
    out.append(f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
               f'fill="{fill}" text-anchor="{anchor}"{st}>{escape(s)}</text>')


def r(x, y, w, h, fill="#ffffff", stroke=LINE, rx=8, sw=1, extra=""):
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" '
               f'stroke-width="{sw}"{extra}/>')


def line(x1, y1, x2, y2, stroke=LINE, sw=1, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    out.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{sw}"{d}/>')


def wavy(x, y, w, color):
    d, step, up = f"M{x} {y}", 3, True
    cx = x
    while cx < x + w:
        d += f" Q{cx + step / 2} {y - 2.2 if up else y + 2.2} {cx + step} {y}"
        cx += step
        up = not up
    out.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.3"/>')


def chrome(x, y, w, h, title, sub):
    r(x, y, w, h, CARD, "#d8d2e6", 14)
    t(x + 22, y + 30, title, 16.5, weight=600, family=SERIF)
    t(x + 22, y + 48, sub, 11.5, MUTED)
    r(x + 22, y + 60, w - 44, h - 112, "#ffffff", LINE, 10)
    out.append(f'<circle cx="{x + 40}" cy="{y + 77}" r="6" fill="{ROSE}"/>')
    mx = x + 60
    for m in ["File", "Edit", "Insert", "Format", "View", "Tools", "Config", "Help"]:
        t(mx, y + 82, m, 13)
        mx += len(m) * 7.4 + 20
    line(x + 22, y + 96, x + w - 22, y + 96)
    return x + 22, y + 96   # page origin


def popover(x, y, w, rows):
    """rows: list of (kind, text) kind in head, note, alt, act, sep, hint"""
    h = 14 + sum({"head": 22, "note": 19, "alt": 30, "act": 22, "sep": 10, "hint": 20}[k] for k, _ in rows)
    r(x + 2, y + 3, w, h, "#1f1a3315", "none", 10)
    r(x, y, w, h, "#ffffff", "#cfc8e0", 10)
    cy = y + 10
    for k, s in rows:
        if k == "head":
            t(x + 14, cy + 14, s, 11, MUTED, 600)
            cy += 22
        elif k == "note":
            t(x + 14, cy + 13, s, 12.5)
            cy += 19
        elif k == "alt":
            r(x + 14, cy + 4, len(s) * 7.6 + 24, 24, "#efecf6", "#d8d2e6", 6)
            t(x + 26, cy + 21, s, 13, INK, 600)
            cy += 30
        elif k == "act":
            t(x + 14, cy + 15, s, 12.5, "#4f4a62")
            cy += 22
        elif k == "sep":
            line(x + 10, cy + 5, x + w - 10, cy + 5)
            cy += 10
        elif k == "hint":
            t(x + 14, cy + 14, s, 10.5, MUTED, family=MONO)
            cy += 20
    return h


# ---------- canvas ----------
out.append(f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" font-family="Inter, sans-serif">')
r(0, 0, W, H, PAPER, "none", 0)
t(40, 44, "claudia composes — glosses: how glasses show what is worth a second look", 22, weight=600, family=SERIF)
t(40, 66, "Prototype for review (E17 map, ticket \"How glosses look in composes\"). Nothing is built. Two variants "
           "for how glosses appear (A/B quiet, C proofreader), and the menus (D). Colours marked * are new roles.", 12.5, MUTED)

# ---------- A: spelling glasses, quiet variant ----------
px, py = chrome(40, 96, 680, 680, "A · Spelling glasses on (variant “quiet”)",
                "Marks in the text, a tick in the margin; the gloss opens on hover, on keyboard focus (Alt+F7) or via the context menu.")
lx = px + 60
t(px + 16, py + 30, "Brief an die Verwaltung", 17, weight=600, family=SERIF)
y = py + 66
t(lx, y, "Meine neue Adress ist Hamburger Straße 12. „Na dann“, meinte Klaus,", 14)
wavy(lx + 78, y + 4, 46, SPELL)
t(px + 18, y, "▍", 13, SPELL)
y += 24
t(lx, y, "„bye und take care.“ Die Unterlagen schicke ich bis Freitag.", 14)
t(lx + 2, y + 44, "", 1)
popover(lx + 60, py + 100, 330, [("head", "SPELLING · GERMAN"), ("note", "“Adress” is not a German word."),
                                  ("alt", "Adresse"), ("sep", ""), ("act", "Ignore in this document"),
                                  ("act", "Add to the document-specific dictionary"), ("act", "Dismiss here"),
                                  ("hint", "Enter takes · Esc closes · Alt+F7 next")])
t(lx, py + 318, "“bye und take care” is correct English inside German: no gloss (the detector moves those", 11.5, MUTED, italic=True)
t(lx, py + 334, "words to English; nothing is stored).", 11.5, MUTED, italic=True)
y = py + 362
for s in ["Thank you for your letter of 3 March. We will send the forms",
          "to the address you gave us within two weeks."]:
    t(lx, y, s, 14)
    y += 24
r(lx - 8, py + 342, 520, 58, "none", SPELL, 6, 1, ' stroke-dasharray="3 3"')
t(px + 18, py + 366, "¶", 14, SPELL, 600)
popover(lx + 120, py + 408, 380, [("head", "SPELLING · PARAGRAPH"),
                                  ("note", "This paragraph seems to be English; it says German."),
                                  ("alt", "Set its language to English"), ("act", "Dismiss here")])
t(px + 16, py + 540, "Margin ticks (▍ ¶) are the non-colour cue: each one is a stop for Alt+F7 and is read by a screen reader", 11, MUTED)
t(px + 16, py + 556, "as “Spelling gloss: Adress is not a German word, 1 alternative”.", 11, MUTED)

# ---------- B: readability glasses, nested glosses ----------
px, py = chrome(744, 96, 680, 680, "B · Readability glasses on (quiet)",
                "Sentences tinted by degree, blue (easy) to red (hard)*. No figures: the glosses say why. Glosses nest.")
lx = px + 60
t(px + 16, py + 30, "3 Methode", 17, weight=600, family=SERIF)
sent = [
    (0, ["Wir messen die Verständlichkeit."]),
    (1, ["Dazu zählen wir Sätze, Wörter und Silben je Absatz."]),
    (2, ["Die Verständlichkeitsindexberechnung, die wir, nachdem die Texte,",
         "die aus verschiedenen Quellen stammen, welche wir im Anhang, der",
         "auch die Kodierregeln enthält, aufführen, bereinigt wurden, durchführten,",
         "folgt Kercher (2013)."]),
]
y = py + 66
marks = ["○○○", "●○○", "●●●"]
for deg, lines_ in sent:
    top = y - 16
    r(lx - 6, top, 536, 24 * len(lines_) + 4, TINT[deg], "none", 4)
    t(px + 14, y, marks[deg], 10, MUTED, family=MONO)
    for s in lines_:
        t(lx, y, s, 14)
        y += 24
    y += 8
line(lx + 16, py + 136, lx + 268, py + 136, "#8a3a2e", 1.2)
popover(lx + 120, py + 230, 420, [("head", "WORD · READABILITY"), ("note", "A very rare word, and 33 letters long."),
                                  ("act", "See alternatives (thesaurus)  ▸"), ("sep", ""),
                                  ("head", "SENTENCE · READABILITY"),
                                  ("note", "Hard to read: 41 words, 5 subclauses nested inside"),
                                  ("note", "each other; the verb comes after 38 words."),
                                  ("sep", ""), ("act", "Dismiss here (word)"), ("act", "Dismiss here (sentence)"),
                                  ("hint", "Glosses from the word up to the paragraph")])
t(px + 16, py + 540, "Degree is also shown without colour: ○○○ ●○○ ●●● in the margin, and in the spoken gloss", 11, MUTED)
t(px + 16, py + 556, "(“hard sentence”). A science writer can dismiss “rare word” here, or ignore it in this document.", 11, MUTED)

# ---------- C: proofreader variant, several glasses ----------
px, py = chrome(40, 800, 680, 600, "C · Variant “proofreader”: spelling, readability and prose on",
                "Glosses written out in the right margin, like a human proofreader’s notes, each with its glasses’ initial.")
lx = px + 30
t(px + 16, py + 30, "Brief an die Verwaltung", 17, weight=600, family=SERIF)
y = py + 66
para = [(0, "Meine neue Adress ist Hamburger Straße 12."),
        (2, "Die Zusendung der Unterlagen wurde von mir veranlasst,"),
        (2, "nachdem die Prüfung, die das Amt vornahm, endete."),
        (0, "Ich danke Ihnen.")]
for deg, s in para:
    r(lx - 6, y - 16, 372, 24, TINT[deg], "none", 4)
    t(lx, y, s, 13)
    y += 26
wavy(lx + 72, py + 70, 42, SPELL)
line(lx + 4, py + 96, lx + 150, py + 96, PROSE, 1.4, "2 2")
line(lx + 0, py + 148, lx + 360, py + 148, "#ffffff00")
mx = px + 410
notes = [(py + 60, SPELL, "S", "“Adress”: Adresse?", py + 66),
         (py + 104, PROSE, "P", "Passive and noun style: “Ich", py + 92),
         (None, PROSE, "", "habe die Unterlagen geschickt”?", None),
         (py + 158, "#8a3a2e", "R", "Hard sentence: a subclause", py + 118),
         (None, "#8a3a2e", "", "inside a subclause; 21 words.", None)]
ny = py + 60
for top, col, ini, s, anchor_y in notes:
    if top is not None:
        ny = top
        out.append(f'<circle cx="{mx + 8}" cy="{ny - 4}" r="8" fill="{col}"/>')
        t(mx + 8, ny, ini, 10, "#ffffff", 700, anchor="middle")
        line(lx + 366, anchor_y - 4, mx - 2, ny - 4, col, 0.8, "1 2")
    t(mx + 22, ny, s, 12)
    ny += 18
t(px + 16, py + 290, "S wavy underline · P dotted underline · R tint: different glasses never use the same kind of mark,", 11, MUTED)
t(px + 16, py + 306, "so they stack: tint below, underlines on the words, notes in the margin ordered by line.", 11, MUTED)
t(px + 16, py + 330, "Trade-off: C reads like a corrected manuscript and needs no hovering, but takes ~220 px of margin", 11, MUTED)
t(px + 16, py + 346, "and gets busy with many glosses. A/B keep the page calm; the note appears only where she looks.", 11, MUTED)
t(px + 16, py + 370, "Either way the History & Chat dock is untouched: glosses live in the page, not in the dock.", 11, MUTED)

# ---------- D: menus ----------
px, py = chrome(744, 800, 680, 600, "D · Menus, context menu and keys (proposal)",
                "To be entered in claudia-menus.xlsx; same entries in computes and creates when they adopt glasses.")
mx, my = px + 30, py + 24
r(mx, my, 300, 250, "#ffffff", "#cfc8e0", 8)
t(mx + 14, my + 22, "View ▸ Writing", 11, MUTED, 600)
items = [("☑  Spelling", "F7"), ("☐  Readability", "Ctrl+Alt+F7"), ("☐  Prose", "Ctrl+Shift+F7"),
         ("☐  Thesaurus", "Shift+F7"), None, ("     Next gloss", "Alt+F7"), ("     Previous gloss", "Alt+Shift+F7"),
         None, ("     Document-specific dictionary…", "")]
yy = my + 46
for it in items:
    if it is None:
        line(mx + 8, yy - 8, mx + 292, yy - 8)
        yy += 6
        continue
    t(mx + 14, yy, it[0], 12.5)
    t(mx + 286, yy, it[1], 11, MUTED, family=MONO, anchor="end")
    yy += 26
cx_, cy_ = px + 350, py + 24
r(cx_, cy_, 282, 270, "#ffffff", "#cfc8e0", 8)
t(cx_ + 14, cy_ + 22, "Context menu on a glossed word", 11, MUTED, 600)
ctx = [("Adresse", True), None, ("Ignore in this document", False), ("Add to document-specific dictionary", False),
       ("Dismiss here", False), None, ("Thesaurus ▸", False), ("Language of these words ▸", False), None,
       ("Cut · Copy · Paste …", False)]
yy = cy_ + 46
for it in ctx:
    if it is None:
        line(cx_ + 8, yy - 8, cx_ + 282, yy - 8)
        yy += 6
        continue
    t(cx_ + 14, yy, it[0], 12.5, INK, 600 if it[1] else 400)
    yy += 25
fx, fy = px + 30, py + 286
r(fx, fy, 300, 150, "#ffffff", "#cfc8e0", 8)
t(fx + 14, fy + 22, "Format ▸ Language  (open point: Format or Edit?)", 11, MUTED, 600)
for i, s in enumerate(["Document…", "This paragraph ▸", "These words ▸", "No language (never checked)"]):
    t(fx + 14, fy + 48 + i * 25, s, 12.5)
t(px + 350, py + 330, "Keys follow Word where it has one: F7 spelling,", 11, MUTED)
t(px + 350, py + 346, "Shift+F7 thesaurus, Alt+F7 next. macOS: Fn+F7", 11, MUTED)
t(px + 350, py + 362, "or Cmd+; (to check). Not yet in the workbook.", 11, MUTED)
t(px + 350, py + 394, "Shift+F10 / menu key opens the context menu at", 11, MUTED)
t(px + 350, py + 410, "the caret, so every gloss and alternative is", 11, MUTED)
t(px + 350, py + 426, "reachable without a mouse (BITV 2.1.1, 1.4.1).", 11, MUTED)

# ---------- open points ----------
r(40, 1420, 1384, 180, CARD, "#d8d2e6", 14)
t(62, 1450, "Open points for the owner", 16.5, weight=600, family=SERIF)
pts = ["1  Quiet (A, B: note on hover/focus, ticks in the margin) or proofreader (C: notes written out in the margin), or quiet by default with C as a switch?",
       "2  Language entries under Format ▸ Language (it is not a style, but it is about the text) or Edit ▸ Language? Context menu entry “Language of these words” either way.",
       "3  Keys: F7 / Shift+F7 / Alt+F7 as in Word; Ctrl+Alt+F7 and Ctrl+Shift+F7 for readability and prose are new and need checking on all three OSes.",
       "4  New colour roles (*): gloss-spelling, gloss-prose and a three-step readability tint, light and dark, to be added to the tokens and checked for contrast (UX-04/UX-05).",
       "5  Is “Dismiss here” enough, or does she need a way to see what she dismissed in a document and bring it back (e.g. View ▸ Writing ▸ Dismissed glosses…)?",
       "6  Thesaurus as a switch like the other glasses (on: hovering any word offers alternatives), or an action on the word at the caret (Shift+F7)?"]
for i, s in enumerate(pts):
    t(62, 1478 + i * 21, s, 12, "#4f4a62")
out.append("</svg>")
sys.stdout.write("\n".join(out))
