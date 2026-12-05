"""The HTML report of ``test_record_object_placement.py``: the setup, then each case with its screenshots and numbers.

Written by the record's last test, and again from a folder's ``steps.json`` with
``uv run python tests/e2e/specs/record_report.py <folder>``.
"""

from __future__ import annotations

import html
import json
import sys
from pathlib import Path

PARAGRAPHS = ("B", "O", "A")
WRAP_NAMES = {
    "above-below": "Above and below",
    "around": "Around",
    "behind": "Behind the text",
    "over": "Over the text",
}

STYLE = """
/* A lab record: one column of cases, each a before/after pair of screen and print; numbers under each shot. */
:root { --bg: #f6f7f9; --panel: #ffffff; --ink: #1c2230; --muted: #5b6474; --line: #dde1e8; --accent: #3b5bdb;
  --flag: #c2410c; --flag-bg: #fff1e8; --code: #eef1f6;
  --sans: "IBM Plex Sans", system-ui, sans-serif; --mono: "IBM Plex Mono", ui-monospace, monospace; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --bg: #12151b; --panel: #1a1f27; --ink: #e5e8ee;
  --muted: #9aa3b2; --line: #2c3340; --accent: #8ea6ff; --flag: #fb923c; --flag-bg: #2a1d14; --code: #232a35;
  color-scheme: dark } }
:root[data-theme="dark"] { --bg: #12151b; --panel: #1a1f27; --ink: #e5e8ee; --muted: #9aa3b2; --line: #2c3340;
  --accent: #8ea6ff; --flag: #fb923c; --flag-bg: #2a1d14; --code: #232a35; color-scheme: dark }
body { background: var(--bg); color: var(--ink); font: 15px/1.55 var(--sans); margin: 0;
  padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); }
main { max-width: 1200px; margin: 0 auto; padding-block: 2rem 4rem; display: grid; gap: 2rem; }
h1 { font-size: 1.7rem; margin: 0; text-wrap: balance; } h2 { font-size: 1.25rem; margin: 0; }
h3 { font-size: 1rem; margin: 0; } p { margin: 0; max-width: 75ch; }
code, .num { font-family: var(--mono); font-size: .85em; }
code { background: var(--code); padding: 0 .3em; border-radius: 3px; }
.setup { background: var(--panel); border: 1px solid var(--line); border-radius: 8px; padding: 1.25rem;
  display: grid; gap: .75rem; }
.setup ul, .setup ol { margin: 0; padding-left: 1.2rem; display: grid; gap: .25rem; }
nav { display: flex; flex-wrap: wrap; gap: .5rem; } nav a { color: var(--accent); }
.series { display: grid; gap: 1rem; }
.case { background: var(--panel); border: 1px solid var(--line); border-radius: 8px; padding: 1rem;
  display: grid; gap: .75rem; }
.case header { display: flex; flex-wrap: wrap; gap: .5rem 1rem; align-items: baseline; }
.tag { font: 500 .75rem var(--mono); letter-spacing: .04em; text-transform: uppercase; color: var(--muted); }
.steps { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 520px), 1fr)); gap: 1rem; }
.step { display: grid; gap: .5rem; min-width: 0; align-content: start; }
.shots { display: grid; grid-template-columns: 3fr 2fr; gap: .5rem; align-items: start; }
.shots.many { grid-template-columns: 3fr 2fr 2fr; }
figure { margin: 0; display: grid; gap: .25rem; min-width: 0; }
figure img { width: 100%; border: 1px solid var(--line); border-radius: 4px; background: #fff; cursor: zoom-in; }
figcaption { font-size: .75rem; color: var(--muted); }
.facts { overflow-x: auto; } table { border-collapse: collapse; font-size: .8rem; font-variant-numeric: tabular-nums; }
th, td { text-align: left; padding: .15rem .6rem .15rem 0; border-bottom: 1px solid var(--line); white-space: nowrap; }
th { color: var(--muted); font-weight: 500; }
.flag { color: var(--flag); background: var(--flag-bg); border-radius: 3px; padding: 0 .3em; }
.skip { color: var(--muted); font-style: italic; }
dialog { border: 0; padding: 0; max-width: 96vw; max-height: 96vh; background: transparent; }
dialog img { max-width: 96vw; max-height: 92vh; display: block; } dialog::backdrop { background: rgba(0,0,0,.75); }
@media (max-width: 700px) { .shots, .shots.many { grid-template-columns: 1fr; } }
@media print { :root, :root[data-theme] { --bg: #fff; --panel: #fff; --ink: #000; --muted: #444; --line: #ccc;
    --accent: #1d3fb8; --flag: #b33a00; --flag-bg: #ffeede; --code: #f0f0f0; color-scheme: light }
  body { font-size: 10pt; padding: 0 } main { padding: 0; gap: 1rem } nav, dialog { display: none }
  .case, .setup { border: 0; padding: 0 } .series { gap: 0 } .series > h2 { break-before: page }
  .case { break-inside: avoid } .case:not(.series > h2 + .case) { break-before: page }
  .steps { grid-template-columns: 1fr 1fr; gap: .6rem } .step { break-inside: avoid }
  .shots, .shots.many { grid-template-columns: 1fr 1fr } .shots figure:first-child { grid-column: 1 / -1 }
  .facts { overflow: visible } table { font-size: 6.5pt } th, td { white-space: normal } }
@page { size: A4; margin: 12mm }
"""

