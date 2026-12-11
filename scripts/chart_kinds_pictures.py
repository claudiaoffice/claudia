"""Pictures of the recorded line, area and scatter charts and of the colours of series, for a person to look at
(E6.33 slice B, D1921; slice C, D1928).

``uv run python scripts/chart_kinds_pictures.py``                   every case, into ``.claudia/chart-pictures``
``uv run python scripts/chart_kinds_pictures.py line area --out d``  the cases of these kinds, into ``d``
``uv run python scripts/chart_kinds_pictures.py --colours``         only the cases of the colours of series (slice C)

For each case of ``packages/claudia-computes-io/tests/kind_cases.py`` (its ``CASES`` and ``COLOUR_CASES``) this
writes the workbook as xlsx and as ods, has LibreOffice draw each (``soffice --convert-to png``: the first page,
where the chart is alone), draws the figure claudia draws in Chromium with the Plotly the web client bundles, and puts
the three side by side in
``<kind>-<case>.png``: claudia, LibreOffice of the xlsx, LibreOffice of the ods. Nothing is compared by pixel: the
recordings (``test_kind_recordings.py``) say that nothing changed, these pictures say whether it looks right.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "packages" / "claudia-computes-io" / "tests"))

from claudia_computes_io import workbook_to_ods, workbook_to_xlsx  # noqa: E402
from kind_cases import CASES, COLOUR_CASES, a_workbook  # noqa: E402  (the cases of the tests, not a package)
from PIL import Image, ImageDraw  # noqa: E402

from claudia_test_documents.libreoffice import round_trip  # noqa: E402

PLOTLY = ROOT / "web" / "node_modules" / "plotly.js-dist-min" / "plotly.min.js"
#: Where the chart lies on LibreOffice's first page (the chart alone on the first sheet, at A1), in its pixels.
LIBREOFFICE_CROP = (40, 40, 620, 440)
WIDTH, HEIGHT = 480, 300  # (the chart object of the cases)
MARGIN = {"t": 32, "r": 16, "b": 36, "l": 48}  # (as ChartView.vue: marginOf)


def claudia_pictures(figures: dict[str, dict], folder: Path) -> dict[str, Path]:
    """Each figure drawn by Plotly in Chromium, as the web client draws it."""
    from playwright.sync_api import sync_playwright

    drawn: dict[str, Path] = {}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT})
        page.goto(PLOTLY.parent.as_uri())
        page.set_content('<html><body style="margin:0"><div id="c"></div></body></html>')
        page.add_script_tag(path=str(PLOTLY))
        page.wait_for_function("window.Plotly !== undefined")
        for key, figure in figures.items():
            layout = {
                **figure["layout"],
                "width": WIDTH,
                "height": HEIGHT,
                "margin": {**MARGIN, **figure["layout"].get("margin", {})},
            }
            page.evaluate(
                "([data, layout]) => Plotly.react('c', data, layout, {displayModeBar: false, staticPlot: true})",
                [figure["data"], layout],
            )
            drawn[key] = folder / f"{key}-claudia.png"
            page.locator("#c").screenshot(path=str(drawn[key]))
        browser.close()
    return drawn


def side_by_side(pictures: list[tuple[str, Path | None]], target: Path) -> None:
    """The pictures in a row, each with a word above it."""
    shown = []
    for word, path in pictures:
        picture = Image.new("RGB", (WIDTH, HEIGHT), "white") if path is None else Image.open(path).convert("RGB")
        framed = Image.new("RGB", (picture.width, picture.height + 24), "white")
        framed.paste(picture, (0, 24))
        ImageDraw.Draw(framed).text((8, 6), word, fill="black")
        shown.append(framed)
    out = Image.new("RGB", (sum(p.width for p in shown) + 16 * len(shown), max(p.height for p in shown)), "#eeeeee")
    x = 0
    for picture in shown:
        out.paste(picture, (x, 0))
        x += picture.width + 16
    out.save(target)


def main() -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("kinds", nargs="*", default=list(COLOUR_CASES), help="the kinds (default: all)")
    parser.add_argument("--colours", action="store_true", help="only the cases of the colours of series")
    parser.add_argument("--out", type=Path, default=ROOT / ".claudia" / "chart-pictures")
    args = parser.parse_args()
    if shutil.which("soffice") is None:
        print("LibreOffice (soffice) is not installed: no pictures.")
        return 0
    args.out.mkdir(parents=True, exist_ok=True)
    own = {} if args.colours else CASES
    cases = [(kind, name) for kind in args.kinds for name in [*own.get(kind, {}), *COLOUR_CASES.get(kind, {})]]
    with tempfile.TemporaryDirectory() as work:
        folder = Path(work)
        figures = {f"{kind}-{name}": a_workbook(kind, name).chart_figure("c1") for kind, name in cases}
        claudia = claudia_pictures(json.loads(json.dumps(figures)), folder)
        for kind, name in cases:
            key = f"{kind}-{name}"
            model = a_workbook(kind, name, apart=True)
            row: list[tuple[str, Path | None]] = [("claudia", claudia[key])]
            for fmt, write in (("xlsx", workbook_to_xlsx), ("ods", workbook_to_ods)):
                page = folder / f"{key}-{fmt}.png"
                page.write_bytes(round_trip(write(model), f"{key}.{fmt}", "png", folder / f"run-{key}-{fmt}"))
                crop = folder / f"{key}-{fmt}-chart.png"
                Image.open(page).crop(LIBREOFFICE_CROP).save(crop)
                row.append((f"LibreOffice, {fmt}", crop))
            side_by_side(row, args.out / f"{key}.png")
            print(args.out / f"{key}.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
