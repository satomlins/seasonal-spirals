"""Build the GitHub Pages demo page.

Usage: python docs/build_demo.py [output_dir]   (default: docs/_site)

Fetches daily pageviews for fixed dates, so a rebuild gives the same charts
unless Wikipedia revises its counts.
"""

import sys
from html import escape
from pathlib import Path

from plotly.offline import get_plotlyjs_version

from seasonal_spirals import fetch_pageviews, plot_spiral

START = "2015-07-01"  # the pageviews API starts here
END = "2023-12-31"
PLOTLY_JS = f"https://cdn.plot.ly/plotly-{get_plotlyjs_version()}.min.js"
CONFIG = {"responsive": True, "displaylogo": False}

CHARTS = [
    {
        "article": "Influenza",
        "colourbar": True,
        "caption": (
            "Influenza. The most-viewed month of every ring falls between November and March. "
            "The bright arc in the 2020 ring sits in March, the start of the COVID lockdowns, "
            "later than in most years. Hover a tile for the date and the number of views."
        ),
    },
    {
        "article": "Kayaking",
        "colourbar": False,
        "caption": (
            "Kayaking. July has the highest average over the whole period and "
            "December the lowest. The 2020 and 2021 rings are dimmer than the "
            "rest."
        ),
    },
]

PAGE = """<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>seasonal-spirals</title>
<meta name="description" content="Seasonal spiral charts from daily time series in Python. Interactive examples built from Wikipedia pageviews.">
<style>
:root {{ --bg: #f6f5f2; --fg: #1d1d1b; --muted: #5d5b55; --link: #0b5cad; --card: #fff; --line: #ddd9d0; }}
@media (prefers-color-scheme: dark) {{
  :root {{ --bg: #17171a; --fg: #e8e6e1; --muted: #a09d95; --link: #7db4ee; --line: #34343a; }}
}}
* {{ box-sizing: border-box; }}
body {{ margin: 0; background: var(--bg); color: var(--fg);
  font: 17px/1.55 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }}
main {{ max-width: 760px; margin: 0 auto; padding: 32px 16px 48px; }}
h1 {{ font-size: 2rem; margin: 0 0 12px; }}
p {{ margin: 0 0 16px; }}
a {{ color: var(--link); }}
code, pre {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }}
pre {{ background: var(--card); color: #1d1d1b; border: 1px solid var(--line); border-radius: 6px;
  padding: 10px 14px; overflow-x: auto; margin: 0 0 16px; }}
figure {{ margin: 24px 0; }}
.chart {{ background: #fff; border: 1px solid var(--line); border-radius: 8px; width: 100%;
  overflow: hidden; }}
.chart .plotly-graph-div {{ width: 100% !important; height: auto !important; aspect-ratio: 1 / 1; }}
.chart.wide .plotly-graph-div {{ aspect-ratio: 8 / 7; }}
figcaption {{ color: var(--muted); font-size: 0.95rem; margin-top: 8px; }}
.small {{ color: var(--muted); font-size: 0.9rem; }}
</style>
<script src="{plotly_js}" charset="utf-8"></script>
</head>
<body>
<main>
<h1>seasonal-spirals</h1>
<p>A seasonal spiral draws a daily time series as a spiral. Each ring is one year, the angle is the time of year, and the colour is the value. A seasonal pattern shows up as a bright arc at the same angle on every ring.</p>
{figures}
<p>Install it with:</p>
<pre><code>pip install seasonal-spirals</code></pre>
<p>Code and documentation are on <a href="https://github.com/satomlins/seasonal-spirals">GitHub</a>, and the package is on <a href="https://pypi.org/project/seasonal-spirals/">PyPI</a>.</p>
<p class="small">The design follows Yuri Vishnevsky's <a href="https://observablehq.com/@yurivish/seasonal-spirals">Seasonal spirals</a> notebook, and the colours are taken from <a href="https://wikipulse.toolforge.org/">Wikipulse</a>. Data: daily English Wikipedia pageviews, human traffic only, from the Wikimedia pageviews API, {start} to {end}.</p>
</main>
</body>
</html>
"""


def main() -> None:
    out_dir = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / "_site")
    figures = []
    for c in CHARTS:
        data = fetch_pageviews(c["article"], start=START, end=END)
        fig = plot_spiral(
            data,
            title=f"{c['article']} Wikipedia pageviews",
            colourbar=c["colourbar"],
            colourbar_label="Views per day" if c["colourbar"] else None,
            width=700,
            height=700,
        )
        fig.update_layout(autosize=True, width=None, height=None)
        frag = fig.to_html(full_html=False, include_plotlyjs=False, config=CONFIG)
        cls = "chart wide" if c["colourbar"] else "chart"
        figures.append(
            f'<figure><div class="{cls}">{frag}</div>'
            f"<figcaption>{escape(c['caption'])}</figcaption></figure>"
        )
    html = PAGE.format(
        plotly_js=PLOTLY_JS, figures="\n".join(figures), start=START, end=END
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "index.html").write_text(html, encoding="utf-8")
    print(f"wrote {out_dir / 'index.html'} ({len(html) / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
