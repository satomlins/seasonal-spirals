"""Regenerate the two README images in assets/ from live Wikipedia data.

Usage, from the repository root:

    uv run --extra matplotlib --with pillow python scripts/make_readme_images.py

The script fetches daily pageviews with the package's own fetch_pageviews,
draws the Six Nations chart with Plotly (exported by kaleido, which needs
Chrome; set BROWSER_PATH if it cannot find one) and the influenza chart with
matplotlib, then post-processes the PNGs to keep them small. Dates are fixed,
so the output only changes when Wikipedia revises its counts or the drawing
code changes. Post-processing never touches the colour code: it flattens
transparency onto white, resizes to TARGET_WIDTH pixels wide, and reduces
the image to an adaptive palette without dithering.

Set KEEP_FULL=1 to also write the full-resolution renders next to the outputs
as assets/*_full.png, for comparison.
"""

import glob
import os
import sys
import time
import urllib.error
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from seasonal_spirals import plot_spiral, plot_spiral_static  # noqa: E402
from seasonal_spirals.wikipedia import fetch_pageviews  # noqa: E402

ASSETS = Path(__file__).resolve().parent.parent / "assets"
TARGET_WIDTH = 1000
PALETTE_COLOURS = 128
# Text colours the two backends draw: matplotlib black and #444444, Plotly's
# default #2a3f5f, and white.
TEXT_COLOURS = [(0, 0, 0), (68, 68, 68), (42, 63, 95), (255, 255, 255)]


def fetch(article, start, end, attempts=6):
    """Fetch pageviews, waiting and retrying politely on HTTP 429."""
    for attempt in range(attempts):
        try:
            return fetch_pageviews(article, start, end)
        except urllib.error.HTTPError as exc:
            if exc.code != 429 or attempt == attempts - 1:
                raise
            wait = 30 * (attempt + 1)
            print(f"HTTP 429 for {article}; waiting {wait}s", file=sys.stderr)
            time.sleep(wait)


def find_browser():
    if os.environ.get("BROWSER_PATH"):
        return
    for pattern in ("/opt/pw-browsers/chromium-*/chrome-linux*/chrome",):
        found = sorted(glob.glob(pattern))
        if found:
            os.environ["BROWSER_PATH"] = found[-1]


def postprocess(src, dest, width=TARGET_WIDTH, colours=PALETTE_COLOURS):
    """Flatten onto white, resize, quantise to an adaptive palette, save."""
    img = Image.open(src).convert("RGBA")
    flat = Image.new("RGB", img.size, "white")
    flat.paste(img, mask=img.getchannel("A"))
    if flat.width > width:
        height = round(flat.height * width / flat.width)
        flat = flat.resize((width, height), Image.LANCZOS)
    if colours:
        # Median cut alone merges the few text pixels into the nearest tile
        # colour (black becomes navy), so the label colours are added to the
        # palette exactly and the image is then mapped onto it.
        base = flat.quantize(
            colors=colours - len(TEXT_COLOURS),
            method=Image.Quantize.MEDIANCUT,
            dither=Image.Dither.NONE,
        )
        entries = np.array(
            base.getpalette()[: 3 * (colours - len(TEXT_COLOURS))], dtype=int
        ).reshape(-1, 3)
        palette = np.vstack([entries, np.array(TEXT_COLOURS)])
        # Exact nearest-colour mapping. Pillow's own palette mapping rounds to
        # a coarse grid, which turns the white background off-white.
        pixels = np.asarray(flat).reshape(-1, 3)
        unique, inverse = np.unique(pixels, axis=0, return_inverse=True)
        dist = ((unique[:, None, :].astype(int) - palette[None, :, :]) ** 2).sum(axis=2)
        index = dist.argmin(axis=1)[inverse.ravel()].astype(np.uint8)
        out = Image.fromarray(index.reshape(flat.height, flat.width), mode="P")
        out.putpalette(palette.astype(np.uint8).ravel().tolist())
        flat = out
    flat.save(dest, optimize=True)


def main():
    ASSETS.mkdir(exist_ok=True)
    keep_full = os.environ.get("KEEP_FULL") == "1"

    # Six Nations: Plotly
    find_browser()
    data = fetch("Six_Nations_Championship", "2018-01-01", "2026-11-30")
    fig = plot_spiral(
        data,
        title="Six Nations Championship - Wikipedia pageviews",
    )
    full = ASSETS / "spiral_six_nations_full.png"
    fig.write_image(str(full), scale=2)
    postprocess(full, ASSETS / "spiral_six_nations.png")
    if not keep_full:
        full.unlink()

    # Influenza: matplotlib
    data = fetch("Influenza", "2015-01-01", "2023-12-31")
    fig, _ = plot_spiral_static(data, title="Influenza Wikipedia pageviews")
    full = ASSETS / "spiral_influenza_full.png"
    fig.savefig(full, dpi=150, bbox_inches="tight")
    postprocess(full, ASSETS / "spiral_influenza.png")
    if not keep_full:
        full.unlink()


if __name__ == "__main__":
    main()