SETUP = """
<section class="setup" id="setup">
<h2>Setup</h2>
<p>Composes, built web app, Chromium, a window of 1360 × 900 px. Each case starts from a new document with one of
two fixtures, made by the script <code>tests/e2e/specs/test_record_object_placement.py</code>; rebuild this report with
<code>CLAUDIA_RECORD=&lt;folder&gt; uv run pytest tests/e2e/specs/test_record_object_placement.py</code>.</p>
<ol>
<li>Paragraph <b>B</b>: the word “Before”, {words} times (pasted as text).</li>
<li>Paragraph <b>O</b>: in the <i>empty</i> fixture, nothing; in the <i>mid-text</i> fixture (series marked
“anchor mid-text”), the word “Middle” {middle} times. The caret is put at the start of O with Ctrl+Home and the down
arrow, and in the mid-text fixture on with Ctrl+→ to the end of the {half}th word.</li>
<li>Paragraph <b>A</b>: the word “After”, {words} times.</li>
<li>With the caret there: Insert ▸ Image…, a 200 × 100 px picture, left as it comes (a new object's wrap is
<i>above and below</i>). For the other wraps the selected picture's wrap is then cycled with Ctrl+Alt+R.</li>
</ol>
<p>Each step is recorded with the picture selected (so its anchor mark shows), then the print preview is opened and
each of its pages is captured.</p>
<ul>
<li><b>In place</b>: the fixture in each of the four wraps, nothing else.</li>
<li><b>Typing in O</b>: Esc, the caret to the start of O again (Ctrl+Home, down arrow), or in the mid-text fixture
also back to where the anchor was put (Ctrl+→ as above), then {typed} words “Typed” typed key by key. The page
decides whether words typed at the anchor go before or after it.</li>
<li><b>Moving</b>: the picture dragged with the mouse from its middle by 40 px up, 40 px down, 120 px right, or 40 px
left (left only where there are 40 px of room).
Behind the text, Ctrl is held, as taking such a picture needs (D1063).</li>
</ul>
<p>Numbers are CSS pixels from the top left of the text area: <code>[x, y, width, height]</code>.
“Lines under picture” counts line boxes of a paragraph that overlap the picture; on paper, text runs that overlap it
(print units: points of an A4 page, 595 × 842). “Anchor held” is the last anchor the page sent or was sent
(paragraph id, character offset, <code>dx</code>/<code>dy</code>, wrap); B, O and A are the first, second and third
paragraph ids in the table.</p>
</section>
"""


def _box(value) -> str:
    return html.escape(json.dumps(value)) if value is not None else "—"


def _anchor(step: dict) -> str:
    a = step.get("anchor")
    if not a:
        return "—"
    ids = [p["id"] for p in step["where"]["paragraphs"]]
    holder = PARAGRAPHS[ids.index(a["holder"])] if a.get("holder") in ids else a.get("holder")
    return f"{holder}, offset {a.get('offset')}, dx {a.get('dx', 0)}, dy {a.get('dy', 0)}, {a.get('wrap', 'over')}"


