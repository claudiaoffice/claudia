"""PROTOTYPE, throwaway: the E17 gloss palette, light and dark."""
import sys
from xml.sax.saxutils import escape

SANS = "Inter, 'Segoe UI', system-ui, sans-serif"
SERIF = "Fraunces, Georgia, serif"
MONO = "'JetBrains Mono', monospace"
SCHEMES = {
    "Light": dict(page="#f7f3ec", surface="#ffffff", text="#1f1a33", muted="#6e6880", line="#e3dfee",
                  spelling="#c01c28", prose="#9a6700", easy="#e8f0fa", hard="#fae6e2"),
    "Dark": dict(page="#15111f", surface="#241f3a", text="#f7f3ec", muted="#a79fc4", line="#352e52",
                 spelling="#ff7b72", prose="#e3b341", easy="#26324d", hard="#40263a"),
}
CONTRAST = {"Light": ["spelling on surface 6.1 : 1", "prose on surface 4.9 : 1", "text on easy tint 14.6 : 1",
                      "text on hard tint 13.9 : 1", "prose on hard tint 4.1 : 1 (≥ 3 needed for marks)"],
            "Dark": ["spelling on surface 6.3 : 1", "prose on surface 8.1 : 1", "text on easy tint 11.5 : 1",
                     "text on hard tint 12.2 : 1", "spelling on easy tint 5.1 : 1"]}
out = []


def hexmix(a, b, f):
    a, b = a.lstrip("#"), b.lstrip("#")
    return "#" + "".join(f"{round(int(a[i:i+2], 16) * (1 - f) + int(b[i:i+2], 16) * f):02x}" for i in (0, 2, 4))


def t(x, y, s, size=13, fill="#1f1a33", weight=400, family=SANS, anchor="start"):
    out.append(f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
               f'fill="{fill}" text-anchor="{anchor}">{escape(s)}</text>')


def r(x, y, w, h, fill, stroke="none", rx=8):
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}"/>')


def wavy(x, y, w, c):
    d, cx, up = f"M{x} {y}", x, True
    while cx < x + w:
        d += f" Q{cx + 1.5} {y - 2.2 if up else y + 2.2} {cx + 3} {y}"
        cx += 3
        up = not up
    out.append(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="1.3"/>')


W, H = 1464, 760
out.append(f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg">')
r(0, 0, W, H, "#f3f1ea", rx=0)
t(40, 44, "claudia — gloss colours, light and dark (proposal)", 22, weight=600, family=SERIF)
t(40, 66, "Prototype for review (E17). New roles: gloss-spelling, gloss-prose, readability tint from easy to hard. "
          "The tint is a continuous mix by degree: no tint in the middle, lighter than in the first mock.", 12.5, "#6e6880")
for i, (name, c) in enumerate(SCHEMES.items()):
    x0 = 40 + i * 704
    r(x0, 90, 680, 640, c["page"], "#d8d2e6", 14)
    t(x0 + 22, 122, name, 16.5, c["text"], 600, SERIF)
    r(x0 + 22, 136, 636, 330, c["surface"], c["line"], 10)
    lx, y = x0 + 74, 176
    sentences = [(0.0, "Wir messen die Verständlichkeit."), (0.3, "Dazu zählen wir Sätze und Wörter."),
                 (0.5, "Jeder Absatz wird für sich gezählt."),
                 (0.75, "Die Zählung, die wir je Absatz vornehmen, folgt Kercher."),
                 (1.0, "Die Berechnung, die wir, nachdem die Texte, die aus vielen"),
                 (1.0, "Quellen stammen, bereinigt wurden, durchführten, folgt ihm.")]
    marks = {0.0: "○○○", 0.3: "○○○", 0.5: "●○○", 0.75: "●●○", 1.0: "●●●"}
    for deg, s in sentences:
        tint = hexmix(c["easy"], c["surface"], deg * 2) if deg <= 0.5 else hexmix(c["surface"], c["hard"], (deg - 0.5) * 2)
        r(lx - 6, y - 17, 560, 24, tint, rx=4)
        t(x0 + 34, y - 1, marks[deg], 10, c["muted"], family=MONO)
        t(lx, y, s, 14, c["text"])
        y += 30
    y += 10
    t(lx, y, "Meine neue Adress ist in Hamburg. Sie wurde von mir geändert.", 14, c["text"])
    wavy(lx + 78, y + 4, 46, c["spelling"])
    out.append(f'<line x1="{lx + 263}" y1="{y + 4}" x2="{lx + 420}" y2="{y + 4}" stroke="{c["prose"]}" '
               f'stroke-width="1.4" stroke-dasharray="2 2"/>')
    t(x0 + 32, y, "▍", 13, c["spelling"])
    y += 40
    t(lx, y, "spelling: wavy underline + margin tick   ·   prose: dotted underline   ·   readability: tint + ●○○", 11, c["muted"])
    sy = 492
    for j, (label, key) in enumerate([("gloss-spelling", "spelling"), ("gloss-prose", "prose"),
                                       ("readability, easy end", "easy"), ("readability, hard end", "hard")]):
        r(x0 + 22 + j * 160, sy, 150, 54, c[key], c["line"], 8)
        t(x0 + 22 + j * 160, sy + 74, label, 11.5, c["text"], 600)
        t(x0 + 22 + j * 160, sy + 90, c[key], 11, c["muted"], family=MONO)
    for k, s in enumerate(CONTRAST[name]):
        t(x0 + 22, 620 + k * 19, "✓ " + s, 11.5, c["text"])
out.append("</svg>")
sys.stdout.write("\n".join(out))