def _step(step: dict) -> str:
    where = step["where"]
    prints = step.get("print") or []
    shots = [f"<figure><img src='{step['screen']}' alt='Screen'><figcaption>Screen</figcaption></figure>"]
    shots += [
        f"<figure><img src='{p}' alt='Print preview page {i + 1}'><figcaption>Print, page {i + 1}</figcaption></figure>"
        for i, p in enumerate(prints)
    ]
    rows = "".join(
        f"<tr><td>{name}</td><td>{p['words']}</td><td>{p['lines']}</td><td class=num>{_box(p['box'])}</td>"
        f"<td class=num>{_box(p['first'])}</td><td{' class=flag' if p['under'] else ''}>{p['under']}</td></tr>"
        for name, p in zip(PARAGRAPHS, where["paragraphs"], strict=False)
    )
    paper = "; ".join(
        f"p{i + 1}: picture {_box(p['images'][0]) if p['images'] else '—'}"
        + (f", <span class=flag>{p['under']} runs under it</span>" if p["under"] else "")
        for i, p in enumerate(step["printed"])
    )
    return (
        f"<div class=step><h3>{html.escape(step['title'])}</h3>"
        f"<div class='shots{' many' if len(prints) > 1 else ''}'>{''.join(shots)}</div>"
        f"<div class=facts><table><tr><th>Picture</th><td class=num>{_box(where['picture'])}</td></tr>"
        f"<tr><th>Anchor mark</th><td class=num>{_box(where['mark'])}</td></tr>"
        f"<tr><th>Anchor held</th><td class=num>{html.escape(_anchor(step))}</td></tr>"
        f"<tr><th>Print</th><td class=num>{paper}</td></tr></table></div>"
        f"<div class=facts><table><tr><th>¶</th><th>Words</th><th>Lines</th><th>Box</th><th>First line</th>"
        f"<th>Lines under picture</th></tr>{rows}</table></div></div>"
    )


def _cases(steps: list[dict]) -> dict[str, list[tuple[str, list[dict]]]]:
    series: dict[str, dict[str, list[dict]]] = {}
    for step in steps:
        name = f"{step.get('move', '')}, {step.get('typed', '')}, {step['wrap']}"
        series.setdefault(step["series"], {}).setdefault(name, []).append(step)
    return {s: list(cases.items()) for s, cases in series.items()}


def report(steps: list[dict], *, words: int = 100, typed: int = 150, middle: int = 60, notes: str = "") -> str:
    """``notes``: HTML written by a person about this run (``notes.html`` in the folder), shown after the setup."""
    sections = []
    for series, cases in _cases(steps).items():
        anchor = series.lower().replace(" ", "-")
        body = []
        for _, case in cases:
            first = case[0]
            title = WRAP_NAMES[first["wrap"]] + (f" · drag {first['move']}" if first.get("move") else "")
            title += f" · typed at {first['typed']}" if first.get("typed") else ""
            skipped = next((s["skipped"] for s in case if s.get("skipped")), None)
            note = f"<p class=skip>Not dragged: {html.escape(skipped)}.</p>" if skipped else ""
            body.append(
                f"<article class=case><header><span class=tag>{html.escape(series)}</span><h2>{title}</h2></header>"
                f"{note}<div class=steps>{''.join(_step(s) for s in case)}</div></article>"
            )
        sections.append(f"<section class=series id='{anchor}'><h2>{html.escape(series)}</h2>{''.join(body)}</section>")
    setup = SETUP.format(words=words, typed=typed, middle=middle, half=middle // 2)
    nav = "".join(f"<a href='#{s.lower().replace(' ', '-')}'>{s}</a>" for s in _cases(steps))
    return (
        "<title>Picture placement record</title>"
        '<meta name="claude:viewport-fit-sides" content="cover">'
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500'
        '&family=IBM+Plex+Sans:wght@400;500;600&display=swap">'
        f"<style>{STYLE}</style><main><header><span class=tag>Composes · record</span>"
        "<h1>What a picture does: wrap, typing at its anchor, dragging</h1></header>"
        f"<nav><a href='#setup'>Setup</a>{nav}</nav>{setup}{notes}"
        f"{''.join(sections)}</main>"
        "<dialog id=zoom><img alt=''></dialog><script>const d=document.getElementById('zoom');"
        "document.addEventListener('click',e=>{if(e.target.matches('figure img')){"
        "d.querySelector('img').src=e.target.src;d.showModal()}else if(e.target.closest('dialog'))d.close()})</script>"
    )


def pdf(folder: Path) -> Path:
    """``<folder>/index.html`` printed to ``<folder>/record.pdf`` by Chromium."""
    from playwright.sync_api import sync_playwright

    out = folder / "record.pdf"
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto((folder / "index.html").resolve().as_uri(), wait_until="networkidle")
        page.evaluate("document.fonts.ready")
        page.pdf(path=str(out), prefer_css_page_size=True, print_background=True)
        browser.close()
    return out


if __name__ == "__main__":
    # record_report.py <folder> [--pdf]: index.html again from steps.json (and notes.html), and record.pdf if asked.
    folder = Path(sys.argv[1])
    written = folder / "notes.html"
    notes = written.read_text() if written.exists() else ""
    (folder / "index.html").write_text(report(json.loads((folder / "steps.json").read_text()), notes=notes))
    if "--pdf" in sys.argv[2:]:
        print(pdf(folder))
